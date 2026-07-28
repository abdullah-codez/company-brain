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
        # 1. Grab the latest question from the frontend payload
        user_query = request.messages[-1].content
        
        # 2. Run the actual database retrieval pipeline
        pipeline_output = get_rag_response(user_query)
        
        # 3. Return exact schema Streamlit expects
        return {
            "response": pipeline_output.get("answer", "I couldn't generate a response."),
            "sources": pipeline_output.get("sources", [])
        }
        
    except Exception as e:
        print(f"Error in conversational pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))