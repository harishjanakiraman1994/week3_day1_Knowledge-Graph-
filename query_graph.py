import os
import json
import networkx as nx
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def load_graph_from_json():
    """Rebuilds the in-memory NetworkX graph from our extracted data."""
    G = nx.DiGraph()
    try:
        with open("graph_data.json", "r", encoding="utf-8") as f:
            triplets = json.load(f)
        for t in triplets:
            src, tgt, rel = t.get("source"), t.get("target"), t.get("relationship")
            if src and tgt:
                G.add_edge(src, tgt, relationship=rel)
        return G
    except FileNotFoundError:
        print("❌ Could not find graph_data.json. Run preceding steps first.")
        return None

def graph_rag_query(user_query):
    G = load_graph_from_json()
    if not G:
        return
    
    print(f"\n🔍 User Query: '{user_query}'")
    print("🔄 Searching graph nodes for matching keywords...")
    
    # Simple entity matching: find nodes that match keywords in the user's query
    matched_nodes = []
    query_words = user_query.lower().split()
    for node in G.nodes():
        if any(word in node.lower() for word in query_words):
            matched_nodes.append(node)
            
    if not matched_nodes:
        print("⚠️ No exact matching graph entities found. Defaulting to general graph insights...")
        # Fallback to a few prominent nodes if no direct match is found
        matched_nodes = list(G.nodes())[:3]

    # Subgraph Context Retrieval: Pull the immediate neighboring links of matched entities
    graph_context_facts = []
    for node in matched_nodes:
        # Get outgoing connections
        for neighbor in G.successors(node):
            rel = G[node][neighbor]['relationship']
            graph_context_facts.append(f"({node}) --[{rel}]--> ({neighbor})")
        # Get incoming connections
        for neighbor in G.predecessors(node):
            rel = G[neighbor][node]['relationship']
            graph_context_facts.append(f"({neighbor}) --[{rel}]--> ({node})")

    # De-duplicate facts retrieved
    graph_context_facts = list(set(graph_context_facts))
    context_str = "\n".join(graph_context_facts[:15]) # Cap at 15 facts for prompt clarity
    
    print(f"🌲 Found {len(graph_context_facts)} relevant connected facts inside the Graph.")
    print("🧠 Sending structured graph context to OpenAI...")

    # RAG Augmentation Pass
    system_prompt = (
        "You are an advanced GraphRAG system answering questions about Tamil Nadu Agriculture schemes.\n"
        "You are provided with a localized slice of a Knowledge Graph as facts. Use only these facts "
        "to construct a concise, highly accurate answer. Always reference the relationships directly."
    )
    
    user_prompt = f"Knowledge Graph Facts:\n{context_str}\n\nQuestion: {user_query}\nAnswer:"
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2
        )
        print("\n🤖 GraphRAG Answer:")
        print(response.choices[0].message.content)
    except Exception as e:
        print(f"❌ Failed to generate response from LLM: {e}")

if __name__ == "__main__":
    # Test our query pipeline with a question targeting your graph components
    # Feel free to change this query based on the schemes you indexed!
    graph_rag_query("Who is eligible for training and what seeds are produced?")
    