import os
import psycopg2
import google.generativeai as genai
from dotenv import load_dotenv
from qdrant_client import QdrantClient

# 🆕 Import modular network hooks from your service file
from reranker import get_query_embedding, get_reranked_results

# ==========================================
# 1. Configuration & Initializations
# ==========================================
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("❌ Missing GEMINI_API_KEY in .env file!")

# Initialize Gemini 2.5 Flash
genai.configure(api_key=GEMINI_API_KEY)
llm_model = genai.GenerativeModel('gemini-2.5-flash')

# V3 Qdrant Configuration
QDRANT_URL = "http://localhost:6337"
COLLECTION_NAME = "doc_store_children_v3"
qdrant = QdrantClient(url=QDRANT_URL)

# V3 Postgres DB Configuration
DB_PARAMS = {
    "dbname": "doc_store_v3",
    "user": os.getenv("POSTGRES_USER", "admin"),
    "password": os.getenv("POSTGRES_PASSWORD", "admin_password"),
    "host": "localhost",
    "port": "5434"
}

# ==========================================
# 2. Local Database & Generation Logic
# ==========================================
def retrieve_parent_texts(parent_ids: set) -> list:
    """Fetches the unique unchunked parent contexts from PostgreSQL."""
    if not parent_ids:
        return []
        
    id_tuple = tuple(parent_ids)
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()
    
    if len(id_tuple) == 1:
        cur.execute("SELECT content FROM parent_chunks WHERE id = %s;", (id_tuple[0],))
    else:
        cur.execute("SELECT content FROM parent_chunks WHERE id IN %s;", (id_tuple,))
        
    results = cur.fetchall()
    cur.close()
    conn.close()
    
    return [row[0] for row in results]

def generate_answer(query: str, context_blocks: list) -> str:
    """Builds a layout-enforced system instructions prompt for clean Markdown rendering."""
    compiled_context = "\n\n--- NEXT SECTION ---\n\n".join(context_blocks)
    
    system_prompt = f"""
    You are 'Company Brain', an expert enterprise assistant. 
    Your task is to answer the user's question based strictly and exclusively on the provided context below.
    
    CRITICAL RULES:
    1. If the answer cannot be found in the provided context, you MUST politely state: "I'm sorry, but I don't have enough information in my current documents to answer that."
    2. Do NOT hallucinate, guess, or use outside internet knowledge.
    3. Synthesize the context into a clear, readable answer.
    4. TABLE FORMATTING: If the context contains tabular data, you MUST format it using strict, standard Markdown table syntax. Ensure columns are properly separated by single pipes `|` and include a valid header separator `|---|---|`. Do not output raw text spacing.
    
    <CONTEXT>
    {compiled_context}
    </CONTEXT>
    
    User Question: {query}
    """
    
    response = llm_model.generate_content(system_prompt)
    return response.text

# ==========================================
# 3. Main RAG Execution Loop
# ==========================================
def run_rag_pipeline():
    print("=" * 80)
    print("🧠 COMPANY BRAIN V3 - ADVANCED MODULAR RAG")
    print("   (Qdrant Search -> Service Rerank -> Postgres Map -> Gemini)")
    print("=" * 80)
    print("Type 'exit' to quit.\n")
    
    while True:
        query = input("🤔 Ask the Brain: ").strip()
        if not query: continue
        if query.lower() == 'exit': break
        
        try:
            # 1. Embed via Modular Service
            print("   [1/5] Embedding query via service...")
            query_vector = get_query_embedding(query)
            
            # 2. Broad Vector Search
            print("   [2/5] Querying Qdrant index (Broad Net: Top 30)...")
            search_response = qdrant.query_points(
                collection_name=COLLECTION_NAME,
                query=query_vector,
                limit=30,
                with_payload=True 
            )
            qdrant_hits = search_response.points
            
            if not qdrant_hits:
                print("❌ No matching text blocks found.\n")
                continue
                
            # 3. Rerank via Modular Service
            print("   [3/5] Offloading to cross-encoder model for verification...")
            documents_to_rerank = [hit.payload.get("text", "") for hit in qdrant_hits]
            rerank_results = get_reranked_results(query, documents_to_rerank)
            
            # Sort explicitly by relevance score and extract top 5
            rerank_results.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
            top_5_reranked = rerank_results[:5]
            
            # 4. Relational Database Mapping (Unique Parents Only)
            print("   [4/5] Pulling unbroken structural pages from Postgres...")
            parent_ids = set()
            for item in top_5_reranked:
                idx = item["index"]
                p_id = qdrant_hits[idx].payload.get("parent_id")
                if p_id:
                    parent_ids.add(p_id)
                    
            context_blocks = retrieve_parent_texts(parent_ids)
            print(f"         -> Resolved to {len(context_blocks)} unique parent narrative block(s).")
            
            if not context_blocks:
                print("❌ Failed to resolve relational database pointers.\n")
                continue
                
            # 5. Execution and Structured Print
            print("   [5/5] Grounding information inside context window...\n")
            final_answer = generate_answer(query, context_blocks)
            
            print("✨ ANSWER:")
            print("-" * 80)
            print(final_answer)
            print("-" * 80 + "\n")
            
        except Exception as e:
            print(f"\n❌ Pipeline Error: {e}\n")

if __name__ == "__main__":
    run_rag_pipeline()