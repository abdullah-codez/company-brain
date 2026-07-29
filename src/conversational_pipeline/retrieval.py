import os
import psycopg2
import google.generativeai as genai
from dotenv import load_dotenv
from qdrant_client import QdrantClient

# 🆕 Import modular network hooks from your service file
from conversational_pipeline.reranker import get_query_embedding, get_reranked_results
#from reranker import get_query_embedding, get_reranked_results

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

# ==========================================
# 2. Local Database & Generation Logic
# ==========================================

def generate_answer(chat_history: list, context_blocks: list) -> str:
    """Builds a layout-enforced system instructions prompt WITH conversational memory."""
    compiled_context = "\n\n--- NEXT SECTION ---\n\n".join(context_blocks)
    
    # Format the chat history into a readable string for the LLM
    history_text = ""
    for msg in chat_history[:-1]: # Everything except the very last question
        role = "User" if msg["role"] == "user" else "Company Brain"
        history_text += f"{role}: {msg['content']}\n"
        
    latest_query = chat_history[-1]["content"]
    
    system_prompt = f"""
    You are 'Company Brain', an expert enterprise assistant. 
    Your task is to answer the user's latest question based strictly and exclusively on the provided context below.
    
    CRITICAL RULES:
    1. If the answer cannot be found in the provided context, you MUST politely state: "I'm sorry, but I don't have enough information in my current documents to answer that."
    2. Do NOT hallucinate, guess, or use outside internet knowledge.
    3. Synthesize the context into a clear, readable answer.
    4. TABLE FORMATTING: If the context contains tabular data, format it using strict Markdown table syntax.
    
    <CONVERSATION_HISTORY>
    {history_text if history_text else "No previous history."}
    </CONVERSATION_HISTORY>
    
    <CONTEXT>
    {compiled_context}
    </CONTEXT>
    
    Latest User Question: {latest_query}
    """
    
    response = llm_model.generate_content(system_prompt)
    return response.text

# ==========================================
# 3. API Execution Function (NEW)
# ==========================================
def get_rag_response(chat_history: list) -> dict:
    """Headless RAG execution for the FastAPI backend."""
    try:
        # 1. Extract just the latest query for the vector search
        latest_query = chat_history[-1]["content"]
        
        # 2. Embed query & Search
        query_vector = get_query_embedding(latest_query)
        search_response = qdrant.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=30,
            with_payload=True 
        )
        qdrant_hits = search_response.points
        
        if not qdrant_hits:
            return {"answer": "I'm sorry, but I couldn't find any documents matching your query.", "sources": []}
            
        # 3. Rerank (using the latest query)
        documents_to_rerank = [hit.payload.get("text", "") for hit in qdrant_hits]
        rerank_results = get_reranked_results(latest_query, documents_to_rerank)
        rerank_results.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        top_5_reranked = rerank_results[:5]
        
        # 4. Postgres Mapping & Source Collection
        parent_ids = set()
        sources = []
        for item in top_5_reranked:
            idx = item["index"]
            payload = qdrant_hits[idx].payload
            p_id = payload.get("parent_id")
            if p_id:
                parent_ids.add(p_id)
                doc_source = payload.get("source_file", f"Document ID: {p_id}")
                if doc_source not in sources:
                    sources.append(doc_source)
                    
        context_blocks = retrieve_parent_texts(parent_ids)
        
        if not context_blocks:
            return {"answer": "I found matching fragments but failed to resolve the parent documents.", "sources": []}
            
        # 5. Generate Answer (Pass the WHOLE history to the LLM)
        final_answer = generate_answer(chat_history, context_blocks)
        
        return {
            "answer": final_answer,
            "sources": sources
        }
        
    except Exception as e:
        print(f"Pipeline Error: {e}")
        return {"answer": f"An internal error occurred: {str(e)}", "sources": []}

# ==========================================
# 4. Main RAG Execution Loop (Updated for CLI testing)
# ==========================================
def run_rag_pipeline():
    print("=" * 80)
    print("🧠 COMPANY BRAIN V3 - ADVANCED MODULAR RAG")
    print("=" * 80)
    print("Type 'exit' to quit.\n")
    
    while True:
        query = input("🤔 Ask the Brain: ").strip()
        if not query: continue
        if query.lower() == 'exit': break
        
        # Now the CLI just calls the same API function
        result = get_rag_response(query)
        
        print("✨ ANSWER:")
        print("-" * 80)
        print(result["answer"])
        if result["sources"]:
            print("\n📚 Sources:", ", ".join(result["sources"]))
        print("-" * 80 + "\n")

if __name__ == "__main__":
    run_rag_pipeline()