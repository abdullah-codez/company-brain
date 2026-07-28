from fastapi import APIRouter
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
    
    # Run Phase 1
    graph_app.invoke(initial_state, thread)
    state = graph_app.get_state(thread).values
    
    return {
        "status": state.get("hr_approval_status"),
        "procedural_json": state.get("procedural_json")
    }

@router.post("/approve-step")
async def approve_step(request: ApproveStepRequest):
    """Resumes the graph execution after a UI pause."""
    thread = {"configurable": {"thread_id": request.thread_id}}
    
    # Inject UI updates (like the edited JSON, assessment link, or drafted email)
    graph_app.invoke(request.state_updates, thread)
    state = graph_app.get_state(thread).values
    
    return {
        "status": state.get("hr_approval_status"),
        "current_step_index": state.get("current_step_index"),
        "custom_email_draft": state.get("custom_email_draft")
    }

@router.get("/status/{thread_id}")
async def get_status(thread_id: str):
    """Fetches the current state of a specific recruitment run."""
    thread = {"configurable": {"thread_id": thread_id}}
    state = graph_app.get_state(thread).values
    return state