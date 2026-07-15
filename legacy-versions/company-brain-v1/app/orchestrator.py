import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from typing import Literal, List, Dict, Any

# Import your existing pipeline functions
# Ensure these files are in your python path (e.g., in the same directory)
from retrieval.conversational_rag import conversational_rag_pipeline
from extraction.procedural_rag import procedural_rag_pipeline

# 1. Load Environment
load_dotenv()
google_api_key = os.getenv("GOOGLE_API_KEY")

# 2. Setup Router LLM (Gemini Flash is ideal here for speed)
router_llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    google_api_key=google_api_key,
    temperature=0
)

class QueryIntent(BaseModel):
    intent: Literal["conversational", "procedural"] = Field(
        description="Classify query as 'conversational' (info/policy) or 'procedural' (step-by-step tasks)."
    )

def get_intent(query: str) -> str:
    """Classifies the intent using Gemini."""
    router_prompt = PromptTemplate.from_template(
        """You are a strict enterprise routing agent. Analyze the user query and choose the correct pipeline.
        
        CRITICAL DISTINCTIONS:
        - 'procedural': ONLY use this if the user wants to EXECUTE a specific, structured task in a software system or tool (e.g., "How do I submit an IT ticket?", "Process a referral in Greenhouse", "Reset my password", "Configure the database").
        - 'conversational': Use this for EVERYTHING ELSE. This includes asking about company culture, handbook policies, points of contact ("who do I talk to?", "how do I reach out?"), onboarding advice, or general factual knowledge.
        
        User Query: {query}
        """
    )
    router_chain = router_prompt | router_llm.with_structured_output(QueryIntent)
    result = router_chain.invoke({"query": query})
    return result.intent

def main_orchestrator(query: str, history: list = None):
    """The central gatekeeper."""
    if history is None:
        history = []
        
    print(f"\n🚀 [Orchestrator] Analyzing query: '{query}'")
    
    intent = get_intent(query)
    print(f"🎯 [Orchestrator] Intent detected: {intent.upper()}")
    
    if intent == "procedural":
        # Capture the result from the pipeline (Procedural does not need history)
        result = procedural_rag_pipeline(query)
        # Print it so you can see it in the terminal
        print(result) 
        return result
    else:
        # Capture the result from the pipeline AND pass the history
        result = conversational_rag_pipeline(query, history)
        # Print it
        print(result)
        return result

if __name__ == "__main__":
    # Test Procedural
    #main_orchestrator("If a customer sends a sensitive message on an informal channel like Slack, what steps should an employee use to log into the official system themselves?")
    
    # Test Conversational
    main_orchestrator("I've reached the reference stage of the interview process. The recruiter asked for a past manager as a reference, but this is my first job out of college and I have only ever had one manager, who currently works at my present company. Will this disqualify me?")