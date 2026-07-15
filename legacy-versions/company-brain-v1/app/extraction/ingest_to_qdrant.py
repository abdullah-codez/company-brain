import os
import json
import uuid
from pathlib import Path
from qdrant_client import QdrantClient, models

# 1. Initialize Qdrant Client
print("🔌 Connecting to local Qdrant...")
qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "procedural_skills"

# 2. Recreate the Collection (This completely wipes only this collection and builds it fresh)
print(f"🧹 Clearing out old data and recreating '{COLLECTION_NAME}'...")
qdrant.recreate_collection(
    collection_name=COLLECTION_NAME,
    vectors_config=models.VectorParams(
        size=768,  # Nomic's dimension size
        distance=models.Distance.COSINE
    )
)
print(f"✅ Collection '{COLLECTION_NAME}' is clean and ready.")

def ingest_precomputed_skills():
    # Define path to the final embedded JSON downloaded from Colab
    data_file = Path(__file__).parent / "data" / "embedded_skills_final_updated.json"
    
    if not data_file.exists():
        print(f"❌ Error: Could not find '{data_file}'. Please place the downloaded file there.")
        return

    # Load the pre-computed embeddings list
    with open(data_file, "r", encoding="utf-8") as f:
        embedded_skills = json.load(f)

    print(f"📖 Loaded {len(embedded_skills)} pre-computed skills from JSON.")

    # 3. Package into Qdrant Points
    points_to_upload = []
    for item in embedded_skills:
        # Generate a unique UUID for each skill point
        point_id = str(uuid.uuid4())
        
        points_to_upload.append(
            models.PointStruct(
                id=point_id,
                vector=item["vector"],      # Pre-computed 768-dim vector from Colab
                payload=item["payload"]     # Pure structured JSON payload from Nemotron/Gemini
            )
        )

    # 4. Upsert batch into Qdrant
    if points_to_upload:
        print(f"🚀 Pushing {len(points_to_upload)} distinct skills into Qdrant...")
        qdrant.upsert(
            collection_name=COLLECTION_NAME,
            points=points_to_upload
        )
        print("💾 Success! Your procedural skill library is completely populated.")
    else:
        print("⚠ No points found to upload.")

if __name__ == "__main__":
    ingest_precomputed_skills()