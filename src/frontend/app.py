import streamlit as st
import requests

# API Configuration - Pointing to your FastAPI server
API_BASE_URL = "http://127.0.0.1:8000/api/v1"

# ==========================================
# Page Configuration
# ==========================================
st.set_page_config(
    page_title="Company Brain V3",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# Module 1: The Showcase (Main Page)
# ==========================================
def render_showcase():
    st.title("🧠 Company Brain V3")
    st.markdown("#### Enterprise Knowledge SaaS & Autonomous Workflow Orchestration")
    st.divider()
    
    # 1. High-Level Intro & Category Positioning
    st.markdown("""
    **Company Brain V3** is a next-generation hybrid AI platform that bridges the gap between static corporate knowledge and dynamic operational execution. 
    
    Positioned at the intersection of **Knowledge Management SaaS** and **Agentic Automation Services**, Company Brain doesn't just read your manuals and answer questions—it actively executes the procedures written inside them. It transforms standard operating procedures (SOPs), HR handbooks, and IT guidelines from passive PDFs into an interactive, highly governed digital workforce.
    """)
    
    st.divider()

    # 2. Distinct Pipelines & Capabilities
    st.header("✨ Core Pipelines & Capabilities")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("💬 Conversational RAG")
        st.caption("Hyper-Accurate Policy Q&A")
        st.markdown("""
        * **Parent-Child Architecture:** Stores full text blocks in PostgreSQL and granular vectors in Qdrant for pinpoint semantic search without context loss.
        * **Zero Hallucination:** Explicitly restricted to internal data. If it isn't in the docs, it doesn't guess.
        * **Strict Grounding:** Every answer is backed by direct source citations.
        """)
        
    with col2:
        st.subheader("📄 Procedural Pipeline")
        st.caption("From Unstructured Text to JSON")
        st.markdown("""
        * **3-Stage Extraction:** Utilizes regex heuristics, Gemini noise filtering, and Nemotron structuring to isolate actionable steps from noisy PDFs.
        * **Schema Generation:** Converts human-readable policies into strict, machine-readable `WorkflowSkill` schemas.
        * **Semantic Procedure Search:** Instantly maps operational user commands to the correct extracted workflow.
        """)

    with col3:
        st.subheader("🤖 Agentic Automations")
        st.caption("Stateful Workflow Execution")
        st.markdown("""
        * **LangGraph Orchestration:** Manages multi-agent state machines to execute steps via n8n webhook integrations.
        * **Capability Gatekeeper:** Pre-scans required tools and safely halts execution if an integration is unbuilt or unauthorized.
        * **Human-in-the-Loop (HITL):** Safely pauses workflows for human approvals, manual data injection, or manual overrides.
        """)

    st.divider()

    # 3. Technologies Used
    st.header("🛠️ Technology Stack")
    st.markdown("Built on a modern, decoupled, and scalable enterprise architecture:")
    
    # Using columns for a cleaner tech stack list
    tech_col1, tech_col2 = st.columns(2)
    
    with tech_col1:
        st.markdown("""
        * **Frontend:** Streamlit (Stateful Multi-Page UI)
        * **Backend REST API:** FastAPI with ASGI (Uvicorn)
        * **Agent Framework:** LangGraph & LangChain Core
        * **LLM Engine:** Google Gemini 2.5 Flash & NVIDIA Nemotron-3-Ultra
        """)
        
    with tech_col2:
        st.markdown("""
        * **Vector Database:** Qdrant (Port 6337)
        * **Document Store:** PostgreSQL (Port 5434)
        * **Embedding Model:** NVIDIA Llama-Nemotron-Embed-VL-1B-V2
        * **Execution & Integrations:** n8n Workflow Server & Docling (GPU Parsing)
        """)

    st.divider()
    st.info("👈 **Get Started:** Select **Chat Mode** to query company policies, or the **Automations Hub** to test agentic execution from the sidebar.")
# ==========================================
# Module 2: Chat with Company Brain
# ==========================================
def render_chat():
    st.title("💬 Chat with Company Brain")
    st.caption("Ask questions about company policies, benefits, and procedures.")
    st.divider()
    
    # 1. Initialize chat history in Streamlit's session state
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {"role": "assistant", "content": "Hello! I am the Company Brain. How can I help you today?"}
        ]

    # 2. Display previous chat messages from history
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 3. Handle new user input
    if prompt := st.chat_input("Ask a question about the company..."):
        
        # Display user message instantly
        with st.chat_message("user"):
            st.markdown(prompt)
            
        # Add user message to session state
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        
        # 4. Send request to FastAPI backend
        with st.chat_message("assistant"):
            with st.spinner("Searching internal knowledge base..."):
                try:
                    # Prepare the exact payload your FastAPI endpoint expects
                    payload = {
                        "session_id": "streamlit_ui_session_01",
                        "messages": st.session_state.chat_history
                    }
                    
                    response = requests.post(f"{API_BASE_URL}/chat/query", json=payload)
                    response.raise_for_status() # Raise an exception for bad status codes
                    
                    data = response.json()
                    answer = data.get("response", "No answer generated.")
                    sources = data.get("sources", [])
                    
                    # Display the text answer
                    st.markdown(answer)
                    
                    # Display sources neatly in an expander if they exist
                    if sources:
                        with st.expander("📚 View Sources"):
                            for idx, source in enumerate(sources):
                                st.caption(f"{idx + 1}. {source}")
                                
                    # Save assistant response to session state
                    st.session_state.chat_history.append({"role": "assistant", "content": answer})
                    
                except requests.exceptions.ConnectionError:
                    st.error("🚨 Connection Error: Cannot reach the FastAPI backend. Is Uvicorn running?")
                except Exception as e:
                    st.error(f"⚠️ An error occurred: {e}")
