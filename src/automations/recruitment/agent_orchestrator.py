import os
import json
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from automations.recruitment.state import RecruitmentState
from automations.recruitment.tools import fetch_procedure_tool, KNOWN_TOOLS

# ==========================================
# 1. QUERY EXPANSION SETUP
# ==========================================
# Initialize the specific model via OpenRouter
expansion_llm = ChatOpenAI(
    model="openai/gpt-oss-20b:free",
    openai_api_key=os.getenv("OPENROUTER_API_KEY"),
    openai_api_base="https://openrouter.ai/api/v1",
    temperature=0.2  # Keep it low for consistent, deterministic keywords
)

# Instruct the LLM to map broad intents to your specific Qdrant vocabulary
expansion_prompt = PromptTemplate.from_template(
    """You are an enterprise search optimizer for a vector database. 
    Your job is to take a short user command and expand it with corporate synonyms to maximize semantic recall.

    CRITICAL INSTRUCTIONS:
    - Map general terms to specific corporate workflows. 
    - If the user mentions "recruitment", "hiring", or "employment", you MUST append synonyms like: "Job Application Process, Internal Vacancy, Candidate Screening, Interviewing".
    - Retain the user's original phrasing but enrich the vocabulary.
    
    Output ONLY the expanded search string. Do not add any conversational text, quotes, or preambles.

    User Command: {query}
    Expanded Query:"""
)

# Chain the prompt, model, and string parser together
expansion_chain = expansion_prompt | expansion_llm | StrOutputParser()

# ==========================================
# 2. ORCHESTRATOR NODE
# ==========================================
def orchestrator_node(state: RecruitmentState) -> dict:
    print("\n🤖 [Orchestrator]: Analyzing request...")
    
    # If we don't have the procedure yet, fetch it
    if not state.get("procedural_json"):
        
        # 1. Safely get the original user command from the state
        messages = state.get("messages")
        if messages:
            user_message = messages[-1]
        else:
            user_message = "initiate recruitment process"
        
        # 2. Expand the query using the LLM
        print(f"🤖 [Orchestrator]: Expanding raw command -> '{user_message}'")
        try:
            expanded_query = expansion_chain.invoke({"query": user_message}).strip()
            print(f"🔍 [Orchestrator]: Search String -> '{expanded_query}'")
        except Exception as e:
            print(f"⚠️ [Orchestrator]: Query expansion failed ({e}). Falling back to raw query.")
            expanded_query = user_message
        
        # 3. Fetch the actual procedure from the Vector DB using the EXPANDED query
        procedure = fetch_procedure_tool(expanded_query)
        
        # ---> NEW: Early exit if no procedure is found <---
        if not procedure:
            print("🛑 [Orchestrator]: No relevant procedure found in vector DB.")
            return {
                "procedural_json": {},
                "hr_approval_status": "Procedure_Not_Found"
            }
            
        # Write to a temporary file for terminal editing/debugging
        with open("temp_procedure_edit.json", "w") as f:
            json.dump(procedure, f, indent=4)
            
        print("\n🤖 [Orchestrator]: I have extracted the workflow and saved it to 'temp_procedure_edit.json'.")
        
        # ---------------------------------------------------------
        # 4. CAPABILITY GATEKEEPER LOGIC
        # ---------------------------------------------------------
        print("🤖 [Orchestrator]: Running Capability Gatekeeper scan...")
        executable_step_count = 0
        
        if procedure and "steps" in procedure:
            for step in procedure["steps"]:
                tool = step.get("system_or_tool")
                
                if tool and tool in KNOWN_TOOLS:
                    executable_step_count += 1
                elif tool:
                    print(f"⚠️ [Orchestrator Gatekeeper]: Manual step detected -> '{tool}' in '{step.get('title', 'Unknown')}'. Will require human fallback.")
                else:
                    print(f"⚠️ [Orchestrator Gatekeeper]: No tool specified for '{step.get('title', 'Unknown')}'.")
        
        # Pivot state based on Gatekeeper validation
        if executable_step_count == 0:
            print("🛑 [Orchestrator]: No automatable steps found. Halting execution pipeline.")
            return {
                "procedural_json": procedure,
                "hr_approval_status": "Unbuilt_Capability_Detected"
            }
        else:
            print(f"✅ [Orchestrator]: {executable_step_count} tool(s) verified. Proceeding to Human JSON Approval.")
            return {
                "procedural_json": procedure, 
                "hr_approval_status": "Pending_JSON_Approval"
            }
            
    # If we have the JSON and it's approved, route to the next step
    if state.get("hr_approval_status") == "Approved":
        step = state.get("current_step_index", 1)
        print(f"\n🤖 [Orchestrator]: Proceeding to Step {step}.")
        return {"hr_approval_status": "Executing"}
        
    return {}