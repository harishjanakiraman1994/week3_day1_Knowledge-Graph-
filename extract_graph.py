import os
import json
import hashlib
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

GRAPH_DATA_FILE = "graph_data.json"

def get_text_hash(text):
    """Generates a unique signature for text blocks to check for changes."""
    return hashlib.md5(text.encode('utf-8')).hexdigest()

def load_existing_graph_data():
    """Loads existing graph entries if the file already exists."""
    if os.path.exists(GRAPH_DATA_FILE):
        try:
            with open(GRAPH_DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def extract_graph_elements():
    print("🧠 Step 2 & 3: Commencing Secure Scale-Up Batch Processing...")
    
    try:
        with open("raw_schemes.json", "r", encoding="utf-8") as f:
            schemes = json.load(f)
    except FileNotFoundError:
        print("❌ Could not find raw_schemes.json. Run load_data.py first.")
        return

    # Load existing state to enable recovery / resume capability
    existing_triplets = load_existing_graph_data()
    
    # Keep track of which schemes we have already extracted triplets for
    processed_schemes = {t.get("scheme_context") for t in existing_triplets if "scheme_context" in t}
    
    print(f"🔄 Checkpointing: Found {len(processed_schemes)} schemes already processed inside '{GRAPH_DATA_FILE}'.")
    
    system_prompt = (
        "You are an expert knowledge graph extractor. Your job is to extract entities and relationships "
        "from the text of agricultural schemes from Tamil Nadu. For every scheme text provided, "
        "extract clear facts in the form of triplets: (Source Entity, Relationship, Target Entity).\n\n"
        "Rules:\n"
        "1. Entities must be specific nouns (e.g., 'Small Farmers', 'Rhizobium Packets', 'Training').\n"
        "2. Relationships must be clear verbs/actions (e.g., 'ELIGIBLE_FOR', 'PROVIDES_BENEFIT', 'MANAGED_BY').\n"
        "3. Output strictly as a valid JSON list of objects containing 'source', 'type', 'target'."
    )

    new_extractions_count = 0

    for index, scheme in enumerate(schemes, start=1):
        name = scheme['scheme_name']
        
        # SKIP if we already have data for this scheme from a previous run
        if name in processed_schemes:
            print(f"⏭️ Skipping [{index}/{len(schemes)}]: '{name}' (Already Processed)")
            continue
            
        print(f"🔮 Processing New Target [{index}/{len(schemes)}]: {name}...")
        user_prompt = f"Scheme Name: {name}\nRaw text data: {scheme['raw_text']}"
        
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            
            result_json = json.loads(response.choices[0].message.content)
            triplets = result_json.get("triplets", result_json.get("relationships", list(result_json.values())[0]))
            
            for triplet in triplets:
                existing_triplets.append({
                    "source": triplet.get("source"),
                    "relationship": triplet.get("type", triplet.get("relationship")),
                    "target": triplet.get("target"),
                    "scheme_context": name
                })
            
            new_extractions_count += 1
            
            # INCREMENTAL FLUSH: Write to disk immediately after every successful scheme pass
            with open(GRAPH_DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(existing_triplets, f, indent=4, ensure_ascii=False)
                
        except Exception as e:
            print(f"⚠️ Problem parsing chunk context on '{name}': {e}")
            print("💾 Intermediate progress backed up securely. You can rerun anytime to resume.")
            break # Soft brake so you can inspect network/api conditions

    print(f"\n✅ SYSTEM FLUSH COMPLETE: Total graph dataset now holds {len(existing_triplets)} entity links.")

if __name__ == "__main__":
    extract_graph_elements()
    