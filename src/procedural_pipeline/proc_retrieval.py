import os
import json
import requests
from qdrant_client import QdrantClient
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from typing import List, Optional

load_dotenv()
# Note: Handled both fallbacks for variable naming seamlessly
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
GOOGLE_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

# V3 Configuration
QDRANT_URL = "http://localhost:6337"
COLLECTION_NAME = "procedural_library_v3"
EMBED_MODEL = "nvidia/llama-nemotron-embed-vl-1b-v2:free"

qdrant = QdrantClient(url=QDRANT_URL)
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=GOOGLE_API_KEY, temperature=0)

# ==========================================
# 1. LOCAL EMBEDDING LOGIC
# # ==========================================
def get_query_embedding(text: str) -> list:
    """Performs query embedding locally using the specified Nemotron model."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings", 
        headers=headers, 
        json={"model": EMBED_MODEL, "input": [text]}
    )
    if response.status_code != 200:

        raise Exception(f"Embedding API Error {response.status_code}: {response.text}")
    return response.json()["data"][0]["embedding"]
# def get_query_embedding(text: str) -> list:
#     """Performs query embedding locally using the specified Nemotron model."""
#     headers = {
#         "Authorization": f"Bearer {OPENROUTER_API_KEY}",
#         "Content-Type": "application/json"
#     }
#     response = requests.post(
#         "https://openrouter.ai/api/v1/embeddings", 
#         headers=headers, 
#         json={"model": EMBED_MODEL, "input": [text]}
#     )
    
#     if response.status_code != 200:
#         raise Exception(f"Embedding API Error {response.status_code}: {response.text}")
        
#     response_json = response.json()
    
#     # --- 🛡️ NEW SAFETY CHECK ---
#     if "data" not in response_json:
#         print(f"\n🚨 Unexpected API Response from OpenRouter:")
#         print(json.dumps(response_json, indent=2))
#         raise KeyError("The 'data' key was missing from the OpenRouter response. See the printed JSON above for the error details.")
        
#     return response_json["data"][0]["embedding"]
# ==========================================
# 2. DATA MODELS
# ==========================================
# ==========================================
# 2. DATA MODELS (Updated for V2 Schema)
# ==========================================
class EdgeCase(BaseModel):
    condition: str
    resolution: str

class ProcedureStep(BaseModel):
    step_number: int
    title: str
    desc: str
    ats_criteria: Optional[str] = None
    condition: Optional[str] = None
    actor: Optional[str] = None
    system_or_tool: Optional[str] = None

class WorkflowSkill(BaseModel):
    skill_name: str
    description: str
    trigger: Optional[str] = None
    prerequisites: List[str] = Field(default_factory=list)
    steps: List[ProcedureStep]
    edge_cases: List[EdgeCase] = Field(default_factory=list)
    source_reference: Optional[str] = None

class ProceduralResponse(BaseModel):
    selected_procedure: Optional[WorkflowSkill] = Field(
        default=None,
        description="The full structured workflow. Leave this null/empty if the candidates are irrelevant to the query."
    )
    human_explanation: str = Field(
        description="A simple summary of the workflow, or an apology stating no relevant procedure was found."
    )
# ==========================================
# 3. RETRIEVAL LOGIC
# ==========================================
def select_and_explain_skill(query: str, candidates: List[dict]) -> ProceduralResponse:
    selection_prompt = PromptTemplate.from_template(
        """You are an advanced operations assistant and customer-facing support agent.
        
        TASK:
        1. Review the User Query and analyze the candidate procedural JSON objects provided.
        2. Identify the SINGLE most relevant procedure that answers the query.
        3. If a relevant procedure exists, fill the 'selected_procedure' field with that exact structure.
        4. CRITICAL: If the query and the extracted procedures are completely irrelevant to each other, you MUST leave the 'selected_procedure' field null/empty.
        5. In the 'human_explanation' field, write a numbered summary of the process, OR state that no relevant procedure was found.
        
        User Query: {query}
        Candidate JSON Skills: {candidates}"""
    )
    chain = selection_prompt | llm.with_structured_output(ProceduralResponse)
    return chain.invoke({"query": query, "candidates": json.dumps(candidates)})

def procedural_rag_pipeline(user_query: str, top_k: int = 3) -> dict:
    query_vector = get_query_embedding(user_query)
    
    search_results = qdrant.query_points(
        collection_name=COLLECTION_NAME, 
        query=query_vector, 
        limit=top_k, 
        with_payload=True
    ).points

    if not search_results:
        return {} 

    response_block = select_and_explain_skill(user_query, [hit.payload for hit in search_results])
    
    # NEW SAFETY CHECK: If the LLM deemed it irrelevant and returned None
    if not response_block.selected_procedure:
        print("[Retrieval] ⚠️ LLM determined candidates were irrelevant to the query.")
        return {}
        
    return response_block.selected_procedure.model_dump()
if __name__ == "__main__":
    # If run standalone, it will print the raw dictionary to the terminal
    test_query = "what is the step by step Internal Job Application Process?"
    print(json.dumps(procedural_rag_pipeline(test_query), indent=2))