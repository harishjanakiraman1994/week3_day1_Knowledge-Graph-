import os
import json
import streamlit as st
import networkx as nx
from dotenv import load_dotenv
from openai import OpenAI

# Page configurations
st.set_page_config(page_title="TN Agri GraphRAG", page_icon="🌾", layout="wide")
st.title("🌾 Tamil Nadu Agriculture Knowledge Graph Chatbot")
st.write("Ask questions across all 54 agricultural schemes using the in-memory NetworkX GraphRAG engine.")

load_dotenv()

@st.cache_resource
def load_graph():
    """Loads and caches the NetworkX graph structure in web memory."""
    G = nx.DiGraph()
    if os.path.exists("graph_data.json"):
        with open("graph_data.json", "r", encoding="utf-8") as f:
            triplets = json.load(f)
        for t in triplets:
            src, tgt, rel = t.get("source"), t.get("target"), t.get("relationship")
            if src and tgt:
                G.add_edge(src, tgt, relationship=rel)
    return G

# Initialize components
G = load_graph()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Show stats in the sidebar
st.sidebar.header("📊 Knowledge Graph Health")
if G.number_of_nodes() > 0:
    st.sidebar.metric("Unique Entities (Nodes)", G.number_of_nodes())
    st.sidebar.metric("Fact Connections (Edges)", G.number_of_edges())
else:
    st.sidebar.error("No graph data found! Please run your scripts sequentially.")

# Chat Loop UI
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display prior chat entries
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Accept user inputs
if user_query := st.chat_input("Ask something (e.g., 'What benefits are given for oilseeds or virus control?')"):
    with st.chat_message("user"):
        st.markdown(user_query)
    st.session_state.messages.append({"role": "user", "content": user_query})

    # --- GRAPHRAG RETRIEVAL LOGIC ---
    # 1. Match entities from query
    matched_nodes = []
    query_words = user_query.lower().split()
    for node in G.nodes():
        if any(word in node.lower() for word in query_words):
            matched_nodes.append(node)

    if not matched_nodes:
        matched_nodes = list(G.nodes())[:3] # Fallback boundary

    # 2. Extract facts from subgraph
    graph_context_facts = []
    for node in matched_nodes:
        for neighbor in G.successors(node):
            graph_context_facts.append(f"({node}) --[{G[node][neighbor]['relationship']}]--> ({neighbor})")
        for neighbor in G.predecessors(node):
            graph_context_facts.append(f"({neighbor}) --[{G[neighbor][node]['relationship']}]--> ({node})")

    graph_context_facts = list(set(graph_context_facts))
    context_str = "\n".join(graph_context_facts[:20]) # Slice safe limit for standard prompts

    # 3. Fire to OpenAI with augmented knowledge
    system_prompt = (
        "You are an advanced GraphRAG system answering questions about Tamil Nadu Agriculture schemes.\n"
        "You are provided with a localized slice of a Knowledge Graph as facts. Use only these facts "
        "to construct a concise, highly accurate answer. Always reference the relationships directly."
    )
    user_prompt = f"Knowledge Graph Facts:\n{context_str}\n\nQuestion: {user_query}\nAnswer:"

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
            
            # Show a small expander detailing the facts behind the response
            with st.expander("🌲 View Graph Facts Used for This Answer"):
                st.code(context_str if context_str else "No explicit facts traversed.")
                
            st.session_state.messages.append({"role": "assistant", "content": answer})
        except Exception as e:
            st.error(f"Error communicating with OpenAI: {e}")
            