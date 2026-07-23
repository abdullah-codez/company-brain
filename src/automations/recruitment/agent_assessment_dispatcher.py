import json
from automations.recruitment.state import RecruitmentState
from automations.recruitment.tools import trigger_n8n_assessment_email

def assessment_dispatcher_node(state: RecruitmentState) -> dict:
    print("\n📧 [Assessment Dispatcher]: Initiating email sequence...")
    
    # 1. Fetch test link dynamically from state
    test_link = state.get("assessment_test_link", "https://default-test-link.com")
    
    # 2. Build payload for n8n
    payload = {
        "test_link": test_link
    }
    
    # 3. Execute tool
    status = trigger_n8n_assessment_email(payload)
    
    if status == "Success":
        print("📧 [Assessment Dispatcher]: Assessment emails dispatched.")
        return {
            "tool_status": status,
            "hr_approval_status": "Pending_Step_3_Approval",
            "current_step_index": 3
        }
    else:
        print(f"📧 [Assessment Dispatcher]: Error - {status}")
        return {"tool_status": status, "hr_approval_status": "Error"}