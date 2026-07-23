from automations.recruitment.state import RecruitmentState
from automations.recruitment.tools import trigger_n8n_job_post

def job_poster_node(state: RecruitmentState) -> dict:
    print("\n👷 [Job Poster Agent]: Initiating Job Posting sequence...")
    
    # Get the specific step instructions from the state
    procedure = state.get("procedural_json", {})
    steps = procedure.get("steps", [])
    step_info = steps[0] if steps else {} # Grab Step 1
    
    # Create payload for n8n
    payload = {
        "title": step_info.get("title", "AI Engineer"),
        "description": step_info.get("desc", "We are looking for a LangGraph expert to build advanced multi-agent workflows."),
        "ats_criteria": step_info.get("ats_criteria", "Standard technical evaluation.")
    }
    
    # Execute the tool
    status = trigger_n8n_job_post(payload)
    
    if status == "Success":
        print("👷 [Job Poster Agent]: Task complete.")
        return {
            "tool_status": status,
            "hr_approval_status": "Pending_Step_2_Approval",
            "current_step_index": 2
        }
    else:
        print(f"👷 [Job Poster Agent]: Error - {status}")
        return {"tool_status": status, "hr_approval_status": "Error"}