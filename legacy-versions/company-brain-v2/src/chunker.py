import os
import glob
import uuid
import psycopg2
from psycopg2.extras import Json
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

# 1. Isolated DB Configuration (Port 5433)
DB_PARAMS = {
    "dbname": "doc_store",
    "user": "admin",
    "password": "admin_password",
    "host": "localhost",
    "port": "5433" 
}

def init_db():
    """Creates the parent_chunks table if it doesn't exist."""
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS parent_chunks (
            id UUID PRIMARY KEY,
            content TEXT NOT NULL,
            metadata JSONB
        );
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("✅ PostgreSQL Database Initialized.")

def store_parent_chunk(chunk_id, content, metadata):
    """Inserts a parent chunk into the PostgreSQL database."""
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO parent_chunks (id, content, metadata) VALUES (%s, %s, %s)",
        (str(chunk_id), content, Json(metadata))
    )
    conn.commit()
    cur.close()
    conn.close()

def process_document(file_path):
    """Reads the MD file, splits into Parents, stores them, and generates Children."""
    print(f"📄 Reading file...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    # 1. Define Parent Splitter (Slices based on Markdown Headers)
    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3")
    ]
    
    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on, 
        strip_headers=False
    )
    
    parent_docs = markdown_splitter.split_text(md_text)
    print(f"🔪 Sliced into {len(parent_docs)} Parent Chunks based on headers.")

    # 2. Define Child Splitter (Recursive 1000/200)
    child_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", ".", " ", ""]
    )

    all_children = []

    # 3. Process and Link
    for p_doc in parent_docs:
        parent_id = uuid.uuid4()
        
        # Save the massive parent chunk to Postgres
        store_parent_chunk(parent_id, p_doc.page_content, p_doc.metadata)

        # Split this parent into smaller children for Qdrant
        child_docs = child_splitter.split_documents([p_doc])
        
        for c_doc in child_docs:
            # Attach the parent UUID to the child's metadata
            c_doc.metadata["parent_id"] = str(parent_id)
            all_children.append(c_doc)

    print(f"👶 Generated {len(all_children)} Child Chunks.")
    return all_children

if __name__ == "__main__":
    init_db()
    
    # 🆕 Dynamically resolve absolute paths
    # 1. Get the directory where chunker.py lives (the 'src' folder)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # 2. Go one level up to the root, then into the 'data' folder
    data_directory = os.path.abspath(os.path.join(script_dir, "..", "data"))
    
    md_files = glob.glob(os.path.join(data_directory, "*.md"))
    
    if not md_files:
        print(f"❌ No .md files found in the '{data_directory}/' directory.")
    else:
        print(f"\n🔍 Found {len(md_files)} markdown file(s) to process.")
        
        total_child_chunks = 0
        
        # Loop through every file it found
        for md_file in md_files:
            print(f"\n--- Processing: {md_file} ---")
            child_chunks = process_document(md_file)
            total_child_chunks += len(child_chunks)
            print("\n===== FIRST CHILD CHUNK =====")
            print(child_chunks[0].page_content[:500])
            print(child_chunks[0].metadata)
            
            # Print a quick preview of the first chunk of each file to verify
            if child_chunks:
                print(f"🔗 Example Parent ID linked: {child_chunks[0].metadata.get('parent_id')}")

        print(f"\n✅ Pipeline Complete! Successfully processed {len(md_files)} file(s) and generated {total_child_chunks} total child chunks.")