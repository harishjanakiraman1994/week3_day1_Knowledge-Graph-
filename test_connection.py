import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load updated environment config
load_dotenv()

uri = os.getenv("NEO4J_URI")
username = os.getenv("NEO4J_USERNAME")
password = os.getenv("NEO4J_PASSWORD")

print("🔄 Contacting database instance...")
print(f"👉 Target URI: {uri}")
print(f"👉 Authenticating as user: '{username}'")

try:
    # Direct URI handling lets the driver configure +ssc protocol natively
    with GraphDatabase.driver(uri, auth=(username, password)) as driver:
        driver.verify_connectivity()
        
    print("\n✅ SUCCESS! Your project environment is securely locked into your Cloud AuraDB.")
except Exception as e:
    print(f"\n❌ CONNECTION FAILED: {e}")
    