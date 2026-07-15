import os
import requests
from dotenv import load_dotenv

# Load API Configurations
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    raise ValueError("❌ OPENROUTER_API_KEY not found in .env file!")

EMBED_MODEL = "nvidia/llama-nemotron-embed-vl-1b-v2:free"
RERANK_MODEL = "nvidia/llama-nemotron-rerank-vl-1b-v2:free"

def get_query_embedding(text: str) -> list:
    """Embeds the user query using the OpenRouter embedding endpoint."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings", 
        headers=headers, 
        json={"model": EMBED_MODEL, "input": [text]}
    )
    if response.status_code != 200:
        raise Exception(f"Embedding API Error {response.status_code}: {response.text}")
    return response.json()["data"][0]["embedding"]

def get_reranked_results(query: str, documents: list) -> list:
    """Sends a query and its candidate strings to the Nemotron Cross-Encoder."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": RERANK_MODEL,
        "query": query,
        "documents": documents
    }
    
    response = requests.post("https://openrouter.ai/api/v1/rerank", headers=headers, json=payload)
    
    if response.status_code != 200:
        raise Exception(f"Rerank API Error {response.status_code}: {response.text}")
        
    return response.json().get("results", [])