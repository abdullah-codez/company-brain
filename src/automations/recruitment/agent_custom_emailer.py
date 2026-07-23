from automations.recruitment.state import RecruitmentState
from automations.recruitment.tools import trigger_n8n_custom_email

def custom_emailer_node(state: RecruitmentState) -> dict:
    print("\n✉️ [Custom Email Agent]: Preparing to send final invitations...")
    
    # Grab the drafted email from the state
    email_body = state.get("custom_email_draft", "Default congratulatory message.")
    
    # Create payload exactly matching the n8n webhook schema
    payload = {
        "email_body": email_body
    }
    
    # Execute the tool
    status = trigger_n8n_custom_email(payload)
    
    if status == "Success":
        print("✉️ [Custom Email Agent]: Final invitations successfully sent!")
        return {
            "tool_status": status,
            "hr_approval_status": "Completed",
            "current_step_index": 5 # Moves past the final step
        }
    else:
        print(f"✉️ [Custom Email Agent]: Error - {status}")
        return {"tool_status": status, "hr_approval_status": "Error"}