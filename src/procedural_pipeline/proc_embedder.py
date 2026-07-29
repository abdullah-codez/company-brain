import os
import json
import uuid
import requests
import time
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from pathlib import Path
# ==========================================
# 1. CONFIGURATION
# ==========================================
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

QDRANT_URL = "http://localhost:6337"
EMBED_MODEL = "nvidia/llama-nemotron-embed-vl-1b-v2:free"
COLLECTION_NAME = "procedural_library_v3"

# Updated to point to the new JSON file
current_dir = Path(__file__).parent
JSON_PATH = current_dir / "extracted_procedures" / "extracted_skills_raw_v2.json"

BATCH_SIZE = 20 

qdrant = QdrantClient(url=QDRANT_URL)

# ==========================================
# 2. TEMPORARY FLUSH & SETUP FUNCTIONS
# ==========================================
# def ONE_TIME_FLUSH():
#     """⚠️ TEMPORARY FUNCTION: Drops the Qdrant collection."""
#     print(f"\n🚨 STARTING ONE-TIME FLUSH FOR '{COLLECTION_NAME}' 🚨")
#     try:
#         if qdrant.collection_exists(collection_name=COLLECTION_NAME):
#             qdrant.delete_collection(collection_name=COLLECTION_NAME)
#             print(f"✅ Qdrant: Collection '{COLLECTION_NAME}' successfully deleted.")
#         else:
#             print(f"ℹ️ Qdrant: Collection '{COLLECTION_NAME}' was already empty/missing.")
#     except Exception as e:
#         print(f"⚠️ Qdrant Flush Error: {e}")
#     print("🚨 FLUSH COMPLETE. 🚨\n")

def setup_collection():
    """Creates a fresh collection if it doesn't exist."""
    if not qdrant.collection_exists(collection_name=COLLECTION_NAME):
        print(f"🏗️ Creating fresh collection: '{COLLECTION_NAME}'...")
        qdrant.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=2048, 
                distance=Distance.COSINE
            ),
        )
        print("✅ Collection initialized successfully!")
    else:
        print(f"✅ Collection '{COLLECTION_NAME}' already exists and is ready.")

# ==========================================
# 3. BATCH EMBEDDING FUNCTION
# ==========================================
def get_embeddings_batch(texts: list) -> list:
    """Sends a batch of texts to OpenRouter in ONE request."""
    headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"}
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings", 
        headers=headers, 
        json={"model": EMBED_MODEL, "input": texts}
    )
    if response.status_code != 200:
        raise Exception(f"API Error {response.status_code}: {response.text}")
    return [item["embedding"] for item in response.json()["data"]]

# ==========================================
# 4. PIPELINE
# ==========================================
def run_procedural_embedder():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        skills = json.load(f)

    print(f"🚀 Loaded {len(skills)} procedures. Starting batch embedding...")

    all_points = []
    
    for i in range(0, len(skills), BATCH_SIZE):
        batch = skills[i : i + BATCH_SIZE]
        print(f"📦 Processing batch { (i // BATCH_SIZE) + 1 } (Skills {i} to {i + len(batch)})")
        
        batch_texts = []
        for skill in batch:
            # Updated to use the new schema keys: 'title' and 'desc'
            text = f"Procedure: {skill['skill_name']}. Description: {skill['description']}. Steps: " + \
                   " ".join([f"{s['step_number']}: {s['title']} - {s['desc']}" for s in skill['steps']])
            batch_texts.append(text)
            
        vectors = get_embeddings_batch(batch_texts)
        
        for idx, skill in enumerate(batch):
            all_points.append(PointStruct(
                id=str(uuid.uuid4()),
                vector=vectors[idx],
                payload=skill 
            ))
            
        print("   -> Cooldown to prevent rate limiting...")
        time.sleep(4)

    print(f"💾 Uploading {len(all_points)} vectors to Qdrant...")
    qdrant.upsert(collection_name=COLLECTION_NAME, points=all_points)
    print("✅ Successfully ingested all new procedures.")

if __name__ == "__main__":
    # --- RUN THIS ONCE, THEN DELETE IT ---
    #ONE_TIME_FLUSH()
    # -------------------------------------
    
    # Setup collection and run normal pipeline
    setup_collection()
    run_procedural_embedder()