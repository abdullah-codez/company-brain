import json
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# Update these imports to full package paths:
from automations.recruitment.state import RecruitmentState
from automations.recruitment.agent_orchestrator import orchestrator_node
from automations.recruitment.agent_job_poster import job_poster_node
from automations.recruitment.agent_assessment_dispatcher import assessment_dispatcher_node
from automations.recruitment.agent_dynamic_worker import dynamic_worker_node
from automations.recruitment.agent_custom_emailer import custom_emailer_node

# 1. Define the routing logic
def route_workflow(state: RecruitmentState) -> str:
    status = state.get("hr_approval_status")
    step = state.get("current_step_index", 1)
    
    if status.startswith("Pending"):
        return END 
        
    if status == "Executing":
        if step == 1:
            return "job_poster"
        elif step == 2:
            return "assessment_dispatcher"
        elif step == 3:
            return "dynamic_worker"
        elif step == 4:
            return "custom_emailer" # Route to the new agent
            
    return END
# 2. Build the Graph
workflow = StateGraph(RecruitmentState)

workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("job_poster", job_poster_node)
workflow.add_node("assessment_dispatcher", assessment_dispatcher_node)
workflow.add_node("dynamic_worker", dynamic_worker_node)
workflow.add_node("custom_emailer", custom_emailer_node)

workflow.set_entry_point("orchestrator")
workflow.add_conditional_edges("orchestrator", route_workflow)
workflow.add_edge("job_poster", END) # End of this slice
workflow.add_edge("assessment_dispatcher", END)
workflow.add_edge("dynamic_worker", END)
workflow.add_edge("custom_emailer", END)

# 3. Compile with Memory Checkpointer
memory = MemorySaver()
app = workflow.compile(checkpointer=memory)

# 4. Terminal UI Loop
# 4. Terminal UI Loop
def run_terminal():
    print("="*60)
    print("🏢 COMPANY BRAIN - RECRUITMENT AUTOMATION PACK")
    print("="*60)
    
    thread = {"configurable": {"thread_id": "recruitment_run_01"}}
    
    # Initialize the graph
    initial_state = {
        "messages": ["initiate recruitment process"],
        "procedural_json": None,
        "current_step_index": 1,
        "hr_approval_status": "Initializing"
    }
    
    # Run Phase 1
    app.invoke(initial_state, thread)
    
    # HITL Pause 1
    print("\n⏳ [SYSTEM PAUSED]")
    print("Please open 'temp_procedure_edit.json' in your IDE, edit the steps if necessary, and save the file.")
    input("Press [ENTER] when you are ready to approve and execute Step 1...")
    
    # Read the potentially edited JSON back into the state
    with open("temp_procedure_edit.json", "r") as f:
        edited_json = json.load(f)
        
    print("\n🚀 [Resuming Graph Execution...]")
    
    # Run Phase 2 (Job Posting) - ONLY ONE INVOKE HERE!
    app.invoke({
        "procedural_json": edited_json, 
        "hr_approval_status": "Executing" 
    }, thread)
    
    # ---------------------------------------------------------
    # PHASE 3: Assessment Dispatch (Wait for ATS)
    # ---------------------------------------------------------
    state = app.get_state(thread).values
    if state.get("hr_approval_status") == "Pending_Step_2_Approval":
        print("\n⏳ [SYSTEM PAUSED]")
        print("Job posted successfully.")
        print("The ATS is now running autonomously in the background to score incoming applications.")
        input("Press [ENTER] when the application deadline has passed to dispatch Online Assessments...")
        
        print("\n🚀 [Resuming Graph Execution...]")
        app.invoke({"hr_approval_status": "Executing"}, thread)

    # ---------------------------------------------------------
    # PHASE 4: Pushing to the Dynamic Worker (Tool Check)
    # ---------------------------------------------------------
    state = app.get_state(thread).values
    if state.get("hr_approval_status") == "Pending_Step_3_Approval":
        # The emails are sent. We immediately wake the graph back up 
        # so the Orchestrator routes it to Step 3 (The Dynamic Worker)
        app.invoke({"hr_approval_status": "Executing"}, thread)

    # ---------------------------------------------------------
    # PHASE 5: The Manual Fallback Catch
    # ---------------------------------------------------------
    # ---------------------------------------------------------
    # PHASE 5: The Manual Fallback Catch (Step 3)
    # ---------------------------------------------------------
    state = app.get_state(thread).values
    if state.get("hr_approval_status") == "Pending_Manual_Action":
        
        current_step = state.get("current_step_index")
        procedure = state.get("procedural_json", {}).get("steps", [])
        step_info = next((s for s in procedure if s["step_number"] == current_step), {})
        
        print("\n" + "="*60)
        print("🛑 SYSTEM PAUSED - MANUAL HR ACTION REQUIRED")
        print("="*60)
        print(f"I currently lack the capability to execute: {step_info.get('title')}")
        print(f"Instructions for HR: {step_info.get('desc')}")
        print("="*60)
        
        input("\nPress [ENTER] ONLY AFTER you have manually completed this task...")
        
        print("\n✅ Manual override confirmed.")
        
        # Wake the graph up and push it to Phase 6 (Drafting)
        app.invoke({
            "hr_approval_status": "Pending_Email_Draft",
            "current_step_index": 4 
        }, thread)

    # ---------------------------------------------------------
    # PHASE 6: Custom Email Drafting & Dispatch (Step 4)
    # ---------------------------------------------------------
    state = app.get_state(thread).values
    if state.get("hr_approval_status") == "Pending_Email_Draft":
        
        # Write a default template to a text file for HR to edit
        template = "Dear Applicant Name,\n\nCongratulations! We are pleased to inform you that you have successfully passed our initial assessment test.\n\nWe would like to invite you for the next stage of our hiring process, which is an on-site technical interview for the internship position.\n\nHere are the details for your interview:\nDate: 17th July, Tuesday, Time: 9:00 AM onwards\nLocation: CogniMind AI, National Science & Technology Park (NSTP), NUST, H-12, Islamabad"
        
        with open("temp_email_draft.txt", "w", encoding="utf-8") as f:
            f.write(template)
            
        print("\n" + "="*60)
        print("📝 SYSTEM PAUSED - EMAIL DRAFTING REQUIRED")
        print("="*60)
        print("I have created a template file named 'temp_email_draft.txt'.")
        print("Please open it in your IDE, customize the interview date/time, and save the file.")
        input("\nPress [ENTER] when you are ready to dispatch the final emails...")
        
        # Read the edited email back from the file
        with open("temp_email_draft.txt", "r", encoding="utf-8") as f:
            final_email = f.read()
            
        print("\n🚀 [Resuming Graph Execution...]")
        app.invoke({
            "custom_email_draft": final_email,
            "hr_approval_status": "Executing"
        }, thread)
        
        print("\n🎉 RECRUITMENT PIPELINE FULLY COMPLETE!")
        
if __name__ == "__main__":
    run_terminal()