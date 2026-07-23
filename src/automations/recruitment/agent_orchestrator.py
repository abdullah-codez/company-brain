import json
import os

from automations.recruitment.state import RecruitmentState
from automations.recruitment.tools import fetch_procedure_tool

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

def orchestrator_node(state: RecruitmentState) -> dict:
    print("\n🤖 [Orchestrator]: Analyzing request...")
    
    # If we don't have the procedure yet, fetch it
    if not state.get("procedural_json"):
        
        # 1. Get the original user command from the state
        user_message = state.get("messages", ["initiate recruitment process"])[-1]
        
        # 2. Query Rewriting (Light LLM)
        print("🤖 [Orchestrator]: Expanding user command into a searchable query...")
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash", 
            google_api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
            temperature=0
        )
        
        rewrite_prompt = PromptTemplate.from_template(
            """You are a query expansion assistant. 
            Convert the following operational command into a descriptive search question to find the step-by-step procedure in a vector database.
            
            Example 1: "Initialize employee recruitment process" -> "What is the step-by-step procedure for the employee recruitment and selection process?"
            Example 2: "Onboard new hire" -> "What are the sequential steps for onboarding a new employee?"
            
            Command: {command}
            Expanded Query:"""
        )
        
        rewrite_chain = rewrite_prompt | llm
        expanded_query = rewrite_chain.invoke({"command": user_message}).content.strip()
        
        print(f"🤖 [Orchestrator]: Expanded Query -> '{expanded_query}'")
        
        # 3. Fetch the actual procedure from the Vector DB
        procedure = fetch_procedure_tool(expanded_query)
        
        # Write to a temporary file for terminal editing
        with open("temp_procedure_edit.json", "w") as f:
            json.dump(procedure, f, indent=4)
            
        print("\n🤖 [Orchestrator]: I have extracted the workflow and saved it to 'temp_procedure_edit.json'.")
        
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