# Graph Database Cloud Benchmarking Suite

An automated, reproducible benchmark suite comparing **[CognoDB Cloud](https://cognodb.com)** against **Neo4j AuraDB**, **Memgraph**, and **FalkorDB** under strict resource parity bounds (**0.5 vCPU, 256 MB RAM, 1 GB Storage**).

---

## Hardware & Instance Specifications

To satisfy strict methodology requirements, all target platforms were constrained to equivalent compute tiers:

| Database Platform | Execution Environment | Provisioned Specs | Protocol / Driver |
| :--- | :--- | :--- | :--- |
| **CognoDB Cloud** | Cloud Managed (`c0` tier) | Burstable 0.5 vCPU, 256 MB RAM, 1 GB Disk | `bolt+s://` (Official Neo4j Driver) |
| **Neo4j AuraDB** | Cloud Managed (Free Tier) | ~0.5 vCPU burstable, 256 MB RAM | `neo4j+s://` (Official Neo4j Driver) |
| **Memgraph** | Local Docker Container | Capped at `--cpus=0.50 --memory=256m` | `bolt://` (Official Neo4j Driver) |
| **FalkorDB** | Local Docker Container | Capped at `--cpus=0.50 --memory=256m` | Redis Protocol (`falkordb-py`) |

---

## Dataset Profile

- **Source:** Synthetic Social Network Graph (`data/generate_dataset.py`)
- **Node Count:** 10,000 (`:User` nodes with attributes `id`, `name`, `age`, `gender`, `city`)
- **Relationship Count:** 100,000 (`:FOLLOWS` edges with property `weight`)
- **In-Memory Size:** ~8.2 MB JSON raw / ~32 MB fully indexed graph representation.

---

## Benchmark Results Matrix

*All read latency values ($p_{50}$ / $p_{95}$) are reported in milliseconds (ms) over repeated executions following a warm-up sequence.*

| Metric | CognoDB Cloud | Neo4j AuraDB | Memgraph (Docker) |
| :--- | :--- | :--- | :--- |
| **Ingest Rate (elem/s)** | 3,676.73 | 8,835.00 | **19,911.00** |
| **Total Ingest Time (s)** | 29.92 | 12.45 | **5.52** |
| **Point Lookup $p_{50}$ (ms)** | 266.98 | 53.52 | **0.84** |
| **Point Lookup $p_{95}$ (ms)** | 298.05 | 55.42 | **7.26** |
| **1-Hop Traversal $p_{50}$ (ms)** | 268.46 | 53.29 | **1.01** |
| **1-Hop Traversal $p_{95}$ (ms)** | 560.78 | 56.40 | **13.24** |
| **2-Hop Traversal $p_{50}$ (ms)** | 268.72 | 53.42 | **0.96** |
| **2-Hop Traversal $p_{95}$ (ms)** | 276.78 | 55.81 | **2.32** |
| **3-Hop Traversal $p_{50}$ (ms)** | 280.71 | 53.45 | **1.00** |
| **3-Hop Traversal $p_{95}$ (ms)** | 296.91 | 55.29 | **2.67** |
| **Aggregation $p_{50}$ (ms)** | 402.54 | 69.53 | **27.38** |
| **Aggregation $p_{95}$ (ms)** | 472.76 | 76.18 | **75.87** |

---

## Technical Analysis & Deep-Dive

### 1. Local In-Memory vs. Remote Cloud Execution
Memgraph demonstrated significantly higher ingestion throughput (19,911 elem/s) and sub-millisecond query latencies. This performance profile stems from running in-memory on `127.0.0.1` locally, bypassing network latency, TLS encryption handshakes, and remote cloud routing overhead.

### 2. Network Round-Trip Floor in Cloud Endpoints
The latency values for CognoDB Cloud (~260–280 ms) and Neo4j AuraDB (~53–55 ms) represent client-to-cloud network round trips combined with query processing time. The baseline latency is heavily dictated by geographic distance, TLS negotiation, and connection pooling behavior over WAN.

### 3. Structural Traversal Stability
Despite network overhead differences, both cloud graph platforms maintained flat $p_{50}$ execution profiles moving from 1-hop to 3-hop graph traversals. This stability demonstrates effective graph indexing and pointer-chasing mechanics under strict 256 MB memory constraints.

---

## How to Reproduce

### 1. Clone & Set Up Environment
```bash
git clone [https://github.com/](https://github.com/)<your-username>/cognodb-benchmarks.git
cd cognodb-benchmarks
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
# source venv/bin/activate
pip install -r requirements.txt