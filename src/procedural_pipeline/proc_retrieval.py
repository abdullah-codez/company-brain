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
# ==========================================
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

# ==========================================
# 2. DATA MODELS
# ==========================================
class EdgeCase(BaseModel):
    condition: str
    resolution: str

class ProcedureStep(BaseModel):
    step_number: int
    action: str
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

# 🆕 Parent Wrapper model to hold both structural JSON and simple text summary
class ProceduralResponse(BaseModel):
    selected_procedure: WorkflowSkill = Field(
        description="The full, undamaged structured workflow data matching the best candidate."
    )
    human_explanation: str = Field(
        description="A simple, clear, numbered step-by-step summary written for a layman to instantly understand the workflow."
    )

# ==========================================
# 3. RETRIEVAL LOGIC
# ==========================================
def select_and_explain_skill(query: str, candidates: List[dict]) -> ProceduralResponse:
    """Uses Gemini to pick the best workflow and generate a layperson explanation."""
    selection_prompt = PromptTemplate.from_template(
        """You are an advanced operations assistant and customer-facing support agent.
        
        TASK:
        1. Review the User Query and analyze the candidate procedural JSON objects provided.
        2. Identify the SINGLE most relevant procedure that answers the query.
        3. Fill the 'selected_procedure' field with that exact structure.
        4. In the 'human_explanation' field, write a friendly, highly clear, numbered step-by-step summary explaining the entire process so a complete layperson can understand exactly what needs to happen. Do not speak in technical schema variables; explain the real-world action.
        
        User Query: {query}
        Candidate JSON Skills: {candidates}"""
    )
    # Target our wrapper model for structured generation
    chain = selection_prompt | llm.with_structured_output(ProceduralResponse)
    return chain.invoke({"query": query, "candidates": json.dumps(candidates)})

def procedural_rag_pipeline(user_query: str, top_k: int = 3):
    # 1. Embed locally using Nemotron
    query_vector = get_query_embedding(user_query)
    
    # 2. Query Qdrant
    search_results = qdrant.query_points(
        collection_name=COLLECTION_NAME, 
        query=query_vector, 
        limit=top_k, 
        with_payload=True
    ).points

    if not search_results:
        return "⚠ No matching procedural skills found."

    # 3. Route to Gemini for routing and explanation generation
    response_block = select_and_explain_skill(user_query, [hit.payload for hit in search_results])
    
    # Format a beautiful terminal breakdown
    output_string = "✨ PRODUCURAL RETRIEVAL PIPELINE ANSWER:\n"
    output_string += "=" * 80 + "\n"
    output_string += "📝 LAYMAN'S EXPLANATION:\n"
    output_string += "-" * 80 + "\n"
    output_string += f"{response_block.human_explanation}\n\n"
    output_string += "🛠️ STRUCTURED EXECUTION DATA (JSON):\n"
    output_string += "-" * 80 + "\n"
    output_string += json.dumps(response_block.selected_procedure.model_dump(), indent=2)
    output_string += "\n" + "=" * 80
    
    return output_string

if __name__ == "__main__":
    test_query = "what is the recruitment process in IBA, for employees?"
    print(procedural_rag_pipeline(test_query))