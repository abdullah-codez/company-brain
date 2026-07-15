import time
from sqlmodel import Session, select
from database import engine
from models import RawDocument
from chunker import chunk_document

def count_total_chunks():
    start_time = time.time()
    
    with Session(engine) as session:
        # Fetch all pending documents
        statement = select(RawDocument).where(RawDocument.status == "pending")
        pending_docs = session.exec(statement).all()

        if not pending_docs:
            print("No pending documents found to analyze!")
            return

        total_docs = len(pending_docs)
        print(f"Analyzing chunking strategy across {total_docs} documents...\n")

        total_chunks = 0
        skipped_docs = 0
        processed_docs = 0

        for doc in pending_docs:
            # Run through the pipeline (in-memory only, no API calls)
            chunks = chunk_document(doc, chunk_size=1500, chunk_overlap=150)
            
            if not chunks:
                skipped_docs += 1
                continue
                
            total_chunks += len(chunks)
            processed_docs += 1

            # Print a progress update every 500 documents so you know it's working
            if processed_docs % 500 == 0:
                print(f"  Processed {processed_docs}/{total_docs} documents... Running chunk count: {total_chunks}")

        elapsed_time = time.time() - start_time

        print("\n" + "="*50)
        print("📊 CHUNKING SIMULATION RESULTS")
        print("="*50)
        print(f"Total Documents Evaluated:  {total_docs}")
        print(f"Successfully Chunked:      {processed_docs}")
        print(f"Skipped (Empty/Too Short): {skipped_docs}")
        print(f"🔹 TOTAL VECTORS TO BE MADE: {total_chunks}")
        print(f"Average Chunks Per Doc:    {total_chunks / max(1, processed_docs):.2f}")
        print(f"Execution Time:            {elapsed_time:.2f} seconds")
        print("="*50)

if __name__ == "__main__":
    count_total_chunks()