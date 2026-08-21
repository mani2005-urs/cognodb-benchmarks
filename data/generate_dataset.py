import json
import random

def generate_social_graph(num_nodes=10000, num_edges=100000, output_file="dataset.json"):
    print(f"Generating synthetic graph: {num_nodes} nodes, {num_edges} edges...")
    
    genders = ["Male", "Female", "Non-Binary"]
    cities = ["New York", "London", "Tokyo", "Berlin", "San Francisco"]
    
    nodes = []
    for i in range(num_nodes):
        nodes.append({
            "id": f"user_{i}",
            "name": f"User_{i}",
            "age": random.randint(18, 65),
            "gender": random.choice(genders),
            "city": random.choice(cities)
        })
        
    edges = []
    seen_edges = set()
    while len(edges) < num_edges:
        src = f"user_{random.randint(0, num_nodes - 1)}"
        dst = f"user_{random.randint(0, num_nodes - 1)}"
        if src != dst and (src, dst) not in seen_edges:
            seen_edges.add((src, dst))
            edges.append({
                "source": src,
                "target": dst,
                "weight": round(random.uniform(0.1, 1.0), 2)
            })

    dataset = {"nodes": nodes, "edges": edges}
    
    with open(output_file, "w") as f:
        json.dump(dataset, f, indent=2)
        
    print(f"Dataset generated successfully and saved to {output_file}")

if __name__ == "__main__":
    generate_social_graph()