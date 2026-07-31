from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import sys
import os

# Dynamically add project root to path so we can import the compiled graph
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
if project_root not in sys.path:
    sys.path.append(project_root)

from automations.recruitment.graph import app as graph_app

router = APIRouter()

class InitiateRequest(BaseModel):
    thread_id: str
    command: str

class ApproveStepRequest(BaseModel):
    thread_id: str
    state_updates: Dict[str, Any]

@router.post("/initiate")
async def initiate_recruitment(request: InitiateRequest):
    """Starts the Orchestrator to extract the procedural JSON."""
    thread = {"configurable": {"thread_id": request.thread_id}}
    initial_state = {
        "messages": [request.command],
        "procedural_json": None,
        "current_step_index": 1,
        "hr_approval_status": "Initializing"
    }
    
    # ✅ FIXED: Added try/except for external API resilience
    try:
        # Run Phase 1
        graph_app.invoke(initial_state, thread)
        state = graph_app.get_state(thread).values
        
        return {
            "status": state.get("hr_approval_status"),
            "procedural_json": state.get("procedural_json")
        }
    except Exception as e:
        print(f"❌ [FastAPI Error] /initiate failed: {e}")
        raise HTTPException(
            status_code=503, 
            detail=f"Graph orchestration failed. The LLM or Vector DB may be unavailable: {str(e)}"
        )

@router.post("/approve-step")
async def approve_step(request: ApproveStepRequest):
    """Resumes the graph execution after a UI pause."""
    thread = {"configurable": {"thread_id": request.thread_id}}
    
    # 🛡️ Capability Gatekeeper Whitelist
    ALLOWED_KEYS = {
    "hr_approval_status",
    "procedural_json",
    "custom_email_draft",
    "assessment_test_link",
    "current_step_index",
}
    
    # Filter the incoming dictionary to only include allowed keys
    safe_updates = {
        key: value 
        for key, value in request.state_updates.items() 
        if key in ALLOWED_KEYS
    }
    
    # ✅ FIXED: Added try/except for downstream node failures
    try:
        # Inject ONLY the sanitized updates
        graph_app.invoke(safe_updates, thread)
        state = graph_app.get_state(thread).values
        
        return {
            "status": state.get("hr_approval_status"),
            "current_step_index": state.get("current_step_index"),
            "custom_email_draft": state.get("custom_email_draft")
        }
    except Exception as e:
        print(f"❌ [FastAPI Error] /approve-step failed: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to process state update or execute webhooks: {str(e)}"
        )

@router.get("/status/{thread_id}")
async def get_status(thread_id: str):
    """Fetches the current state of a specific recruitment run."""
    thread = {"configurable": {"thread_id": thread_id}}
    
    # ✅ FIXED: Safety wrapper around state retrieval
    try:
        state = graph_app.get_state(thread).values
        if not state:
            raise HTTPException(status_code=404, detail="Thread ID not found or state is empty.")
        return state
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ [FastAPI Error] /status failed: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to retrieve graph state: {str(e)}"
        )