from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List

# Import the new headless API function
from conversational_pipeline.retrieval import get_rag_response

router = APIRouter()

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    session_id: str
    messages: List[Message]

@router.post("/query")
async def chat_query(request: ChatRequest):
    try:
        # 1. Pass the ENTIRE message history to the RAG pipeline
        # We convert the Pydantic objects to a list of dicts for easier handling
        chat_history = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        
        # 2. Run the actual database retrieval pipeline
        pipeline_output = get_rag_response(chat_history)
        
        # 3. Return exact schema Streamlit expects
        return {
            "response": pipeline_output.get("answer", "I couldn't generate a response."),
            "sources": pipeline_output.get("sources", [])
        }
        
    except Exception as e:
        print(f"Error in conversational pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))