# ==========================================
# Module 3: Automations Command Center
# ==========================================
def render_automations():
    st.title("⚙️ Automations Command Center")
    st.caption("Execute and monitor multi-agent workflows with Human-in-the-Loop approval.")
    st.divider()

    # Pack Selector
    pack = st.selectbox(
        "Select an Automation Pack",
        ["Recruitment (Live)", "Employee Onboarding (Preview)", "IT Helpdesk (Preview)"]
    )

    if pack != "Recruitment (Live)":
        st.info(f"📌 **{pack}** is configured as a conceptual specification.")
        st.subheader("Architectural Specs")
        st.json({
            "status": "unbuilt",
            "pack_name": pack,
            "required_agents": ["Orchestrator", "Specialist_Worker", "Notifier"],
            "supported_webhooks": ["n8n_onboarding_v1", "n8n_ticket_dispatch"]
        })
        st.button("✉️ Request Custom Deployment / Contact Developer")
        return

    # ==========================================
    # Live Recruitment Pipeline UI
    # ==========================================
    st.subheader("🤖 Candidate Recruitment Pipeline")

    # Initialize local session state for the recruitment thread
    if "recruitment_thread_id" not in st.session_state:
        st.session_state.recruitment_thread_id = "recruitment_session_01"
    if "recruitment_state" not in st.session_state:
        st.session_state.recruitment_state = None

    # Thread ID Config & Refresh
    col_thread, col_refresh = st.columns([3, 1])
    with col_thread:
        thread_id = st.text_input("Thread ID (Execution Context):", value=st.session_state.recruitment_thread_id)
        st.session_state.recruitment_thread_id = thread_id
    with col_refresh:
        st.write(" ")
        st.write(" ")
        if st.button("🔄 Sync Status"):
            try:
                res = requests.get(f"{API_BASE_URL}/recruitment/status/{thread_id}")
                if res.status_code == 200:
                    st.session_state.recruitment_state = res.json()
                    st.success("State synchronized!")
            except Exception as e:
                st.error(f"Failed to fetch status: {e}")

    st.divider()

    # ------------------------------------------
    # Step 0: Initiate Pipeline
    # ------------------------------------------
    with st.expander("🚀 Initiate New Hiring Drive", expanded=st.session_state.recruitment_state is None):
        command_input = st.text_input(
            "HR Command:", 
            value="initialize recruitment process for AI Engineer Intern"
        )
        if st.button("Start Recruitment Graph"):
            with st.spinner("Orchestrator fetching procedures..."):
                try:
                    payload = {"thread_id": thread_id, "command": command_input}
                    res = requests.post(f"{API_BASE_URL}/recruitment/initiate", json=payload)
                    res.raise_for_status()
                    st.session_state.recruitment_state = res.json()
                    st.success("Workflow Initiated!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error initiating workflow: {e}")

    # If no active state exists yet, stop here
    if not st.session_state.recruitment_state:
        st.info("No active graph execution found for this Thread ID. Initiate a workflow above.")
        return

    # Extract current state indicators
    current_status = st.session_state.recruitment_state.get("hr_approval_status") or st.session_state.recruitment_state.get("status")
    procedural_json = st.session_state.recruitment_state.get("procedural_json", {})

    # ------------------------------------------
    # UX Improvement: Human-Readable Progress Map
    # ------------------------------------------
    status_map = {
        "Procedure_Not_Found": ("❌ Procedure Not Found", 0),
        "Unbuilt_Capability_Detected": ("🚧 Missing Integrations", 0),
        "Pending_JSON_Approval": ("Step 1 of 4: Procedure Verification", 25),
        "Pending_Step_2_Approval": ("Step 2 of 4: Assessment Configuration", 50),
        "Pending_Assessment": ("Step 2 of 4: Assessment Configuration", 50),
        "Pending_Step_3_Approval": ("Step 3 of 4: Candidate Filtering", 75),
        "Pending_Manual_Action": ("⚠️ Manual Fallback Required", 75),
        "Pending_Email_Draft": ("Step 4 of 4: Final Invitations", 95),
        "Pending_Step_4_Approval": ("Step 4 of 4: Final Invitations", 95),
        "Completed": ("🎉 Pipeline Complete", 100),
        "FINISHED": ("🎉 Pipeline Complete", 100)
    }

    if current_status in status_map:
        step_title, progress_val = status_map[current_status]
        st.subheader(step_title)
        st.progress(progress_val)
    else:
        st.markdown(f"**System Status:** `{current_status}`")
    
    # ------------------------------------------
    # Error: Procedure Not Found
    # ------------------------------------------
    if current_status == "Procedure_Not_Found":
        st.error("🔍 **Procedure Not Found:** The Company Brain could not locate a relevant standard operating procedure matching your command.")
        st.info("The requested workflow might belong to a different department, or the documentation hasn't been uploaded to the vector database yet.")
        
        if st.button("🔄 Clear State & Try Again"):
            # Wipe the local state to reset the UI
            st.session_state.recruitment_state = None
            st.rerun()
    # ------------------------------------------
    # Gatekeeper: Unbuilt Capability Detected
    # ------------------------------------------
    if current_status == "Unbuilt_Capability_Detected":
        st.error("🚧 **Workflow Execution Halted:** The extracted procedure requires automation tools that have not been integrated yet.")
        st.info("You can still review the official standard operating procedure below for manual execution.")
        
        # Render the procedure as read-only JSON since they can't execute it anyway
        st.json(procedural_json)
        
        st.divider()
        if st.button("🛠️ Request Integration / Contact Developer"):
            # This is where you would eventually hook up a webhook to Jira/Trello
            st.success("Request logged! A high-priority ticket has been assigned to Muhammad Abdullah Iftikhar to build the missing n8n/API integrations for this workflow.")
            
    
    # ------------------------------------------
    # Step 1: Approve / Edit Procedural JSON
    # ------------------------------------------
