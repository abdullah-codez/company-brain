import os
import glob
import uuid
import psycopg2
from psycopg2.extras import Json
from dotenv import load_dotenv
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# 1. Configuration & Initialization
load_dotenv()
GDRIVE_PATH = os.getenv("GDRIVE_PROJECT_PATH")

if not GDRIVE_PATH:
    raise ValueError("❌ GDRIVE_PROJECT_PATH not found in .env file!")

# Isolated DB Configuration for v3 (Port 5434)
DB_PARAMS = {
    "dbname": "doc_store_v3",
    "user": os.getenv("POSTGRES_USER", "admin"),
    "password": os.getenv("POSTGRES_PASSWORD", "admin_password"),
    "host": "localhost",
    "port": "5434" 
}

# def FLUSH_POSTGRES():
#     """⚠️ TEMPORARY FUNCTION: Drops the parent_chunks table."""
#     print("\n🧹 Flushing PostgreSQL 'parent_chunks' table...")
#     try:
#         conn = psycopg2.connect(**DB_PARAMS)
#         cur = conn.cursor()
#         cur.execute("DROP TABLE IF EXISTS parent_chunks;")
#         conn.commit()
#         cur.close()
#         conn.close()
#         print("✅ PostgreSQL table flushed.")
#     except Exception as e:
#         print(f"⚠️ PostgreSQL Flush Error: {e}")


# 2. Database Functions
def init_db():
    """Creates the v3 parent_chunks table if it doesn't exist."""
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
    print("✅ V3 PostgreSQL Database Initialized on port 5434.")

def store_parent_chunk(chunk_id, content, metadata):
    """Inserts a parent chunk into PostgreSQL."""
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO parent_chunks (id, content, metadata) VALUES (%s, %s, %s)",
        (str(chunk_id), content, Json(metadata))
    )
    conn.commit()
    cur.close()
    conn.close()

# 3. Processing Functions
def smart_aggregate_sections(sections, target_size=2500):
    """Glues small markdown sections together up to the target size."""
    aggregated_parents = []
    current_text = ""
    current_metadata = {}

    for doc in sections:
        text = doc.page_content
        
        if len(current_text) + len(text) > target_size and current_text != "":
            aggregated_parents.append(Document(page_content=current_text, metadata=current_metadata))
            current_text = text
            current_metadata = doc.metadata
        else:
            if current_text:
                current_text += "\n\n" + text
            else:
                current_text = text
                current_metadata = doc.metadata

    if current_text:
        aggregated_parents.append(Document(page_content=current_text, metadata=current_metadata))

    return aggregated_parents

def process_document(file_path):
    """Reads the MD file, applies smart aggregation, stores parents, and returns children."""
    print(f"\n📄 Reading: {os.path.basename(file_path)}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    # A. Semantic Split
    headers_to_split_on = [("#", "Header 1"), ("##", "Header 2"), ("###", "Header 3")]
    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on, 
        strip_headers=False
    )
    raw_sections = markdown_splitter.split_text(md_text)
    
    # B. Smart Aggregation
    parent_docs = smart_aggregate_sections(raw_sections, target_size=2500)
    print(f"🔪 Aggregated into {len(parent_docs)} perfectly sized Parent Chunks.")

    # C. Strict Child Splitter (1000/200 chars)
    child_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )

    all_children = []

    # D. Database Storage & Linking
    for p_doc in parent_docs:
        parent_id = uuid.uuid4()
        
        # Ensure source file is tracked
        p_doc.metadata["source_file"] = os.path.basename(file_path)
        
        # 💾 Store the massive parent chunk directly into PostgreSQL
        store_parent_chunk(parent_id, p_doc.page_content, p_doc.metadata)
        
        # Split this parent into children
        child_docs = child_splitter.split_documents([p_doc])
        
        for c_doc in child_docs:
            # 🔗 Link the child to the parent's database ID
            c_doc.metadata["parent_id"] = str(parent_id)
            c_doc.metadata["source_file"] = p_doc.metadata["source_file"]
            all_children.append(c_doc)

    print(f"👶 Generated {len(all_children)} linked Child Chunks.")
    return all_children

if __name__ == "__main__":
    # Ensure the Postgres database is ready to receive data
    init_db()
    
    extracted_data_dir = os.path.join(GDRIVE_PATH, "extracted_data")
    md_files = glob.glob(os.path.join(extracted_data_dir, "*.md"))
    
    if not md_files:
        print(f"❌ No .md files found in '{extracted_data_dir}'.")
    else:
        print(f"\n🔍 Found {len(md_files)} markdown file(s) in Google Drive.")
        
        total_children = 0
        
        # Process every file in the directory
        for md_file in md_files:
            child_chunks = process_document(md_file)
            total_children += len(child_chunks)

        print(f"\n✅ Pipeline Complete! {total_children} total child chunks ready for vectorization.")