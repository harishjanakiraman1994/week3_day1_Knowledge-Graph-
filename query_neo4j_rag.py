import os
from dotenv import load_dotenv
from neo4j import GraphDatabase
from openai import OpenAI

load_dotenv()

# Setup Clients
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD")

def run_neo4j_rag(user_query):
    print(f"\n🔍 User Query: '{user_query}'")
    print("🚀 Sending structured graph query to Neo4j Cloud instance...")

    # We tokenize words to look up relevant entity nodes in Neo4j via Cypher matching
    query_words = [word.strip(",.?!\"'") for word in user_query.lower().split() if len(word) > 3]
    
    # Fast Cypher traversal: find matching nodes and capture their immediate outgoing/incoming links
    cypher_query = """
    MATCH (n:Entity)
    WHERE any(word IN $words WHERE toLower(n.name) CONTAINS word)
    MATCH (n)-[r:RELATED_TO]->(m:Entity)
    RETURN n.name AS source, r.type AS relationship, m.name AS target, r.scheme AS scheme
    LIMIT 25
    """

    context_facts = []
    
    driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
    with driver.session() as session:
        result = session.run(cypher_query, words=query_words)
        for record in result:
            fact = f"({record['source']}) --[{record['relationship']}]--> ({record['target']}) [Source Scheme: {record['scheme']}]"
            context_facts.append(fact)
            
    driver.close()

    if not context_facts:
        print("⚠️ No direct entity overlapping facts found in Neo4j. Defaulting to base knowledge...")
        context_str = "No graph facts retrieved."
    else:
        print(f"🌲 Successfully pulled {len(context_facts)} real-time cloud links!")
        context_str = "\n".join(context_facts)

    print("🧠 Synthesizing answers via OpenAI with Cloud Graph Context...")

    system_prompt = (
        "You are an advanced Neo4j Cloud GraphRAG engine specialized in Tamil Nadu Agricultural schemes.\n"
        "You are provided with verified facts extracted straight from a live database instance.\n"
        "Synthesize a concise, accurate answer based strictly on the provided graph context. Explicitly reference program connections."
    )
    
    user_prompt = f"Neo4j Cloud Graph Context:\n{context_str}\n\nQuestion: {user_query}\nAnswer:"

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2
        )
        print("\n🤖 Cloud GraphRAG Answer:")
        print(response.choices[0].message.content)
    except Exception as e:
        print(f"❌ Generation error: {e}")

if __name__ == "__main__":
    # Test question targeting your live data ecosystem
    run_neo4j_rag("Who is eligible for training and where are maize seeds produced?")
    