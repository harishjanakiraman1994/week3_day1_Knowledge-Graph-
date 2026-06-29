import os
import json
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

# Load credentials from .env
URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD")

def upload_knowledge_graph():
    # 1. Read local JSON data
    # Make sure to adjust the path if graph_data.json is still in your other folder!
    json_path = "../TN_Agri_KG_RAG/graph_data.json" 
    if not os.path.exists(json_path):
        # Fallback if you copied it into the current folder
        json_path = "graph_data.json"

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            triplets = json.load(f)
    except FileNotFoundError:
        print("❌ Could not find graph_data.json. Please copy it into this folder or verify the path.")
        return

    print(f"📦 Loaded {len(triplets)} triplets from local cache. Initializing cloud migration...")

    # 2. Connect to Neo4j AuraDB
    driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
    
    # Cypher query to dynamically create nodes and connect them uniquely
    # We use MERGE to prevent duplicate entities or overlapping relationship arrows
    upload_query = """
    UNWIND $batch AS item
    MERGE (source:Entity {name: item.source})
    MERGE (target:Entity {name: item.target})
    WITH source, target, item
    CALL apoc.create.relationship(source, apoc.text.upperCamelCase(item.relationship), {scheme: item.scheme_context}, target) 
    YIELD rel
    RETURN count(rel)
    """
    
    # Alternative standard query if APOC plugins are constrained on your specific Aura tier
    fallback_query = """
    UNWIND $batch AS item
    MERGE (source:Entity {name: item.source})
    MERGE (target:Entity {name: item.target})
    WITH source, target, item
    CREATE (source)-[r:RELATED_TO {type: item.relationship, scheme: item.scheme_context}]->(target)
    """

    with driver.session() as session:
        print("🧹 Optional: Clearing out any old test instances on the cloud...")
        session.run("MATCH (n) DETACH DELETE n")

        print("🚀 Pushing links into the cloud in structured batches...")
        
        # Process data in chunks of 100 to stay well within network transaction limits
        batch_size = 100
        for i in range(0, len(triplets), batch_size):
            batch = triplets[i:i+batch_size]
            session.run(fallback_query, batch=batch)
            print(f"✅ Migrated records {i} through {min(i+batch_size, len(triplets))}...")

    driver.close()
    print("\n🎉 MIGRATION COMPLETE! All entities and paths are fully live on your Cloud Instance!")

if __name__ == "__main__":
    upload_knowledge_graph()
    