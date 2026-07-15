import json
import uuid
from sqlmodel import Session
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from database import engine
from models import RawDocument

qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "gitlab_handbook"

# Ensure collection exists for 768 dimensions (Nomic 1.5)
if not qdrant.collection_exists(COLLECTION_NAME):
    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=768, distance=Distance.COSINE),
    )

def import_vectors():
    print("Loading finished vectors from Colab output...")
    with open("colab_output.json", "r") as f:
        data = json.load(f)
        
    points_to_insert = []
    processed_doc_ids = set()

    print("Uploading to Qdrant...")
    for item in data:
        payload = item["payload"]
        points_to_insert.append(
            PointStruct(
                id=str(uuid.uuid4()),
                vector=item["vector"],
                payload=payload
            )
        )
        processed_doc_ids.add(payload["document_id"])
        
        # Insert in batches of 2000 to keep memory usage low
        if len(points_to_insert) >= 2000:
            qdrant.upsert(collection_name=COLLECTION_NAME, points=points_to_insert)
            points_to_insert = []
            
    # Insert whatever is left over
    if points_to_insert:
        qdrant.upsert(collection_name=COLLECTION_NAME, points=points_to_insert)

    print("Updating PostgreSQL statuses...")
    with Session(engine) as session:
        for doc_id in processed_doc_ids:
            doc = session.get(RawDocument, doc_id)
            if doc:
                doc.status = "embedded"
        session.commit()
        
    print("✓ Import complete! Your local Qdrant is fully populated and ready for RAG.")

if __name__ == "__main__":
    import_vectors()