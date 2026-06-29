import os
import streamlit as st
from dotenv import load_dotenv
from neo4j import GraphDatabase
from openai import OpenAI

# Page configurations
st.set_page_config(page_title="Neo4j Cloud GraphRAG", page_icon="⚡", layout="wide")
st.title("⚡ Tamil Nadu Agriculture - Live Neo4j Cloud GraphRAG Dashboard")
st.write("Interact with your production-grade Knowledge Graph running on Neo4j AuraDB.")

load_dotenv()

# Setup Clients
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD")

# Functions to query metadata from Cloud
def get_graph_metrics():
    """Queries total counts directly from Neo4j."""
    nodes_query = "MATCH (n:Entity) RETURN count(n) AS count"
    edges_query = "MATCH ()-[r:RELATED_TO]->() RETURN count(r) AS count"
    
    metrics = {"nodes": 0, "edges": 0}
    try:
        driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
        with driver.session() as session:
            n_res = session.run(nodes_query).single()
            e_res = session.run(edges_query).single()
            if n_res: metrics["nodes"] = n_res["count"]
            if e_res: metrics["edges"] = e_res["count"]
        driver.close()
    except Exception as e:
        st.sidebar.error(f"Failed to fetch cloud metrics: {e}")
    return metrics

# Render Cloud Health metrics in Sidebar
st.sidebar.header("☁️ AuraDB Cloud Status")
metrics = get_graph_metrics()
st.sidebar.metric("Live Cloud Entities (Nodes)", metrics["nodes"])
st.sidebar.metric("Live Fact Relations (Edges)", metrics["edges"])
st.sidebar.success("Connected via Secure TLS (neo4j+ssc)")

# Initialize chat loop session state
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User Chat Input Window
if user_query := st.chat_input("Ask a question about TN agricultural schemes..."):
    with st.chat_message("user"):
        st.markdown(user_query)
    st.session_state.messages.append({"role": "user", "content": user_query})

    # 1. Tokenize inputs for high-performance Cypher sub-graph lookup
    query_words = [word.strip(",.?!\"'") for word in user_query.lower().split() if len(word) > 3]
    
    cypher_query = """
    MATCH (n:Entity)
    WHERE any(word IN $words WHERE toLower(n.name) CONTAINS word)
    MATCH (n)-[r:RELATED_TO]->(m:Entity)
    RETURN n.name AS source, r.type AS relationship, m.name AS target, r.scheme AS scheme
    LIMIT 20
    """

    context_facts = []
    
    # 2. Query Neo4j Instance live
    try:
        driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
        with driver.session() as session:
            result = session.run(cypher_query, words=query_words)
            for record in result:
                fact = f"({record['source']}) --[{record['relationship']}]--> ({record['target']}) [Scheme: {record['scheme']}]"
                context_facts.append(fact)
        driver.close()
    except Exception as e:
        st.error(f"Database error during extraction: {e}")

    context_str = "\n".join(context_facts) if context_facts else "No precise facts retrieved."

    # 3. Fire to OpenAI with live structured context
    system_prompt = (
        "You are an advanced Neo4j Cloud GraphRAG engine specialized in Tamil Nadu Agricultural schemes.\n"
        "You are provided with verified facts extracted straight from a live database instance.\n"
        "Synthesize a concise, accurate answer based strictly on the provided graph context."
    )
    user_prompt = f"Neo4j Cloud Graph Context:\n{context_str}\n\nQuestion: {user_query}\nAnswer:"

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2
            )
            answer = response.choices[0].message.content
            response_placeholder.markdown(answer)
            
            # Interactive dropdown showing real-time facts fetched from cloud
            with st.expander("☁️ View Live Cypher-Retrieved Facts"):
                st.code(context_str)
                
            st.session_state.messages.append({"role": "assistant", "content": answer})
        except Exception as e:
            st.error(f"OpenAI Generation error: {e}")
            