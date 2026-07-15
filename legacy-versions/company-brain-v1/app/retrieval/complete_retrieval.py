import os
import torch
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from fastembed import TextEmbedding
from transformers import AutoModelForSequenceClassification, AutoTokenizer

# LangChain imports for the generation step
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

# Load environment variables
load_dotenv()
google_api_key = os.getenv("GOOGLE_API_KEY")

if not google_api_key:
    raise ValueError("❌ Error: GOOGLE_API_KEY must be in the .env file.")

# 1. Initialize the Base Embedding Model
print("Loading local Nomic 1.5 embedding model...")
embedding_model = TextEmbedding(model_name="nomic-ai/nomic-embed-text-v1.5")

# 2. Initialize the Cross-Encoder Re-ranker
print("Loading local Cross-Encoder re-ranker model into memory...")
model_name = "BAAI/bge-reranker-base"
tokenizer = AutoTokenizer.from_pretrained(model_name)
rerank_model = AutoModelForSequenceClassification.from_pretrained(model_name)
rerank_model.eval()

# 3. Connect to local Qdrant
qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "gitlab_handbook"

# 4. Initialize the Synthesis LLM
print("Loading Gemini 2.5 Flash for RAG synthesis...")
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    google_api_key=google_api_key,
    temperature=0  # Zero temperature for strictly factual, non-creative responses
)

# 5. Define the strict Anti-Hallucination Prompt
rag_prompt = PromptTemplate.from_template(
    """You are a helpful and precise corporate assistant. 
    Your task is to answer the user's question based ONLY on the provided context chunks retrieved from the company handbook.
    
    CRITICAL RULES:
    1. STRICT GROUNDING: You must base your answer exclusively on the provided context. Do not use outside knowledge.
    2. NO HALLUCINATION: If the answer is not contained within the context, you must clearly state: "I'm sorry, but I cannot find the answer to this question in the provided handbook data."
    3. CITE SOURCES: If applicable, mention the source title or category where you found the information to build trust.
    
    ====================
    CONTEXT CHUNKS:
    {context}
    ====================
    
    USER QUESTION: {query}
    
    ANSWER:"""
)

rag_chain = rag_prompt | llm

def conversational_rag_pipeline(query: str, fetch_limit: int = 30, final_top_k: int = 10):
    print(f"\n🔍 Searching for: '{query}'")
    
    # STEP A: Initial Vector Search
    formatted_query = f"search_query: {query}"
    query_vector = list(embedding_model.embed([formatted_query]))[0].tolist()

    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=fetch_limit
    )
    
    points = results.points
    if not points:
        print("❌ No results found in Qdrant.")
        return

    print(f"📦 Retrieved {len(points)} candidate chunks. Re-ranking now...")

    # STEP B: Prepare data for the Cross-Encoder
    pairs = []
    for hit in points:
        chunk_text = hit.payload.get("text", "")
        pairs.append([query, chunk_text])

    # STEP C: Compute Re-rank Scores on CPU
    with torch.no_grad():
        inputs = tokenizer(pairs, padding=True, truncation=True, return_tensors="pt", max_length=512)
        scores = rerank_model(**inputs).logits.view(-1).tolist()

    # STEP D: Sort by the new Cross-Encoder scores
    ranked_results = []
    for idx, hit in enumerate(points):
        ranked_results.append({
            "hit": hit,
            "rerank_score": scores[idx]
        })
    
    ranked_results.sort(key=lambda x: x["rerank_score"], reverse=True)
    top_chunks = ranked_results[:final_top_k]

    # STEP E: Format Context for the LLM
    print(f"\n🎯 Top {final_top_k} chunks selected. Reviewing Context before LLM generation...")
    print("="*80)
    
    context_blocks = []
    for i, item in enumerate(top_chunks, 1):
        payload = item["hit"].payload
        title = payload.get("title", "Unknown Source")
        text = payload.get("text", "")
        
        # --- NEW TEMPORARY DEBUG PRINT SECTION ---
        print(f"🏆 [RANK {i}] Source: {title}")
        print(f"📄 Text Payload:\n{text}\n")
        print("-" * 40)
        # -----------------------------------------
        
        context_blocks.append(f"[Source {i}: {title}]\n{text}")
        
    compiled_context = "\n\n".join(context_blocks)
    print("="*80)
    print("⏳ Generating answer...")

    # STEP F: Generate Answer
    response = rag_chain.invoke({
        "context": compiled_context,
        "query": query
    })

    # STEP G: Format and Display Output
    if isinstance(response.content, list):
        final_answer = response.content[0].get("text", "")
    else:
        final_answer = response.content

    print("\n" + "="*80)
    print("🗣️  FINAL ASSISTANT ANSWER")
    print("="*80)
    print(final_answer)
    print("="*80)

if __name__ == "__main__":
    # Test Question
    test_query = "Is there any corruption happening in Gitlab organisatin?"
    
    # Execute the pipeline
    conversational_rag_pipeline(test_query)