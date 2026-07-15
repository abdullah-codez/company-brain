import os
import json
import glob
from pathlib import Path

# Automatically ensure dependencies are present
try:
    from dotenv import load_dotenv
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import PromptTemplate
    from pydantic import BaseModel, Field
    from typing import List, Optional
except ImportError:
    import sys
    import subprocess
    print("Installing missing dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-qU", "python-dotenv", "langchain-google-genai", "langchain-openai", "pydantic"])
    from dotenv import load_dotenv
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import PromptTemplate
    from pydantic import BaseModel, Field
    from typing import List, Optional

# Load environment variables
load_dotenv()
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
google_api_key = os.getenv("GOOGLE_API_KEY")

if not openrouter_api_key or not google_api_key:
    raise ValueError("❌ Error: Both OPENROUTER_API_KEY and GOOGLE_API_KEY must be in the .env file.")

# Define the structured data schema
class EdgeCase(BaseModel):
    condition: str = Field(description="The unexpected situation or exception")
    resolution: str = Field(description="The specific action to handle this edge case")

class ProcedureStep(BaseModel):
    step_number: int = Field(description="The chronological order of the step")
    action: str = Field(description="The specific, executable instruction for this step")
    condition: Optional[str] = Field(default=None, description="Only perform this step IF this condition is met")
    actor: Optional[str] = Field(default=None, description="The specific role, team, or user responsible")
    system_or_tool: Optional[str] = Field(default=None, description="The software, platform, or portal required")

class WorkflowSkill(BaseModel):
    skill_name: str = Field(description="A clear, verb-driven name for the procedure")
    description: str = Field(description="A 1-2 sentence summary of what completing this workflow achieves")
    trigger: Optional[str] = Field(default=None, description="The precise event or request that initiates this procedure")
    prerequisites: List[str] = Field(default_factory=list, description="Any accounts, access levels, or data required BEFORE starting")
    steps: List[ProcedureStep] = Field(description="The sequential list of actions required to complete the procedure")
    edge_cases: List[EdgeCase] = Field(default_factory=list, description="Known exceptions and their resolutions")
    source_reference: Optional[str] = Field(default=None, description="The document title or file path")

class MultipleWorkflowSkills(BaseModel):
    skills: List[WorkflowSkill] = Field(
        default_factory=list, 
        description="List of all separate, distinct procedures"
    )

# ==========================================
# STAGE 1: THE GEMINI FILTER
# ==========================================
gemini_llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=google_api_key,
    temperature=0
)

gemini_prompt = PromptTemplate.from_template(
    """You are a strict technical editor preparing data for an AI agent.
    Read the following corporate document and extract ONLY the text that contains complex, multi-step procedures or workflows.
    
    RULES:
    1. DELETE all general policies, introductions, abstract concepts, and background lore.
    2. DELETE simple 1-to-3 step FAQ answers (e.g., "To do X, message Y in Slack").
    3. KEEP only concrete, step-by-step instructions (e.g., software deployments, complex portal workflows).
    4. Do not reformat the text, just extract the relevant raw paragraphs/lists.
    5. If the document contains NO complex, multi-step procedures, return the exact word: NONE.
    
    Document Text:
    {document}"""
)

gemini_chain = gemini_prompt | gemini_llm

# ==========================================
# STAGE 2: THE NEMOTRON EXTRACTOR
# ==========================================
nemotron_llm = ChatOpenAI(
    model="nvidia/nemotron-3-ultra-550b-a55b:free",
    openai_api_key=openrouter_api_key,
    openai_api_base="https://openrouter.ai/api/v1",
    temperature=0
)

nemotron_structured = nemotron_llm.with_structured_output(MultipleWorkflowSkills)

nemotron_prompt = PromptTemplate.from_template(
    """You are an operations analyst building an execution library for an AI Agent.
    Read the following pre-filtered procedural text and extract EVERY distinct procedure into the requested JSON format.
    
    CRITICAL RULES:
    1. Do NOT bundle different business goals into a single procedure. Extract them separately.
    2. Ensure the steps are chronological and actionable.
    3. If information for a field is not present, leave it null or empty.
    
    Filtered Procedural Text:
    {filtered_text}"""
)

nemotron_chain = nemotron_prompt | nemotron_structured

# ==========================================
# EXECUTION PIPELINE
# ==========================================
def run_two_stage_pipeline():
    doc_dir = Path(__file__).parent / "documents"
    output_dir = Path(__file__).parent / "data"
    output_dir.mkdir(exist_ok=True)  # Create the data folder if it doesn't exist
    
    file_pattern = os.path.join(doc_dir, "*.txt")
    files = glob.glob(file_pattern)
    
    # Master list to hold all extracted JSON objects across all files
    all_extracted_skills = []

    if not files:
        print(f"⚠ No .txt documents found in: {doc_dir}")
        return

    print(f"🚀 Found {len(files)} files. Starting Two-Stage Pipeline (Gemini -> Nemotron)...")
    
    for i, file_path in enumerate(sorted(files), 1):
        file_name = os.path.basename(file_path)
        print(f"\n=======================================================")
        print(f"[Processing file {i}/{len(files)}]: {file_name}")
        print(f"=======================================================")
        
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                document_text = file.read()
                
            # --- STAGE 1: Filter with Gemini ---
            print("⏳ STAGE 1: Gemini 2.5 Flash filtering irrelevant text...")
            filtered_response = gemini_chain.invoke({"document": document_text})
            filtered_text = filtered_response.content.strip()
            
            if filtered_text == "NONE" or not filtered_text:
                print(f"  ⚠ Gemini found no complex procedures in {file_name}. Skipping to next file.")
                continue
            
            # --- STAGE 2: Extract with Nemotron ---
            print("⏳ STAGE 2: Nemotron-3-Ultra structuring data to JSON...")
            result = nemotron_chain.invoke({"filtered_text": filtered_text})
            
            # --- UPDATED SAFETY CHECK ---
            if not result or getattr(result, 'skills', None) is None or len(result.skills) == 0:
                print(f"  ⚠ Nemotron found no valid procedures in {file_name}. Skipping.")
                continue
            # ----------------------------
            
            print(f"✅ STAGE 2 COMPLETE! Extracted {len(result.skills)} skills.")
            
            # Aggregate the skills into the master list
            for skill in result.skills:
                if not skill.source_reference:
                    skill.source_reference = file_name
                all_extracted_skills.append(skill.model_dump())
                
        except Exception as e:
            print(f"❌ Error on {file_name}: {e}")

    # ==========================================
    # SAVE AGGREGATED JSON TO FILE
    # ==========================================
    if all_extracted_skills:
        output_file = output_dir / "extracted_skills_raw.json"
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(all_extracted_skills, f, indent=2)
            print(f"\n💾 Extraction Complete! Saved {len(all_extracted_skills)} total skills to {output_file}")
        except Exception as e:
            print(f"\n❌ Error saving JSON file: {e}")
    else:
        print("\n⚠ Pipeline finished, but no skills were extracted to save.")

if __name__ == "__main__":
    run_two_stage_pipeline()