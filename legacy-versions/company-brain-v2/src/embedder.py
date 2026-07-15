import os
import glob
import time
import uuid
import requests
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from chunker import process_document, init_db

# Load API Key from .env file
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    raise ValueError("❌ OPENROUTER_API_KEY not found in .env file!")

# Configuration
QDRANT_URL = "http://localhost:6335"
MODEL_NAME = "nvidia/llama-nemotron-embed-vl-1b-v2:free"
COLLECTION_NAME = "doc_store_children_cloud"

# 🚀 Optimized Batch Strategy: Maximizes array size to stay under 50 Requests/Day limit
BATCH_SIZE = 95 

qdrant = QdrantClient(url=QDRANT_URL)

def get_embeddings(texts: list) -> list:
    """Calls OpenRouter API to convert a list of strings into vector arrays."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": MODEL_NAME,
        "input": texts
    }
    
    response = requests.post("https://openrouter.ai/api/v1/embeddings", headers=headers, json=data)
    
    if response.status_code != 200:
        raise Exception(f"API Error {response.status_code}: {response.text}")
        
    response_json = response.json()
    return [item["embedding"] for item in response_json["data"]]

def setup_qdrant_cloud(vector_size: int):
    """Creates the Qdrant collection using the exact dimension size from the API."""
    if not qdrant.collection_exists(collection_name=COLLECTION_NAME):
        print(f"🏗️ Creating Qdrant collection '{COLLECTION_NAME}' with dimension size: {vector_size}...")
        qdrant.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
    else:
        print(f"✅ Collection '{COLLECTION_NAME}' already exists.")

def embed_and_store():
    """Main pipeline for cloud-based embeddings."""
    init_db() 
    
    print("📡 Pinging OpenRouter to determine model dimensions...")
    test_vector = get_embeddings(["Test string"])[0]
    vector_dimension = len(test_vector)
    
    setup_qdrant_cloud(vector_dimension)
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_directory = os.path.abspath(os.path.join(script_dir, "..", "data"))
    md_files = glob.glob(os.path.join(data_directory, "*.md"))
    
    if not md_files:
        print(f"❌ No .md files found in {data_directory}")
        return
        
    for md_file in md_files:
        print(f"\n--- Processing & Embedding: {os.path.basename(md_file)} ---")
        
        child_chunks = process_document(md_file)
        
        if not child_chunks:
            print("⚠️ No chunks generated. Skipping.")
            continue
            
        documents = [chunk.page_content for chunk in child_chunks]
        metadatas = [chunk.metadata for chunk in child_chunks]
        
        print(f"☁️ Offloading {len(documents)} chunks to OpenRouter API (Batch Size: {BATCH_SIZE})...")
        
        # Process in optimized blocks of 95
        for i in range(0, len(documents), BATCH_SIZE):
            batch_docs = documents[i : i + BATCH_SIZE]
            batch_meta = metadatas[i : i + BATCH_SIZE]
            
            req_num = (i // BATCH_SIZE) + 1
            print(f"   -> Sending Request {req_num}... Processing chunks {i} to {i + len(batch_docs)}")
            
            try:
                vectors = get_embeddings(batch_docs)
            except Exception as e:
                print(f"❌ Failed on batch. Error: {e}")
                break
                
            points = [
                PointStruct(
                    id=str(uuid.uuid4()), 
                    vector=vector, 
                    payload={"text": doc, **meta} 
                )
                for doc, meta, vector in zip(batch_docs, batch_meta, vectors)
            ]
            
            qdrant.upsert(
                collection_name=COLLECTION_NAME,
                points=points
            )
            
            # 🛡️ Mandatory cooldown to avoid 20 RPM rate limit
            print("   -> Cooldown for 4 seconds...")
            time.sleep(4) 
            
        print("✅ Upload complete for this file.")
        
    print("\n🎉 PHASE 3 COMPLETE: Cloud vectors successfully pushed to Qdrant!")

if __name__ == "__main__":
    embed_and_store()