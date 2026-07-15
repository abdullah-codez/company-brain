import os
import requests
from dotenv import load_dotenv
from qdrant_client import QdrantClient

# Load API Key from .env file
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    raise ValueError("❌ OPENROUTER_API_KEY not found in .env file!")

# Configuration matching Phase 3
QDRANT_URL = "http://localhost:6335"
MODEL_NAME = "nvidia/llama-nemotron-embed-vl-1b-v2:free"
COLLECTION_NAME = "doc_store_children_cloud"

qdrant = QdrantClient(url=QDRANT_URL)

def get_query_embedding(text: str) -> list:
    """Converts the user's question into a single vector array using OpenRouter."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": MODEL_NAME,
        "input": [text]  # Single query text wrapped in a list
    }
    
    response = requests.post("https://openrouter.ai/api/v1/embeddings", headers=headers, json=data)
    
    if response.status_code != 200:
        raise Exception(f"API Error {response.status_code}: {response.text}")
        
    response_json = response.json()
    return response_json["data"][0]["embedding"]

def test_search():
    """Runs an interactive CLI loop allowing you to query your vector store."""
    print("=" * 60)
    print("🔍 COMPANY BRAIN V2 - VECTOR RETRIEVAL TESTER")
    print("=" * 60)
    print(f"Connected to Qdrant collection: '{COLLECTION_NAME}'")
    print("Type 'exit' or 'quit' to stop testing.\n")
    
    while True:
        query = input("🤔 Enter your search query/question: ").strip()
        
        if not query:
            continue
        if query.lower() in ['exit', 'quit']:
            print("👋 Exiting retrieval tester.")
            break
            
        print("📡 Embedding query via OpenRouter...")
        try:
            query_vector = get_query_embedding(query)
        except Exception as e:
            print(f"❌ Failed to get query embedding: {e}\n")
            continue
            
        print("⚡ Searching Qdrant vector database...")
        # Search for top 5 points using the modern Query API
        search_response = qdrant.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=5,
            with_payload=True 
        )
        search_results = search_response.points
        
        if not search_results:
            print("❓ No relevant chunks found for this query.\n")
            continue
            
        print(f"\n🎯 FOUND TOP {len(search_results)} RELEVANT CHUNKS:")
        print("-" * 60)
        
        for rank, hit in enumerate(search_results, 1):
            payload = hit.payload
            score = hit.score
            
            # Safely extract text and metadata values
            text_content = payload.get("text", "No text field found.")
            parent_id = payload.get("parent_id", "No parent ID linked.")
            
            # Find any markdown header properties stored in metadata
            headers = [f"{k}: {v}" for k, v in payload.items() if "Header" in k]
            header_context = " > ".join(headers) if headers else "Root/No Header"
            
            print(f"🔥 [RANK {rank}] | Match Score: {score:.4f}")
            print(f"📍 Document Section: {header_context}")
            print(f"🔗 Parent ID (Postgres Link): {parent_id}")
            print(f"📝 Text Snippet:\n{text_content[:400].strip()}")
            if len(text_content) > 400:
                print("...")
            print("-" * 60)
        print("\n")

if __name__ == "__main__":
    test_search()