import os
import requests
import psycopg2
import google.generativeai as genai
from dotenv import load_dotenv
from qdrant_client import QdrantClient

# ==========================================
# 1. Configuration & Initializations
# ==========================================
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not OPENROUTER_API_KEY or not GEMINI_API_KEY:
    raise ValueError("❌ Missing API Keys in .env file!")

# Initialize Gemini 2.5 Flash
genai.configure(api_key=GEMINI_API_KEY)
# We use gemini-2.5-flash as it is lightning fast and handles large context windows beautifully
llm_model = genai.GenerativeModel('gemini-2.5-flash') 

# Initialize Qdrant
QDRANT_URL = "http://localhost:6335"
EMBED_MODEL = "nvidia/llama-nemotron-embed-vl-1b-v2:free"
COLLECTION_NAME = "doc_store_children_cloud"
qdrant = QdrantClient(url=QDRANT_URL)

# Postgres DB Configuration
DB_PARAMS = {
    "dbname": "doc_store",
    "user": "admin",
    "password": "admin_password",
    "host": "localhost",
    "port": "5433"
}

# ==========================================
# 2. Pipeline Functions
# ==========================================
def get_query_embedding(text: str) -> list:
    """Embeds the query using OpenRouter."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings", 
        headers=headers, 
        json={"model": EMBED_MODEL, "input": [text]}
    )
    if response.status_code != 200:
        raise Exception(f"API Error {response.status_code}: {response.text}")
    return response.json()["data"][0]["embedding"]

def retrieve_parent_texts(parent_ids: set) -> list:
    """Fetches the full, unchunked parent sections from PostgreSQL."""
    if not parent_ids:
        return []
        
    # Convert set to tuple for the SQL IN clause
    id_tuple = tuple(parent_ids)
    
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()
    
    # If there's only 1 ID, the tuple syntax needs a trailing comma for psycopg2
    if len(id_tuple) == 1:
        query = "SELECT content FROM parent_chunks WHERE id = %s;"
        cur.execute(query, (id_tuple[0],))
    else:
        query = "SELECT content FROM parent_chunks WHERE id IN %s;"
        cur.execute(query, (id_tuple,))
        
    results = cur.fetchall()
    cur.close()
    conn.close()
    
    # Extract the text from the returned rows
    return [row[0] for row in results]

def generate_answer(query: str, context_blocks: list) -> str:
    """Builds a strict prompt and calls Gemini 2.5 Flash."""
    # Combine all retrieved parent blocks into one massive context string
    compiled_context = "\n\n--- NEXT SECTION ---\n\n".join(context_blocks)
    
    # Strict anti-hallucination prompt
    system_prompt = f"""
    You are 'Company Brain', an expert enterprise assistant. 
    Your task is to answer the user's question based strictly and exclusively on the provided context below.
    
    CRITICAL RULES:
    1. If the answer cannot be found in the provided context, you MUST politely state: "I'm sorry, but I don't have enough information in my current documents to answer that."
    2. Do NOT hallucinate, guess, or use outside internet knowledge.
    3. Synthesize the context into a clear, readable answer.
    4. If the context contains markdown tables or lists, preserve their structure in your answer if relevant.
    
    <CONTEXT>
    {compiled_context}
    </CONTEXT>
    
    User Question: {query}
    """
    
    response = llm_model.generate_content(system_prompt)
    return response.text

# ==========================================
# 3. Main Execution Loop
# ==========================================
def run_rag_pipeline():
    print("=" * 60)
    print("🧠 COMPANY BRAIN V2 - FULL RAG PIPELINE (Parent-Child)")
    print("=" * 60)
    print("Type 'exit' to quit.\n")
    
    while True:
        query = input("🤔 Ask the Brain: ").strip()
        if not query: continue
        if query.lower() == 'exit': break
        
        try:
            # Step 1: Embed Query
            print("   [1/4] Embedding query...")
            query_vector = get_query_embedding(query)
            
            # Step 2: Search Qdrant for top 3 children
            print("   [2/4] Searching vector space (Top 3)...")
            search_response = qdrant.query_points(
                collection_name=COLLECTION_NAME,
                query=query_vector,
                limit=3,
                with_payload=True 
            )
            
            # Extract unique Parent IDs using a Set (automatically handles deduplication)
            parent_ids = set()
            for hit in search_response.points:
                p_id = hit.payload.get("parent_id")
                if p_id:
                    parent_ids.add(p_id)
            
            print(f"   [3/4] Found {len(search_response.points)} chunks mapping to {len(parent_ids)} unique Parent(s). Fetching full context...")
            
            # Step 3: Fetch massive context from Postgres
            context_blocks = retrieve_parent_texts(parent_ids)
            
            if not context_blocks:
                print("❌ Failed to retrieve context from database.\n")
                continue
                
            # Step 4: Generate Answer
            print("   [4/4] Generating strict response via Gemini 2.5 Flash...\n")
            final_answer = generate_answer(query, context_blocks)
            
            print("✨ ANSWER:")
            print("-" * 60)
            print(final_answer)
            print("-" * 60 + "\n")
            
        except Exception as e:
            print(f"\n❌ Pipeline Error: {e}\n")

if __name__ == "__main__":
    run_rag_pipeline()