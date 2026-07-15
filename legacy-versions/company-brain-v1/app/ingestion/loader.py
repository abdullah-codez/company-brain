import os
import hashlib
import re
from pathlib import Path
from sqlmodel import Session
from database import engine, create_db_and_tables
from models import RawDocument

# Dynamically find the target directory based on the script's location
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
TARGET_DIR = ROOT_DIR / "handbook_source" / "handbook" / "content" / "handbook"

def generate_id(file_path: str) -> str:
    """Creates a unique hash for the document ID based on its path."""
    return hashlib.md5(file_path.encode('utf-8')).hexdigest()

def ingest_handbook():
    print("Initializing database tables...")
    create_db_and_tables()

    if not TARGET_DIR.exists():
        print(f"Error: Could not find path {TARGET_DIR}")
        return

    # OOM FIX: Do not wrap this in list(). It will evaluate lazily.
    generator = TARGET_DIR.rglob("*.md")
    print(f"Scanning directory: {TARGET_DIR} (This may take a moment...)")

    with Session(engine) as session:
        docs_added = 0
        docs_skipped = 0
        docs_failed = 0

        for file_path in generator:
            try:
                raw_content = file_path.read_text(encoding="utf-8", errors="ignore")
                
                title = None
                description = None
                clean_content = raw_content

                # YAML Frontmatter Parsing Logic
                if raw_content.startswith("---"):
                    parts = raw_content.split("---", 2)
                    if len(parts) >= 3:
                        frontmatter = parts[1]
                        clean_content = parts[2].strip() # Strip the clean text
                        
                        # Extract title
                        title_match = re.search(r'^title:\s*"?([^"\n]+)"?', frontmatter, re.MULTILINE)
                        if title_match: 
                            title = title_match.group(1).strip()
                            
                        # Extract description
                        desc_match = re.search(r'^description:\s*"?([^"\n]+)"?', frontmatter, re.MULTILINE)
                        if desc_match: 
                            description = desc_match.group(1).strip()

                # Skip files that are mostly empty (check the CLEAN content length)
                if len(clean_content.strip()) < 50:
                    docs_skipped += 1
                    continue

                relative_path = file_path.relative_to(TARGET_DIR)
                category = relative_path.parts[0] if len(relative_path.parts) > 1 else "general"
                
                relative_url_path = str(relative_path).replace("\\", "/").replace(".md", "")
                source_url = f"https://about.gitlab.com/handbook/{relative_url_path}"

                doc_id = generate_id(str(relative_path))

                existing_doc = session.get(RawDocument, doc_id)
                if not existing_doc:
                    new_doc = RawDocument(
                        id=doc_id,
                        file_path=str(relative_path),
                        category=category,
                        title=title,             
                        description=description, 
                        content=clean_content,   
                        source_url=source_url
                    )
                    session.add(new_doc)
                    docs_added += 1

                # Commit every 100 documents to prevent single-transaction crashes
                if docs_added > 0 and docs_added % 100 == 0:
                    session.commit()
                    print(f"Committed {docs_added} documents so far...")

            except Exception as e:
                # ENCODING FIX: Log the error and continue, don't crash the script
                print(f"Failed to process file {file_path}: {e}")
                docs_failed += 1
                continue

        # Final commit for the remaining documents
        try:
            session.commit()
        except Exception as e:
            print(f"Final commit failed: {e}")
            session.rollback()
        
        print(f"Ingestion Complete! Added: {docs_added} | Skipped: {docs_skipped} | Failed: {docs_failed}")

if __name__ == "__main__":
    ingest_handbook()