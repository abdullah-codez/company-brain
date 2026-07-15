import os
import time
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

# Import the central orchestration engine
from orchestrator import main_orchestrator

# 1. Initialize FastAPI Application
app = FastAPI(
    title="Company Brain Core API",
    description="Central routing backend for handling Conversational and Procedural enterprise workflows.",
    version="1.0.0"
)

# 2. Configure CORS Middleware
# Allows your Streamlit frontend (typically running on localhost:8501) to communicate safely with the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Modify this in production to restrict access
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Define Structured Request and Response Schemas
class ChatMessage(BaseModel):
    role: str
    content: str
    is_procedural: Optional[bool] = False

class QueryRequest(BaseModel):
    query: str = Field(
        ..., 
        description="The natural language query or task sequence requested by the user.",
        json_schema_extra={"example": "If a customer sends a sensitive message on Slack, what are the steps to log into the system?"}
    )
    history: List[ChatMessage] = Field(
        default_factory=list,
        description="The ongoing conversation history to maintain context."
    )

class QueryResponse(BaseModel):
    query: str
    intent: str
    execution_time_seconds: float
    payload: Any  # Can contain a standard text answer or a raw structured JSON skill block

# 4. Core Endpoint Route
@app.post(
    "/api/v1/query", 
    response_model=QueryResponse, 
    status_code=status.HTTP_200_OK,
    summary="Process incoming natural language commands"
)
async def process_user_query(request: QueryRequest):
    """
    Accepts a user query, invokes the orchestrator to detect intent 
    (Conversational vs. Procedural), executes the corresponding pipeline, 
    and returns the processed results.
    """
    if not request.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The provided query string cannot be empty or whitespace."
        )
        
    start_time = time.perf_counter()
    
    try:
        # Pass the query AND the conversation history directly to your central routing pipeline
        result = main_orchestrator(request.query, request.history)
        
        # Calculate precise processing latency
        elapsed_time = time.perf_counter() - start_time
        
        # Build the structured API response wrapper
        return QueryResponse(
            query=request.query,
            intent="detected_by_orchestrator",  # Handled inside your orchestrator trace
            execution_time_seconds=round(elapsed_time, 3),
            payload=result
        )
        
    except Exception as e:
        # Fail-safe catching to prevent unhandled process crashes
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred within the orchestration pipeline: {str(e)}"
        )

# 5. Production Liveness / Health Check Endpoint
@app.get("/health", status_code=status.HTTP_200_OK, summary="API Health Assessment")
def health_check() -> Dict[str, str]:
    """ Verifies that the server is up and environment keys are loaded. """
    return {
        "status": "healthy",
        "timestamp": str(time.time()),
        "environment_configured": str(bool(os.getenv("GOOGLE_API_KEY")))
    }