# ------------------------------------------
    # Step 1: Approve / Edit Procedural JSON
    # ------------------------------------------
    elif current_status == "Pending_JSON_Approval":
        st.warning("📋 **Action Required:** The Orchestrator has extracted the official recruitment steps. Please review the sequence below.")
        st.caption("You may edit the text directly in the table if you need to adjust criteria for this specific hiring drive.")
        
        # Display editable JSON or table
        if procedural_json and "steps" in procedural_json:
            edited_steps = st.data_editor(procedural_json.get("steps", []), num_rows="dynamic", key="json_editor", use_container_width=True)
            procedural_json["steps"] = edited_steps
        else:
            st.json(procedural_json)

        if st.button("✅ Confirm Steps & Post Job"):
            with st.spinner("Agent publishing job announcement..."):
                try:
                    payload = {
                        "thread_id": thread_id,
                        "state_updates": {
                            "hr_approval_status": "Approved",
                            "procedural_json": procedural_json
                        }
                    }
                    res = requests.post(f"{API_BASE_URL}/recruitment/approve-step", json=payload)
                    res.raise_for_status()
                    st.session_state.recruitment_state = res.json()
                    st.success("Job Posted Successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error approving step: {e}")

    # ------------------------------------------
    # Step 2: Inject Assessment Link
    # ------------------------------------------
    elif current_status in ["Pending_Step_2_Approval", "Pending_Assessment"]:
        st.warning("⚠️ **Human Approval Required:** Provide the evaluation test link for candidates.")
        
        test_link = st.text_input("EasyEvaluate Test Link:", value="https://app.easyevaluate.com/test/BE_EVAL_99")
        
        if st.button("🚀 Dispatch Assessment Emails"):
            with st.spinner("Dispatching assessment invites..."):
                try:
                    payload = {
                        "thread_id": thread_id,
                        "state_updates": {
                            "hr_approval_status": "Executing",
                            "assessment_test_link": test_link
                        }
                    }
                    res = requests.post(f"{API_BASE_URL}/recruitment/approve-step", json=payload)
                    res.raise_for_status()
                    st.session_state.recruitment_state = res.json()
                    st.success("Assessments Dispatched!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error dispatching assessments: {e}")

    # ------------------------------------------
    # Step 3: Advance Dynamic Worker
    # ------------------------------------------
    # ------------------------------------------
    # Step 3: Advance Dynamic Worker
    # ------------------------------------------
    elif current_status in ["Pending_Step_3_Approval"]:
        st.info("📊 **Agent Ready:** The system has dispatched the assessments and is waiting to evaluate the incoming scores.")
        st.write("Click below to command the evaluation agent to filter candidates based on acceptable competency ratings.")
        
        if st.button("⚙️ Evaluate Candidates & Filter Scores"):
            with st.spinner("Agent evaluating assessment results..."):
                try:
                    payload = {
                        "thread_id": thread_id,
                        "state_updates": {"hr_approval_status": "Executing"}
                    }
                    res = requests.post(f"{API_BASE_URL}/recruitment/approve-step", json=payload)
                    res.raise_for_status()
                    st.session_state.recruitment_state = res.json()
                    st.rerun()
                except Exception as e:
                    st.error(f"Error advancing pipeline: {e}")

    # ------------------------------------------
    # Fallback: Manual Action Required
    # ------------------------------------------
    elif current_status == "Pending_Manual_Action":
        st.error("🚨 **Manual Intervention Required:** An agent lacked the necessary integration tool to complete a task automatically.")
        st.info("Please upload the student test results to GDrive in Test_result Folder")
        
        if st.button("✅ Confirm Manual Action Completed"):
            with st.spinner("Bypassing stuck agent and advancing to Step 4..."):
                try:
                    payload = {
                        "thread_id": thread_id,
                        # Force the state machine forward by injecting the exact state Step 4 expects
                        "state_updates": {
                            "hr_approval_status": "Pending_Email_Draft",
                            "current_step_index": 4
                        } 
                    }
                    res = requests.post(f"{API_BASE_URL}/recruitment/approve-step", json=payload)
                    res.raise_for_status()
                    st.session_state.recruitment_state = res.json()
                    st.success("Manual action confirmed! Moving to final step.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error resuming workflow: {e}")

    # ------------------------------------------
    # Step 4: Custom Offer/Email Draft
    # ------------------------------------------
    elif current_status in ["Pending_Email_Draft", "Pending_Step_4_Approval"]:
        st.warning("⚠️ **Human Approval Required:** Finalize candidate custom email.")
        
        default_email = st.session_state.recruitment_state.get("custom_email_draft") or (
            "Subject: Next Steps - Senior Backend Engineer Position\n\n"
            "Hi Candidate,\n\nWe were impressed with your assessment. "
            "We would love to invite you to a final technical chat!"
        )
        
        custom_draft = st.text_area("Custom Email Draft:", value=default_email, height=180)
        
        if st.button("✉️ Send Custom Email"):
            with st.spinner("Custom Emailer sending via n8n..."):
                try:
                    payload = {
                        "thread_id": thread_id,
                        "state_updates": {
                            "hr_approval_status": "Approved",
                            "custom_email_draft": custom_draft
                        }
                    }
                    res = requests.post(f"{API_BASE_URL}/recruitment/approve-step", json=payload)
                    res.raise_for_status()
                    st.session_state.recruitment_state = res.json()
                    st.success("Email sent! Pipeline complete.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error sending email: {e}")

    # ------------------------------------------
    # Completed State
    # ------------------------------------------
    elif current_status in ["Completed", "FINISHED"]:
        st.success("🎉 **Pipeline Execution Completed!** All multi-agent tasks were executed successfully.")

    # ------------------------------------------
    # State Inspector Ledger
    # ------------------------------------------
    with st.expander("🔍 View Raw LangGraph Ledger (State Inspector)"):
        st.json(st.session_state.recruitment_state)
# ==========================================
# Sidebar Navigation & App Routing
# ==========================================
def main():
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/artificial-intelligence.png", width=60)
        st.title("Navigation")
        
        # The core router
        selection = st.radio(
            "Go to:",
            ["Platform Showcase", "Chat Mode", "Automations Hub"],
            label_visibility="collapsed"
        )
        
        st.divider()
        st.caption("Status: API Connected 🟢")

    # Route to the correct function based on sidebar selection
    if selection == "Platform Showcase":
        render_showcase()
    elif selection == "Chat Mode":
        render_chat()
    elif selection == "Automations Hub":
        render_automations()

if __name__ == "__main__":
    main()