import os
import torch
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from fastembed import TextEmbedding
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

load_dotenv()
google_api_key = os.getenv("GOOGLE_API_KEY")

# Models load once on import
embedding_model = TextEmbedding(model_name="nomic-ai/nomic-embed-text-v1.5")
model_name = "BAAI/bge-reranker-base"
tokenizer = AutoTokenizer.from_pretrained(model_name)
rerank_model = AutoModelForSequenceClassification.from_pretrained(model_name)
rerank_model.eval()

qdrant = QdrantClient(url="http://localhost:6333")
llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", google_api_key=google_api_key, temperature=0)

def conversational_rag_pipeline(query: str, history: list = None, fetch_limit: int = 40, final_top_k: int = 5):
    if history is None:
        history = []
        
    formatted_query = f"search_query: {query}"
    query_vector = list(embedding_model.embed([formatted_query]))[0].tolist()

    results = qdrant.query_points(collection_name="gitlab_handbook", query=query_vector, limit=fetch_limit)
    points = results.points
    if not points: return "No results."

    pairs = [[query, hit.payload.get("text", "")] for hit in points]
    with torch.no_grad():
        inputs = tokenizer(pairs, padding=True, truncation=True, return_tensors="pt", max_length=512)
        scores = rerank_model(**inputs).logits.view(-1).tolist()

    ranked = sorted([{"hit": hit, "score": scores[i]} for i, hit in enumerate(points)], key=lambda x: x["score"], reverse=True)
    
    context = "\n\n".join([f"[Source: {item['hit'].payload.get('title')}]\n{item['hit'].payload.get('text')}" for item in ranked[:final_top_k]])
    
    # Format the history into a readable string (limiting to the last 4 messages to save tokens)
    formatted_history = "No previous history."
    if history:
        formatted_history = ""
        for msg in history[-4:]:
            # Handle both Pydantic models (from FastAPI) and standard dictionaries (from local testing)
            role = msg.role if hasattr(msg, 'role') else msg.get('role', 'unknown')
            content = msg.content if hasattr(msg, 'content') else msg.get('content', '')
            formatted_history += f"{role.upper()}: {content}\n"
    
    # Updated Prompt to inject the history
    rag_prompt = PromptTemplate.from_template(
        """You are a precise corporate assistant. Answer based ONLY on the provided context.
        
        PREVIOUS CONVERSATION HISTORY:
        {history}
        
        ====================
        HANDBOOK CONTEXT:
        {context}
        ====================
        
        CURRENT QUESTION: {query}
        
        ANSWER:"""
    )
    
    # Pass the formatted history into the invoke command
    response = (rag_prompt | llm).invoke({
        "context": context, 
        "query": query,
        "history": formatted_history
    })
    
    return response.content

if __name__ == "__main__":
    # You can now test it locally with fake history if needed!
    fake_history = [{"role": "user", "content": "What is the policy on equal opportunity?"}]
    print(conversational_rag_pipeline("Does that include remote workers?", history=fake_history))