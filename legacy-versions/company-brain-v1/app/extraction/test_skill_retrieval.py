import json
from qdrant_client import QdrantClient
from fastembed import TextEmbedding

# 1. Initialize Qdrant Client and Local Nomic Model
print("🔌 Connecting to local Qdrant...")
qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "procedural_skills"

print("🧠 Loading local Nomic Embedding Model for query encoding...")
embedding_model = TextEmbedding(model_name="nomic-ai/nomic-embed-text-v1.5")

def test_procedural_retrieval(user_query: str, top_k: int = 3):
    print(f"\n🔍 User Query: '{user_query}'")
    print(f"⏳ Encoding query and searching top {top_k} matching skills...")
    
    # Format the query with Nomic's required prefix for retrieval tasks
    search_query = f"search_query: {user_query}"
    
    # Generate the query vector locally
    query_vector = list(embedding_model.embed([search_query]))[0].tolist()
    
    # Search Qdrant
    search_results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        with_payload=True
    ).points

    if not search_results:
        print("⚠ No matching skills found in the database.")
        return

    print(f"🎉 Found {len(search_results)} results:\n")
    print("=" * 80)
    
    for rank, hit in enumerate(search_results, 1):
        score = hit.score
        payload = hit.payload
        
        skill_name = payload.get("skill_name", "Unknown Skill")
        description = payload.get("description", "No description available")
        trigger = payload.get("trigger", "No trigger available")
        steps_count = len(payload.get("steps", []))
        
        print(f"Rank {rank} | Similarity Score: {score:.4f}")
        print(f"🛠 Skill Name: {skill_name}")
        print(f"📝 Description: {description}")
        print(f"⚡ Trigger: {trigger}")
        print(f"🔢 Total Steps: {steps_count}")
        print("-" * 40)
        print("📋 Previewing Extracted Steps:")
        
        # Print a clean, scannable summary of the steps for easy validation
        for step in payload.get("steps", []):
            step_num = step.get("step_number")
            action = step.get("action")
            tool = step.get("system_or_tool") or "N/A"
            print(f"  [{step_num}] ({tool}) -> {action}")
            
        print("=" * 80)

if __name__ == "__main__":
    # Test with a specific procedural request from the GitLab/Incident.io docs
    test_query = " If a customer sends a sensitive message on an informal channel like Slack, what steps should an employee use to log into the official system themselves?"
    test_procedural_retrieval(test_query, top_k=2)