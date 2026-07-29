import os
import re
import json
import glob
from pathlib import Path

# Ensure dependencies are present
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

# ==========================================
# 1. CONFIGURATION & PATHS
# ==========================================
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
GOOGLE_API_KEY = os.getenv("GEMINI_API_KEY")
GDRIVE_PROJECT_PATH = os.getenv("GDRIVE_PROJECT_PATH")

if not OPENROUTER_API_KEY or not GOOGLE_API_KEY:
    raise ValueError("❌ Error: Both OPENROUTER_API_KEY and GOOGLE_API_KEY must be in the .env file.")
if not GDRIVE_PROJECT_PATH:
    raise ValueError("❌ Error: GDRIVE_PROJECT_PATH must be in the .env file.")

# INPUT: Dynamically built from the .env variable
INPUT_DIR = Path(GDRIVE_PROJECT_PATH) / "extracted_data"

# OUTPUT: Dynamically built relative to this script's location
current_dir = Path(__file__).parent
OUTPUT_DIR = current_dir / "extracted_procedures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
# ==========================================
# 2. DATA SCHEMAS
# ==========================================
class EdgeCase(BaseModel):
    condition: str = Field(description="The unexpected situation or exception")
    resolution: str = Field(description="The specific action to handle this edge case")

class ProcedureStep(BaseModel):
    step_number: int = Field(description="The chronological order of the step")
    title: str = Field(description="A short, 2-to-4 word summary of the step (e.g., 'Post Job', 'Dispatch Assessments')")
    desc: str = Field(description="The specific, executable instruction or action for this step")
    evaluation_criteria: Optional[str] = Field(
        default=None, 
        description="Strict, binary validation rules, grading thresholds, or eligibility criteria for passing this step (e.g., ATS pass rules, expense limits, SLA metrics). Otherwise null."
    )
    condition: Optional[str] = Field(default=None, description="Only perform this step IF this condition is met")
    actor: Optional[str] = Field(default=None, description="The specific role, team, or user responsible")
    system_or_tool: Optional[str] = Field(default=None, description="The software, platform, or portal required (e.g., 'n8n_discord', 'n8n_email')")

class WorkflowSkill(BaseModel):
    skill_name: str = Field(description="A clear, verb-driven name for the procedure")
    description: str = Field(description="A 1-2 sentence summary of what completing this workflow achieves")
    trigger: Optional[str] = Field(default=None, description="The precise event or request that initiates this procedure")
    prerequisites: List[str] = Field(default_factory=list, description="Any accounts, access levels, or data required BEFORE starting")
    steps: List[ProcedureStep] = Field(description="The sequential list of actions required to complete the procedure")
    edge_cases: List[EdgeCase] = Field(default_factory=list, description="Known exceptions and their resolutions")
    source_reference: Optional[str] = Field(description="The document title or file path")

class MultipleWorkflowSkills(BaseModel):
    skills: List[WorkflowSkill] = Field(default_factory=list, description="List of all separate, distinct procedures")

# ==========================================
# 3. LLM CHAINS
# ==========================================
# Stage 2 LLM: Gemini Noise Filter
gemini_llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", google_api_key=GOOGLE_API_KEY, temperature=0)

gemini_prompt = PromptTemplate.from_template(
    """You are a strict technical editor preparing data for an AI agent.
    Read the following pre-filtered corporate document and extract ONLY the text that contains complex, multi-step procedures or workflows.
    
    CRITICAL RULES:
    1. If the document contains NO concrete, multi-step instructions, you MUST return the exact word: NONE.
    2. Do NOT invent procedures. Do NOT summarize general policies as procedures.
    3. DELETE simple 1-to-3 step FAQ answers.
    4. KEEP only concrete, step-by-step instructions.
    5. Do not reformat the text, just extract the relevant raw paragraphs/lists exactly as they appear.
    
    Document Text:
    {document}"""
)
gemini_chain = gemini_prompt | gemini_llm

# Stage 3 LLM: Nemotron Structured Extractor
nemotron_llm = ChatOpenAI(
    model="nvidia/nemotron-3-ultra-550b-a55b:free",
    openai_api_key=OPENROUTER_API_KEY,
    openai_api_base="https://openrouter.ai/api/v1",
    temperature=0
)
nemotron_structured = nemotron_llm.with_structured_output(MultipleWorkflowSkills)

