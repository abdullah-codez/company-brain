import json
import torch
from qdrant_client import QdrantClient
from fastembed import TextEmbedding
from transformers import AutoModelForSequenceClassification, AutoTokenizer

# 1. Initialize the Base Embedding Model (FastEmbed runs highly optimized on CPU)
print("Loading local Nomic 1.5 embedding model...")
embedding_model = TextEmbedding(model_name="nomic-ai/nomic-embed-text-v1.5")

# 2. Initialize the Cross-Encoder Re-ranker (BAAI/bge-reranker-base)
print("Loading local Cross-Encoder re-ranker model into memory...")
model_name = "BAAI/bge-reranker-base"
tokenizer = AutoTokenizer.from_pretrained(model_name)
rerank_model = AutoModelForSequenceClassification.from_pretrained(model_name)
rerank_model.eval() # Set model to evaluation mode for inference

# 3. Connect to local Qdrant container
qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "gitlab_handbook"

def test_reranked_retrieval(query: str, fetch_limit: int = 25, final_top_k: int = 5):
    print(f"\n🔍 Searching for: '{query}'")
    
    # STEP A: Initial Vector Search
    # Nomic explicitly requires the 'search_query: ' prefix for questions
    formatted_query = f"search_query: {query}"
    query_vector = list(embedding_model.embed([formatted_query]))[0].tolist()

    # Pull a wider net of candidate chunks (fetch_limit = 15)
    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=fetch_limit
    )
    
    points = results.points
    if not points:
        print("❌ No results found in Qdrant.")
        return

    print(f"📦 Retrieved {len(points)} candidate chunks from Qdrant. Re-ranking now...")

    # STEP B: Prepare data for the Cross-Encoder
    pairs = []
    for hit in points:
        chunk_text = hit.payload.get("text", "")
        # The re-ranker evaluates the raw query against the raw chunk text
        pairs.append([query, chunk_text])

    # STEP C: Compute Re-rank Scores on CPU
    with torch.no_grad():
        inputs = tokenizer(pairs, padding=True, truncation=True, return_tensors="pt", max_length=512)
        # Compute the logits and convert them to a list of scores
        scores = rerank_model(**inputs).logits.view(-1).tolist()

    # STEP D: Sort by the new Cross-Encoder scores
    ranked_results = []
    for idx, hit in enumerate(points):
        ranked_results.append({
            "hit": hit,
            "rerank_score": scores[idx]
        })
    
    # Sort descending (highest score first)
    ranked_results.sort(key=lambda x: x["rerank_score"], reverse=True)

    # STEP E: Display the Final Top K Results
    print(f"\n🎯 TOP {final_top_k} RE-RANKED RESULTS RETRIEVED\n" + "="*60)
    
    for i, item in enumerate(ranked_results[:final_top_k], 1):
        hit = item["hit"]
        score = item["rerank_score"]
        payload = hit.payload
        
        # Display both the new rerank score and the original vector score for comparison
        print(f"\n▼ RESULT {i} (Re-rank Score: {score:.4f} | Original Vector Score: {hit.score:.4f}) " + "▼"*10)
        print(f"📂 Category:   {payload.get('category')}")
        print(f"📄 Title:      {payload.get('title')}")
        print(f"🔗 Source URL: {payload.get('source_url')}")
        print("-" * 60)
        print(payload.get('text'))
        print("▲" * 60)

if __name__ == "__main__":
    # Test Question
    test_query = "Can I interview for multiple roles at the same time?"
    
    # Execute the pipeline: Fetch 15 from Qdrant, return the best 5
    test_reranked_retrieval(test_query, fetch_limit=15, final_top_k=5)