import uuid
from sqlmodel import Session, select
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from fastembed import TextEmbedding

from database import engine
from models import RawDocument
from chunker import chunk_document

# 1. Initialize FastEmbed with Nomic 1.5 (Downloads automatically on first run)
print("Initializing FastEmbed with nomic-ai/nomic-embed-text-v1.5...")
embedding_model = TextEmbedding(model_name="nomic-ai/nomic-embed-text-v1.5")

# 2. Connect to local Qdrant container
qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "gitlab_handbook"

# 3. Collection Reset Logic to handle Dimension change (1024 -> 768)
if qdrant.collection_exists(COLLECTION_NAME):
    # Check if existing collection matches Nomic dimensions
    info = qdrant.get_collection(COLLECTION_NAME)
    if info.config.params.vectors.size != 768:
        print(f"⚠️ Vector size mismatch detected. Deleting old collection to recreate for Nomic (768 dims)...")
        qdrant.delete_collection(COLLECTION_NAME)

if not qdrant.collection_exists(COLLECTION_NAME):
    print(f"Creating fresh Qdrant collection: {COLLECTION_NAME} (768 Dimensions)")
    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=768, distance=Distance.COSINE),
    )

def process_and_embed():
    with Session(engine) as session:
        # 4. Auto-Reset PostgreSQL Sync: Turn 'embedded' docs back to 'pending' if switching models
        embedded_count_statement = select(RawDocument).where(RawDocument.status == "embedded")
        embedded_docs = session.exec(embedded_count_statement).all()
        if embedded_docs:
            print(f"🔄 Resetting {len(embedded_docs)} previously embedded documents back to 'pending' for Nomic integration...")
            for doc in embedded_docs:
                doc.status = "pending"
            session.commit()

        # Select all pending documents
        statement = select(RawDocument).where(RawDocument.status == "pending")
        pending_docs = session.exec(statement).all()

        if not pending_docs:
            print("No pending documents found to embed!")
            return

        print(f"Starting FastEmbed batch pipeline for {len(pending_docs)} documents...\n")

        DB_COMMIT_BATCH_SIZE = 25
        processed_count = 0

        for doc in pending_docs:
            chunks = chunk_document(doc, chunk_size=1500, chunk_overlap=150)
            
            if not chunks:
                doc.status = "skipped"
                processed_count += 1
                if processed_count % DB_COMMIT_BATCH_SIZE == 0:
                    session.commit()
                continue
                
            # Prepare strings for batch extraction
            texts_to_embed = [item["enriched_text"] for item in chunks]
            
            try:
                # 5. FastEmbed local execution (Incredibly fast ONNX inference)
                # .embed() returns an iterator, list() forces immediate execution
                embeddings = list(embedding_model.embed(texts_to_embed))
                
                points_to_insert = []
                for item, embedding_vector in zip(chunks, embeddings):
                    points_to_insert.append(
                        PointStruct(
                            id=str(uuid.uuid4()), 
                            vector=embedding_vector.tolist(), # Convert numpy array to standard python list
                            payload=item["payload"]
                        )
                    )
                
                # Bulk upsert to Qdrant
                if points_to_insert:
                    qdrant.upsert(
                        collection_name=COLLECTION_NAME,
                        points=points_to_insert
                    )
                
                doc.status = "embedded"
                print(f"  ✓ Processed: {doc.file_path} ({len(points_to_insert)} chunks embedded via ONNX)")
                
            except Exception as e:
                print(f"  ❌ Error processing {doc.file_path}: {e}")
                continue
                
            processed_count += 1
            
            if processed_count % DB_COMMIT_BATCH_SIZE == 0:
                session.commit()
                print(f"  💾 Database Checkpoint: {processed_count} documents safely committed.")

        session.commit()
        print("Batch Complete! All documents processed into Qdrant using FastEmbed.")

if __name__ == "__main__":
    process_and_embed()