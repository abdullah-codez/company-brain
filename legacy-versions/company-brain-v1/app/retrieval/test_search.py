from qdrant_client import QdrantClient
from fastembed import TextEmbedding

print("Loading local Nomic 1.5 model into memory...")
# FastEmbed will handle this on your CPU almost instantly
embedding_model = TextEmbedding(model_name="nomic-ai/nomic-embed-text-v1.5")

# Connect to your local Qdrant container
qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "gitlab_handbook"

def test_retrieval(query: str, top_k: int = 5):
    print(f"\n🔍 Searching for: '{query}'")
    
    # CRITICAL: Nomic explicitly requires the 'search_query: ' prefix for questions
    formatted_query = f"search_query: {query}"
    
    # Generate the vector for the question
    query_vector = list(embedding_model.embed([formatted_query]))[0].tolist()

    # Perform Cosine Similarity search in Qdrant
    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k
    )

    print(f"\n🎯 TOP {top_k} RESULTS RETRIEVED\n" + "="*60)
    
    # CHANGED: Added .points to loop over individual ScoredPoint objects
    for i, hit in enumerate(results.points, 1):
        payload = hit.payload
        # Score ranges from 0 to 1 (closer to 1.0 means higher mathematical relevance)
        score = hit.score 
        
        print(f"\n▼ RESULT {i} (Similarity Score: {score:.4f}) " + "▼"*20)
        print(f"📂 Category:   {payload.get('category')}")
        print(f"📄 Title:      {payload.get('title')}")
        print(f"🔗 Source URL: {payload.get('source_url')}")
        print("-" * 60)
        print(payload.get('text'))
        print("▲" * 60)

if __name__ == "__main__":
    # Test 1: Highly specific procedural question
    test_retrieval("For an AI feature to officially reach the 'Beta' maturity level, how many users are required for solution validation, and do they need to be internal or external users?")
    
    # Test 2: Broad conceptual question
    # test_retrieval("How does the engineering team handle incident response and disaster recovery?")
