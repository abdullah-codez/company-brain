from automations.recruitment.state import RecruitmentState
#its purpose it to take result from assesment site, and store it in Gdrive, if tool not found, it will notify.

# NOTE: While the architecture documents describe this node as the primary tool executor, 
# in the current implementation, it is specifically scoped to handle the "tool missing" 
# fallback case and gracefully halt execution.


def dynamic_worker_node(state: RecruitmentState) -> dict:
    step_idx = state.get("current_step_index", 1)
    procedure = state.get("procedural_json", {})
    steps = procedure.get("steps", [])
    
    # Extract the exact instructions for the current step
    step_info = next((s for s in steps if s["step_number"] == step_idx), {})
    required_tool = step_info.get("system_or_tool")
    
    print(f"\n⚙️ [Worker Agent]: Analyzing Step {step_idx}...")
    print(f"⚙️ [Worker Agent]: Searching capability registry for tool: '{required_tool}'...")
    from automations.recruitment.tools import KNOWN_TOOLS

    # The Deterministic Tool Search
    if required_tool not in KNOWN_TOOLS:
        print(f"⚠️ [Worker Agent]: Capability missing! I do not have a tool named '{required_tool}'.")
        print("⚠️ [Worker Agent]: Escalating to Human-in-the-Loop fallback...")
        
        return {
            "tool_status": f"Missing Tool: {required_tool}",
            "hr_approval_status": "Pending_Manual_Action"
        }
    
    # (If the tool WAS found, it would execute it here. For Step 3, it will trigger the fallback above.)
    return {}