nemotron_prompt = PromptTemplate.from_template(
    """You are an operations analyst building an enterprise execution library for an AI Agent.
    Read the following pre-filtered procedural text and extract high-value operational procedures into the requested JSON format.
    
    CRITICAL SCOPE & GRANULARITY RULES (THE GOLDEN MEAN):
    
    1. END-TO-END LIFECYCLES (DO NOT OVER-FRAGMENT):
       Group sequential phases that belong to the same overarching operational lifecycle into ONE unified procedure.
       - GOOD EXAMPLE: A full hiring drive consisting of (1) Post Vacancy -> (2) Screen Candidates -> (3) Conduct Assessments -> (4) Final Interviews -> (5) Issue Offer Letter should be extracted as ONE single "End-to-End Recruitment Process" procedure with sequential steps.
       - BAD EXAMPLE: Splitting the above into 5 separate mini-procedures ("Post Job", "Screen Job", "Interview Job", etc.).
    
    2. DISTINCT BUSINESS GOALS (DO NOT OVER-CONSOLIDATE):
       Extract a separate procedure ONLY when the text describes an entirely different operational objective, a distinct employee cadre/type, or an independent initiation trigger.
       - DISTINCT EXAMPLES THAT MUST BE SEPARATE PROCEDURES:
         * "Regular Faculty Appointment" vs. "Visiting Faculty Engagement" (Different tracks)
         * "Recruitment Process" vs. "Hostel Allotment" vs. "Faculty Laptop Loan" vs. "Resignation Processing" (Completely different goals)
    
    3. STEP DETAIL & SCHEMA MAPPING:
       - Ensure each step's 'desc' contains explicit, actionable instructions.
       - Generate a concise 2-to-4 word 'title' for each step (e.g., 'Post Vacancy', 'Filter Scores').
       - Extract strict validation rules, grading thresholds, or passing criteria into 'evaluation_criteria'.
       - Identify the responsible 'actor' (e.g., 'HRU', 'Selection Board', 'Hiring Manager') and 'system_or_tool' if mentioned.
    
    4. NULL HANDLING:
       - If information for a field (like condition, system_or_tool, prerequisites) is not mentioned in the text, leave it null or empty. Do NOT invent tools.
    
    Filtered Procedural Text:
    {filtered_text}"""
)
nemotron_chain = nemotron_prompt | nemotron_structured

# ==========================================
# 4. CUSTOM PRE-PROCESSING LOGIC
# ==========================================
def heuristic_pre_filter(md_text: str) -> str:
    """Splits by ##, drops sections lacking list markers, and rejoins the survivors."""
    sections = re.split(r'\n(?=## )', md_text)
    
    # Regex to catch: 1. | a. | A. | (1) | (a) | (A) | - | * | + 
    list_pattern = re.compile(r'^[ \t]*(\d+\. |[a-zA-Z]\. |\(\d+\) |\([a-zA-Z]\) |[-*+] )', re.MULTILINE)
    
    valid_sections = []
    for section in sections:
        if list_pattern.search(section):
            valid_sections.append(section.strip())
            
    # Rejoin all valid sections into a single massive string
    return "\n\n".join(valid_sections)

# ==========================================
# 5. EXECUTION PIPELINE
# ==========================================
def run_full_context_pipeline():
    file_pattern = os.path.join(INPUT_DIR, "*.md")
    files = glob.glob(file_pattern)
    all_extracted_skills = []

    if not files:
        print(f"⚠ No .md documents found in: {INPUT_DIR}")
        return

    print(f"🚀 Found {len(files)} files. Starting Full-Context Procedural Pipeline...")
    
    for i, file_path in enumerate(sorted(files), 1):
        file_name = os.path.basename(file_path)
        print(f"\n{'='*60}")
        print(f"📄 [Processing file {i}/{len(files)}]: {file_name}")
        print(f"{'='*60}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                md_text = file.read()
                
            # Stage 1: Heuristic Pre-Filter
            filtered_raw_text = heuristic_pre_filter(md_text)
            print(f"🔍 STAGE 1: Heuristic Filter -> Condensed document to {len(filtered_raw_text)} characters.")
            
            if not filtered_raw_text:
                print("   ⚠ No lists found in document. Skipping.")
                continue

            # Stage 2: LLM Filter (Gemini)
            print("⏳ STAGE 2: Gemini 2.5 Flash analyzing full context for procedural noise...")
            filtered_response = gemini_chain.invoke({"document": filtered_raw_text})
            llm_filtered_text = filtered_response.content.strip()
            
            if llm_filtered_text == "NONE" or not llm_filtered_text:
                print("   ⚠ Gemini found no procedural content. Moving to next file.")
                continue
                
            print("   ✅ Gemini successfully isolated procedural instructions.")
            
            # Stage 3: JSON Extraction (Nemotron)
            print("⏳ STAGE 3: Nemotron-3-Ultra structuring data to JSON...")
            result = nemotron_chain.invoke({"filtered_text": llm_filtered_text})
            
            if not result or getattr(result, 'skills', None) is None or len(result.skills) == 0:
                print("   ⚠ Nemotron extracted no valid procedures.")
                continue
            
            print(f"   ✅ Nemotron generated {len(result.skills)} structured JSON procedure(s).")
            
            # Aggregate results
            for skill in result.skills:
                if not skill.source_reference:
                    skill.source_reference = file_name
                all_extracted_skills.append(skill.model_dump())
                
        except Exception as e:
            print(f"❌ Error on {file_name}: {e}")

    # ==========================================
    # 6. SAVE AGGREGATED JSON
    # ==========================================
    if all_extracted_skills:
        output_file = OUTPUT_DIR / "extracted_skills_raw_v2.json"
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(all_extracted_skills, f, indent=2)
            print(f"\n💾 Extraction Complete! Saved {len(all_extracted_skills)} procedures to:\n{output_file}")
        except Exception as e:
            print(f"\n❌ Error saving JSON file: {e}")
    else:
        print("\n⚠ Pipeline finished, but no skills were extracted to save.")

if __name__ == "__main__":
    run_full_context_pipeline()