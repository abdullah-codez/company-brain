import psycopg2
from psycopg2.extras import RealDictCursor
import random

# Isolated DB Configuration mapping to your new container (Port 5433)
DB_PARAMS = {
    "dbname": "doc_store",
    "user": "admin",
    "password": "admin_password",
    "host": "localhost",
    "port": "5433"
}

def run_diagnostic():
    """Connects to Postgres and executes structural data integrity checks."""
    try:
        # Using RealDictCursor lets us access columns by name easily
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        print("=" * 60)
        print("📊 RUNNING PROGRAMMATIC INTEGRITY CHECKS")
        print("=" * 60)
        
        # Check total parent count
        cur.execute("SELECT COUNT(*) as total FROM parent_chunks;")
        total_parents = cur.fetchone()["total"]
        print(f"Total Parent Sections Stored: {total_parents}")
        
        if total_parents == 0:
            print("❌ No data found in parent_chunks table. Run chunker.py first.")
            return

        # 1. Identify Potential Anomalies: Tiny Chunks (< 50 chars)
        cur.execute("""
            SELECT id, LENGTH(content) as char_count, LEFT(content, 60) as preview 
            FROM parent_chunks 
            WHERE LENGTH(content) < 50 
            ORDER BY char_count ASC;
        """)
        tiny_chunks = cur.fetchall()
        print(f"\n⚠️ Tiny Parent Chunks Detected (< 50 chars): {len(tiny_chunks)}")
        for chunk in tiny_chunks[:5]:  # Show top 5 anomaly candidates
            print(f"  - ID: {chunk['id']} | Size: {chunk['char_count']} chars | Preview: {chunk['preview'].strip()}...")

        # 2. Identify Potential Anomalies: Massive Chunks (> 25,000 chars)
        # Slicing at 25k chars since books can have long chapters without markdown subheaders
        cur.execute("""
            SELECT id, LENGTH(content) as char_count, LEFT(content, 60) as preview 
            FROM parent_chunks 
            WHERE LENGTH(content) > 25000 
            ORDER BY char_count DESC;
        """)
        massive_chunks = cur.fetchall()
        print(f"\n⚠️ Outsized Parent Chunks Detected (> 25k chars): {len(massive_chunks)}")
        for chunk in massive_chunks[:5]:
            print(f"  - ID: {chunk['id']} | Size: {chunk['char_count']} chars | Preview: {chunk['preview'].strip()}...")

        # 3. Statistical Metadata Check
        cur.execute("""
            SELECT 
                MIN(LENGTH(content)) as min_len, 
                MAX(LENGTH(content)) as max_len, 
                AVG(LENGTH(content))::INT as avg_len 
            FROM parent_chunks;
        """)
        stats = cur.fetchone()
        print(f"\n📈 Distribution Summary:")
        print(f"  - Shortest Parent Section: {stats['min_len']} chars")
        print(f"  - Longest Parent Section:  {stats['max_len']} chars")
        print(f"  - Average Section Length:  {stats['avg_len']} chars")

        # =================================================================
        # STATISTICAL SPOT-CHECKING (The 5% Rule)
        # =================================================================
        print("\n" + "=" * 60)
        print("🎲 RUNNING RANDOM SAMPLE SPOT-CHECKS")
        print("=" * 60)
        
        # Fetch all parent chunks to pull a clean random sample from memory
        cur.execute("SELECT id, content, metadata FROM parent_chunks;")
        all_parents = cur.fetchall()
        
        # Pull 3 random distinct parent sections to visually check the text boundary quality
        sample_size = min(3, len(all_parents))
        sampled_records = random.sample(all_parents, sample_size)
        
        for idx, record in enumerate(sampled_records, 1):
            metadata = record['metadata'] if record['metadata'] else {}
            # Reconstruct which header level caught this chunk
            header_source = next((f"{k}: {v}" for k, v in metadata.items() if "Header" in k), "Unknown Section")
            
            print(f"\n🔍 [SAMPLE {idx}] | ID: {record['id']} | Target: {header_source}")
            print(f"Content Length: {len(record['content'])} characters")
            print("-" * 40)
            # Print the first 400 characters to verify sentence structure and docling flags
            print(record['content'][:400].strip() + "\n...")
            print("-" * 40)

        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error executing script: {e}")

if __name__ == "__main__":
    run_diagnostic()