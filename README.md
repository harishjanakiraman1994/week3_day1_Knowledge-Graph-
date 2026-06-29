# 🌾 Tamil Nadu Agriculture Knowledge Graph RAG (GraphRAG) Pipeline

An enterprise-ready, production-grade **GraphRAG (Knowledge Graph Augmented Generation)** pipeline that processes unstructured agricultural scheme data from the Tamil Nadu Government portal, structures it into an entity-relationship network, stores it in a live **Neo4j AuraDB Cloud** instance, and provides an interactive **Streamlit AI Dashboard** for semantic querying.

---

## 📐 System Architecture

The pipeline implements an advanced Change Data Capture (CDC) ingestion technique with asynchronous caching, migrating from local in-memory modeling to a native graph infrastructure in the cloud.

1. **Data Loading & Scraping (`load_data.py`)**: Mines unstructured HTML scheme layouts dynamically across all 54 administrative agriculture directories on the TN government site.
2. **Knowledge Extraction (`extract_graph.py`)**: Leverages `gpt-4o-mini` with a strict JSON Schema response format to systematically extract entities and target actions into atomic triplets (`source`, `relationship`, `target`). Features incremental state-saving (incremental flushing) to safeguard token consumption against network pauses.
3. **Cloud Migration (`upload_to_neo4j.py`)**: Migrates local entity-relationship items up to **Neo4j AuraDB** using optimized Cypher transactional batch processing.
4. **GraphRAG Search Logic (`query_neo4j_rag.py`)**: Interrogates the cloud database using structural keyword tracking, retrieves the immediate semantic subgraph using index-free adjacency pointers, and binds this verified context directly inside the LLM prompt.
5. **Interactive UI App (`app_neo4j.py`)**: A browser interface built using **Streamlit** displaying real-time database metrics, responsive chat features, and an expandable debug dropdown to display real-time Cypher-retrieved facts.

---

## 🛠️ Tech Stack & Dependencies

* **Language**: Python 3.10+
* **Graph Database**: Neo4j AuraDB (Cloud Instance Connected via TLS / `neo4j+ssc`)
* **LLM Engine**: OpenAI API (`gpt-4o-mini`)
* **User Interface**: Streamlit
* **Core Libraries**: `neo4j`, `openai`, `beautifulsoup4`, `requests`, `python-dotenv`, `networkx`
