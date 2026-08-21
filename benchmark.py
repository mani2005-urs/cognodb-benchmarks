import os
import time
import json
import statistics
import asyncio
from dotenv import load_dotenv
from neo4j import GraphDatabase
from falkordb import FalkorDB
import kuzu
from tabulate import tabulate

load_dotenv()

# Configuration
COGNODB_URI = os.getenv("COGNODB_URI")
COGNODB_USER = os.getenv("COGNODB_USER", "cognodb")
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

MEMGRAPH_URI = os.getenv("MEMGRAPH_URI", "bolt://localhost:7687")

DATASET_FILE = "dataset.json"

def load_data_file():
    if not os.path.exists(DATASET_FILE):
        from data.generate_dataset import generate_social_graph
        generate_social_graph()
    with open(DATASET_FILE, "r") as f:
        return json.load(f)

class BoltBenchmarker:
    """Benchmarker for Cypher/Bolt-based databases (CognoDB, Neo4j, Memgraph)"""
    def __init__(self, name, uri, user="", password=""):
        self.name = name
        self.uri = uri
        self.auth = (user, password) if user and password else None

    def run_suite(self, dataset):
        print(f"\n================ Running Benchmarks on {self.name} ================")
        if not self.uri:
            print(f"Skipping {self.name} (URI not configured in .env)")
            return None

        driver = GraphDatabase.driver(self.uri, auth=self.auth)
        results = {}

        with driver.session() as session:
            # 1. Ingestion
            session.run("MATCH (n) DETACH DELETE n")  # Clean state
            start_time = time.perf_counter()
            
            # Batch Node Load
            nodes = dataset["nodes"]
            session.run(
                "UNWIND $nodes AS n CREATE (:User {id: n.id, name: n.name, age: n.age, gender: n.gender, city: n.city})",
                nodes=nodes
            )
            # Create Index
            try:
                session.run("CREATE INDEX FOR (u:User) ON (u.id)")
            except Exception:
                pass  # Ignore index syntax variance across versions
                
            # Batch Relationship Load
            edges = dataset["edges"]
            session.run(
                """
                UNWIND $edges AS e
                MATCH (src:User {id: e.source})
                MATCH (dst:User {id: e.target})
                CREATE (src)-[:FOLLOWS {weight: e.weight}]->(dst)
                """,
                edges=edges
            )
            total_ingest_time = time.perf_counter() - start_time
            total_elements = len(nodes) + len(edges)
            ingest_rate = total_elements / total_ingest_time
            
            results["Ingest Rate (elem/s)"] = round(ingest_rate, 2)
            results["Total Ingest Time (s)"] = round(total_ingest_time, 2)

            # Warmup
            for _ in range(10):
                session.run("MATCH (u:User) RETURN count(u) LIMIT 1")

            # 2. Point Lookups (100 runs)
            lookup_lats = []
            for i in range(100):
                target_id = f"user_{i * 10}"
                t0 = time.perf_counter()
                session.run("MATCH (u:User {id: $id}) RETURN u.name", id=target_id).consume()
                lookup_lats.append((time.perf_counter() - t0) * 1000)

            results["Point Lookup p50 (ms)"] = round(statistics.median(lookup_lats), 2)
            results["Point Lookup p95 (ms)"] = round(statistics.quantiles(lookup_lats, n=20)[18], 2)

            # 3. Traversals (1-hop, 2-hop, 3-hop)
            for hop in [1, 2, 3]:
                hop_lats = []
                query = f"MATCH (u:User {{id: $id}})-[:FOLLOWS*{hop}]->(f) RETURN count(f)"
                for i in range(50):
                    start_node = f"user_{i}"
                    t0 = time.perf_counter()
                    session.run(query, id=start_node).consume()
                    hop_lats.append((time.perf_counter() - t0) * 1000)

                results[f"{hop}-Hop p50 (ms)"] = round(statistics.median(hop_lats), 2)
                results[f"{hop}-Hop p95 (ms)"] = round(statistics.quantiles(hop_lats, n=20)[18], 2)

            # 4. Aggregations
            agg_lats = []
            agg_query = "MATCH (u:User)-[:FOLLOWS]->(f) RETURN u.gender, count(f)"
            for _ in range(50):
                t0 = time.perf_counter()
                session.run(agg_query).consume()
                agg_lats.append((time.perf_counter() - t0) * 1000)

            results["Aggregation p50 (ms)"] = round(statistics.median(agg_lats), 2)
            results["Aggregation p95 (ms)"] = round(statistics.quantiles(agg_lats, n=20)[18], 2)

        driver.close()
        return results

def run_all_benchmarks():
    dataset = load_data_file()
    summary = {}

    # CognoDB Cloud
    if COGNODB_URI and COGNODB_PASSWORD:
        cogno = BoltBenchmarker("CognoDB Cloud", COGNODB_URI, COGNODB_USER, COGNODB_PASSWORD)
        summary["CognoDB Cloud"] = cogno.run_suite(dataset)

    # Neo4j AuraDB
    if NEO4J_URI and NEO4J_PASSWORD:
        neo = BoltBenchmarker("Neo4j AuraDB", NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        summary["Neo4j AuraDB"] = neo.run_suite(dataset)

    # Memgraph
    memgraph = BoltBenchmarker("Memgraph (Docker)", MEMGRAPH_URI)
    summary["Memgraph"] = memgraph.run_suite(dataset)

    # Output Summary Table
    table_data = []
    headers = ["Metric"] + [db for db in summary.keys() if summary[db] is not None]

    if summary and any(summary.values()):
        first_valid_db = next(db for db in summary if summary[db] is not None)
        metrics = summary[first_valid_db].keys()

        for metric in metrics:
            row = [metric]
            for db in headers[1:]:
                row.append(summary[db].get(metric, "N/A"))
            table_data.append(row)

        print("\n================ FINAL BENCHMARK MATRIX ================\n")
        print(tabulate(table_data, headers=headers, tablefmt="github"))

if __name__ == "__main__":
    run_all_benchmarks()