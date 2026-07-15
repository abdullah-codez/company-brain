import json
from sqlmodel import Session, select
from database import engine
from models import RawDocument
from chunker import chunk_document

def export_chunks():
    with Session(engine) as session:
        statement = select(RawDocument).where(RawDocument.status == "pending")
        pending_docs = session.exec(statement).all()

        if not pending_docs:
            print("No pending documents found.")
            return

        all_chunks = []
        print(f"Chunking {len(pending_docs)} documents locally. This will be fast...")
        
        for doc in pending_docs:
            chunks = chunk_document(doc, chunk_size=1500, chunk_overlap=150)
            for item in chunks:
                all_chunks.append({
                    "text": item["enriched_text"],
                    "payload": item["payload"]
                })

        # Save to a flat JSON file
        with open("colab_input.json", "w") as f:
            json.dump(all_chunks, f)
            
        print(f"✓ Exported {len(all_chunks)} total chunks to 'colab_input.json'.")
        print("NEXT: Upload 'colab_input.json' to the root folder of your Google Drive.")

if __name__ == "__main__":
    export_chunks()