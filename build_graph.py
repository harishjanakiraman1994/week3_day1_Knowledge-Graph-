import json
import networkx as nx
import matplotlib.pyplot as plt

def build_and_visualize_large_graph():
    print("🕸️ Step 4: Rebuilding NetworkX Graph with Massive Scale Data...")
    
    try:
        with open("graph_data.json", "r", encoding="utf-8") as f:
            triplets = json.load(f)
    except FileNotFoundError:
        print("❌ Could not find graph_data.json.")
        return

    # Initialize complete graph
    G = nx.DiGraph()
    for triplet in triplets:
        src, tgt, rel = triplet.get("source"), triplet.get("target"), triplet.get("relationship")
        ctx = triplet.get("scheme_context", "Unknown")
        if src and tgt:
            G.add_edge(src, tgt, relationship=rel, context=ctx)

    print(f"📊 TOTAL DATASET STATS: {G.number_of_nodes()} Unique Entities | {G.number_of_edges()} Connected Fact-Links.")

    # Create a cleaner Sub-graph visual slice so your machine image remains highly readable
    print("🎨 Filtering a clear slice for the visual output map...")
    
    # Pick 2-3 specific schemes to isolate and map visually
    target_schemes = [
        "Training to Farmers", 
        "Production of Foundation and Certified Seeds",
        "Distribution of Rhizobium Packets - Oilseeds"
    ]
    
    sub_edges = [(u, v, d) for u, v, d in G.edges(data=True) if d.get('context') in target_schemes]
    sub_G = nx.DiGraph()
    sub_G.add_edges_from(sub_edges)

    # Plotting configuration
    plt.figure(figsize=(16, 11))
    pos = nx.spring_layout(sub_G, k=0.45, iterations=60)
    
    nx.draw_networkx_nodes(sub_G, pos, node_size=1800, node_color="#4CAF50", alpha=0.85)
    nx.draw_networkx_edges(sub_G, pos, width=1.5, alpha=0.5, edge_color="gray", arrowsize=15)
    nx.draw_networkx_labels(sub_G, pos, font_size=8, font_weight="bold")
    
    edge_labels = nx.get_edge_attributes(sub_G, 'relationship')
    nx.draw_networkx_edge_labels(sub_G, pos, edge_labels=edge_labels, font_size=7, font_color="darkred")

    plt.title(f"Tamil Nadu Agriculture KG Slice ({len(target_schemes)} Schemes Selected)", fontsize=14, fontweight="bold")
    plt.axis("off")
    
    plt.savefig("agriculture_graph_filtered.png", format="PNG", dpi=300, bbox_inches='tight')
    print("✅ High-res slice saved successfully as 'agriculture_graph_filtered.png'")
    plt.show()

if __name__ == "__main__":
    build_and_visualize_large_graph()
    