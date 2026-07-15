import os
import json
from qdrant_client import QdrantClient
from fastembed import TextEmbedding
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from typing import List, Optional

# Load environment
load_dotenv()
google_api_key = os.getenv("GOOGLE_API_KEY")

# 1. Initialize Qdrant Client, Nomic, and Gemini
qdrant = QdrantClient(url="http://localhost:6333")
COLLECTION_NAME = "procedural_skills"
embedding_model = TextEmbedding(model_name="nomic-ai/nomic-embed-text-v1.5")
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", google_api_key=google_api_key, temperature=0)

# 2. Define your existing schema (for strict output)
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

# 3. LLM Selection Chain
def select_best_skill(query: str, candidates: List[dict]) -> WorkflowSkill:
    selection_prompt = PromptTemplate.from_template(
        """You are a precise routing agent. Given a user query and a list of candidate procedural skills, 
        select the SINGLE most relevant skill that answers the query.
        
        CRITICAL RULES:
        1. If none of the skills are relevant, do not output a skill.
        2. Output the skill exactly in the requested JSON structure.
        
        User Query: {query}
        
        Candidate Skills: {candidates}
        """
    )
    chain = selection_prompt | llm.with_structured_output(WorkflowSkill)
    return chain.invoke({"query": query, "candidates": json.dumps(candidates)})

def procedural_rag_pipeline(user_query: str, top_k: int = 3):
    print(f"\n🔍 Query: '{user_query}'")
    
    # Initial Retrieval
    search_query = f"search_query: {user_query}"
    query_vector = list(embedding_model.embed([search_query]))[0].tolist()
    search_results = qdrant.query_points(
        collection_name=COLLECTION_NAME, query=query_vector, limit=top_k, with_payload=True
    ).points

    if not search_results:
        print("⚠ No matching skills found.")
        return

    # Prepare candidates for the LLM
    candidate_payloads = [hit.payload for hit in search_results]
    
    print(f"⚖️ LLM is hand-picking the best skill from {len(candidate_payloads)} candidates...")
    
    # LLM Selection
    best_skill = select_best_skill(user_query, candidate_payloads)
    
    # Output final result
    print("\n" + "="*80)
    print("⚡ FINAL SELECTED PROCEDURAL SKILL (JSON):")
    print("="*80)
    print(json.dumps(best_skill.model_dump(), indent=2))
    print("="*80)

if __name__ == "__main__":
    test_query = "If a customer sends a sensitive message on an informal channel like Slack, what steps should an employee use to log into the official system themselves?"
    procedural_rag_pipeline(test_query, top_k=3)