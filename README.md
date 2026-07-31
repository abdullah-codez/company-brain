# Company Brain V3: Project Documentation and Architecture Reference

## 1. Project Overview
Company Brain V3 is a dual-pipeline AI system that combines Retrieval-Augmented Generation (RAG) with multi-agent workflow execution. Unlike standard RAG systems that only answer questions, this architecture dynamically extracts standard operating procedures (SOPs) from raw policy text and executes them as automated workflows using a LangGraph state machine.
Information retrieval (Conversational) and task execution (Procedural) are strictly decoupled to prevent logic cross-contamination.

**Note:** The default text data included in this repository is a demo corpus sourced from GitLab's public employee handbook.

# Project Setup Guide

Follow the steps below to set up the project on your local machine, prepare the databases, ingest the required data, configure automations, and launch the application.

---

# Phase 1: Environment & Services Setup

## 1. Clone the Repository

```bash
git clone <your-repository-url>
cd company-brain-v3
```

## 2. Create and Activate a Virtual Environment

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## 4. Start the Databases

Launch PostgreSQL and Qdrant using Docker Compose.

```bash
docker-compose up -d
```

---

# Phase 2: Configuration & Data Preparation

## 1. Configure Environment Variables

Create a `.env` file in the project root (or copy `.env.example`) and configure the required environment variables.

```env
POSTGRES_PASSWORD=admin_password
GDRIVE_PROJECT_PATH=CompanyBrainProject

# Add your API keys
GEMINI_API_KEY=
OPENROUTER_API_KEY=
N8N_WEBHOOK_URL=
```

---

## 2. Prepare the Data Directory

Create the following folder structure inside your Google Drive:

```text
CompanyBrainProject/
└── raw_data/
```

Place the following files inside `raw_data`:

- The PDF(s) you want to ingest.
- A recruitment image named **Hiring** (e.g. `Hiring.png` or `Hiring.jpg`) used by the recruitment automation workflow.

---

# Phase 3: Pipeline Execution

Run the ingestion pipelines in the following order.

---

## Conversational Pipeline

Generate embeddings and populate the conversational knowledge base.

```bash
python src/conversational_pipeline/embedder.py
```

Verify retrieval:

```bash
python src/conversational_pipeline/retrieval.py
```

---

## Procedural Pipeline

### Step 1: Extract Procedures

```bash
python src/procedural_pipeline/proc_extractor.py
```

---

### Step 2: Replace the Generated JSON with Mock Data

Open the generated file:

```text
extracted_skills_raw_v2.json
```

Replace its contents with the following JSON:

```json
{
  "skill_name": "Internal Job Application Process",
  "description": "End-to-end automated process for managing internal vacancies, from broadcasting the job to current team members through to scheduling interviews.",
  "trigger": "HR initiates an internal hiring drive for a vacant position.",
  "prerequisites": [
    "Finalized internal job description",
    "Active employee directory data"
  ],
  "steps": [
    {
      "step_number": 1,
      "title": "Broadcast Internal Vacancy",
      "desc": "Post the internal job vacancy description, requirements, and application link to the company-wide internal communication channels.",
      "evaluation_criteria": null,
      "condition": null,
      "actor": "HR Automations Agent",
      "system_or_tool": "n8n_discord"
    },
    {
      "step_number": 2,
      "title": "Dispatch Application & Assessments",
      "desc": "Upon receiving initial interest from a team member, send the automated email containing the internal application form and preliminary competency assessment link.",
      "evaluation_criteria": null,
      "condition": "Team member requests application",
      "actor": "HR Automations Agent",
      "system_or_tool": "n8n_email"
    },
    {
      "step_number": 3,
      "title": "Filter Internal Submissions",
      "desc": "Review submitted application forms and preliminary assessment scores to ensure the internal candidate meets the baseline transition criteria.",
      "evaluation_criteria": "All required fields completed; assessment scores meet acceptable baseline.",
      "condition": null,
      "actor": "HR Manager",
      "system_or_tool": "easyevaluate_api"
    },
    {
      "step_number": 4,
      "title": "Send Interview Schedule",
      "desc": "Compare passed candidate availability with interviewers' working hours and dispatch a custom email containing the calendar invite and interview guide.",
      "evaluation_criteria": "Availability matches interviewers' working hours; invite successfully sent.",
      "condition": "Candidate passes evaluation filter",
      "actor": "HR Automations Agent",
      "system_or_tool": "n8n_custom_email"
    }
  ],
  "edge_cases": [
    {
      "condition": "Candidate fails baseline assessment",
      "resolution": "Dispatch polite rejection email encouraging future internal applications."
    },
    {
      "condition": "No availability match found",
      "resolution": "Trigger manual HR intervention to find alternative times directly with the candidate."
    }
  ],
  "source_reference": "Adapted from GitLab Handbook: Promotions & Transfers"
}
```

---

### Step 3: Generate Embeddings

```bash
python src/procedural_pipeline/proc_embedder.py
```

---

### Step 4: Verify Retrieval

```bash
python src/procedural_pipeline/proc_retrieval.py
```

---

# Phase 4: Configure n8n Workflows

1. Open your n8n instance.
2. Navigate to the `integrations/n8n/` directory in this repository.
3. Open each workflow `.json` file.
4. Copy its contents.
5. Create a new workflow in n8n and paste the JSON.
6. Configure the required credentials:
   - Google Authentication
   - Discord Connection
7. Activate each workflow.

---

# Phase 5: Launch the Application

## 1. Start the FastAPI Backend

Open a new terminal, activate the virtual environment, and run:

```bash
fastapi dev src/backend/main.py

# OR

uvicorn src.backend.main:app --reload
```

---

## 2. Start the Streamlit Frontend

Open another terminal, activate the virtual environment, and run:

```bash
streamlit run src/frontend/app.py
```

---

## 3. Access the Application

Open your browser and navigate to:

```text
http://localhost:8501
```

You can now interact with the Company Brain application through the Streamlit interface.

## 2. System Architecture

### 1. Conversational Q&A Pipeline
* **Purpose:** Grounded policy retrieval with zero hallucination.
* **Mechanism:** Utilizes parent-child chunking to reconstruct document context while providing exact source citations.
* **Stack:** FastAPI, Qdrant, PostgreSQL, Gemini API, OpenRouter (Nemotron embeddings).

### 2. Procedural Extraction Pipeline
* **Purpose:** Transforms static text into structured WorkflowSkill JSON schemas.
* **Mechanism:** Filters noisy corporate documents, extracts actionable operational steps, and embeds them into a dedicated procedural vector library.
* **Stack:** Docling (parsing), LangChain, Gemini API, Nemotron-3-Ultra, Qdrant.

### 3. Automation Framework (LangGraph)
* **Purpose:** Orchestrates the execution of retrieved procedural JSONs.
* **Mechanism:**
  * **Capability Gatekeeper:** Pre-execution scanning prevents the system from attempting unbuilt tasks.
  * **Human-in-the-Loop (HITL):** State machine pauses for human approvals and data injection.
  * **Graceful Degradation:** If an agent lacks a required tool, it pauses and provides manual fallback instructions instead of crashing.
* **Stack:** LangGraph, FastAPI, Pydantic (strict schema validation).

### 4. External Integrations Layer
* **Purpose:** Connects the AI logic to real-world software.
* **Mechanism:** Receives HTTP POST payloads from the LangGraph dynamic worker nodes to execute actions (e.g., Discord messages, emails).
* **Stack:** n8n workflow automation server.

## 3. Repository Structure

### Root Configuration (/)
* **Purpose:** Core environment, dependencies, and container definitions.
* **Important Files:** docker-compose.yml (Postgres & Qdrant infrastructure), requirements.txt (Python dependencies), .env.example (Template for API keys), and .gitignore. (Note: legacy-versions/ contains archived v1/v2 iterations).

### src/backend/
* **Purpose:** The core REST API layer.
* **Responsibilities:** Serve HTTP endpoints and route requests to the appropriate pipelines.
* **Important Files:**
  * main.py: Application initialization and middleware.
  * routers/conversational_mode.py: Endpoint for RAG Q&A (handles chat history).
  * routers/recruitment_mode.py: Endpoints for triggering LangGraph automations.

### src/frontend/
* **Purpose:** The user interface.
* **Responsibilities:** Render the multi-page Streamlit app and maintain UI session state.
* **Important Files:**
  * app.py: Contains the Chat Mode and Automations Command Center.

### src/automations/recruitment/
* **Purpose:** The execution engine for workflows.
* **Responsibilities:** Define graph topology, state schema, and execute dynamic nodes.
* **Important Files:**
  * graph.py & state.py: Compiles the LangGraph StateGraph and defines the TypedDict schema.
  * agent_orchestrator.py: Retrieves procedures and runs the Capability Gatekeeper.
  * agent_dynamic_worker.py: Executes individual steps via tools.
  * agent_job_poster.py, agent_assessment_dispatcher.py, agent_custom_emailer.py: Specialized task executors.
  * tools.py: Maintains the webhook triggers and KNOWN_TOOLS registry.
  * config.json / config.example.json: Local n8n webhook URL definitions.
  * temp_email_draft.txt / temp_procedure_edit.json: Temporary runtime artifacts for human-in-the-loop edits.

### src/conversational_pipeline/
* **Purpose:** RAG document processing and retrieval logic.
* **Responsibilities:** Split text, embed vectors, rerank results, and generate grounded answers.
* **Important Files:**
  * chunker.py: Manages parent/child Markdown text splitting.
  * embedder.py: Pushes document vectors to Qdrant.
  * reranker.py: Scores and filters vector search results.
  * retrieval.py: Orchestrates PostgreSQL fetching and Gemini response generation.

### src/procedural_pipeline/
* **Purpose:** Offline extraction and runtime retrieval of procedures.
* **Responsibilities:** Convert raw Markdown into structured JSON and search the procedural vector database.
* **Important Files:**
  * proc_extractor.py: The LLM extraction script converting SOPs to JSON schema.
  * proc_embedder.py: Batches and embeds extracted skills into Qdrant.
  * proc_retrieval.py: Queries Qdrant at runtime and forces LLM output to a validated ProceduralResponse.
  * extracted_procedures/.gitkeep: Preserves the output directory for generated JSONs.

### src/ingestion/
* **Purpose:** Raw document parsing.
* **Responsibilities:** Convert raw PDFs/PPTXs into clean Markdown.
* **Important Files:**
  * docling_cloud_parser.ipynb: Cloud-based Colab notebook for GPU-accelerated Docling execution.
  * parser.py: Breadcrumb script directing users to the Colab notebook.

### integrations/n8n/
* **Purpose:** External workflow connections.
* **Responsibilities:** Hold the export files required to link the AI to real-world software.
* **Important Files:** Contains .json exports (job-post-auto-Gdrive.json, custom_email_automation.json, etc.) ready to be imported directly into a local n8n instance.

## 4. Ingestion Pipeline
*   **Parsing:** Raw PDFs and PPTXs are extracted into clean Markdown using Docling (GPU-accelerated).
*   **Parent-Child Chunking:** To preserve document context, Markdown is split at major headers (Parent Chunks) and stored in PostgreSQL. These are further divided into **1000-character blocks with a 200-character overlap** (Child Chunks) and embedded into Qdrant, retaining a UUID reference to their parent.

## 5. Conversational Pipeline (RAG)
*   **Retrieval Flow:** 
    1. Query is embedded via Nemotron.
    2. Qdrant retrieves the closest child chunk vectors.
    3. **Reranker** scores and filters the retrieved child chunks for maximum relevance.
    4. The system maps the child metadata to PostgreSQL to retrieve the complete, context-rich Parent Chunks.
*   **Generation:** Gemini constructs a grounded response with exact source citations. It is explicitly sandboxed to state "information not found" rather than hallucinate outside the retrieved context.

## 6. Procedural Pipeline
*   **Extraction:** A 3-stage pipeline isolates actionable operational steps from corporate filler:
    1. *Heuristic Filtering:* Regex eliminates sections without list/bullet markers.
    2. *LLM Filtering:* Gemini drops FAQs and narrative prose.
    3. *Schema Structuring:* An Nemotron-3-Ultra forces the surviving text into a strict Pydantic JSON schema (`WorkflowSkill`).
*   **Runtime Validation:** Extracted JSONs are embedded in Qdrant. At runtime, the LLM reviews the retrieved JSON against the user's command. If irrelevant, it safely returns an empty payload to prevent executing the wrong workflow.

## 7. Automation Framework (LangGraph)
*   **State Machine:** Uses a centralized state dictionary to track current steps, approvals, and procedural data across execution nodes.
*   **Capability Gatekeeper:** The Orchestrator node scans the required `system_or_tool` fields against the `KNOWN_TOOLS` registry. It halts entirely if no tools are built, or proceeds to 'Pending Approval' if partial automation is possible.
*   **Dynamic Worker & Fallbacks:** Executes mapped Python functions (e.g., n8n webhooks). If a step requires an unbuilt tool, the graph safely pauses execution, prompts the user via the UI to complete the step manually, and awaits human confirmation to resume.

## 8. Backend (FastAPI)
*   Acts strictly as an HTTP bridge between the stateful LangGraph engine and the stateless Streamlit frontend.
*   **Core Endpoints:** Handles chat queries, initiates LangGraph threads, polls current JSON state, and accepts state-mutation payloads (human-in-the-loop approvals/data injection) to resume paused workflows.

## 9. Frontend (Streamlit)
*   **UI Translation:** Hides raw JSON state mechanics from the business user, translating backend graph statuses into a visual, human-readable progress tracker.
*   **Interactive Pauses:** Conditionally renders input forms (e.g., requesting an assessment link) exactly when the LangGraph backend pauses for human data injection.
.

## 10. Data Storage

### PostgreSQL
* **Role:** Stores the full-text Parent Chunks for conversational RAG.
* **Details:** Runs on port 5434. Database: doc_store_v3. Table: parent_chunks (id UUID PRIMARY KEY, content TEXT, metadata JSONB).

### Qdrant
* **Role:** Stores dense vector embeddings.
* **Details:** Runs on port 6337. Contains two collections: conversational_library_v3 (child chunks) and procedural_library_v3 (JSON workflow skills).

## 11. Models Used

### Gemini 2.5 Flash
* **Role:** Main logic and generation engine.
* **Usage:** Conversational Q&A, procedural filtering, and runtime validation. Chosen for high speed and strong instruction following. 

### NVIDIA Nemotron-3-Ultra
* **Role:** Complex JSON schema extraction.
* **Usage:** Stage 3 of the offline extraction pipeline (proc_extractor.py). Chosen because its massive parameter size allows for highly accurate structured data extraction without hallucinating Pydantic keys.

### NVIDIA Llama-Nemotron-Embed-VL-1B-V2
* **Role:** Vector generation.
* **Usage:** Embeds both conversational child chunks and procedural JSONs. Chosen for creating highly accurate 2048-dimensional embeddings for Qdrant.

## 12. Key Design Decisions
* **Parent-Child Retrieval:** Solves context loss by searching highly specific child chunks in Qdrant while feeding the complete, context-rich parent paragraphs from PostgreSQL to the LLM.
* **Decoupled Pipelines:** Strictly separates conversational Q&A from procedural execution. This guarantees that automations are driven solely by structured, validated JSON rather than unpredictable text.
* **Capability Gatekeeper:** Safeguards execution by cross-referencing required actions against known tools, gracefully pausing workflows instead of hallucinating unbuilt tasks.
* **Robust Error Handling:** Utilizes structured output parsers and explicit array-bounds checking (such as preserving conversational memory) to prevent common LLM formatting crashes and indexing errors.

## 14. Configuration & Startup
* **Environment Variables:** Copy .env.example to .env in the root directory and populate your API keys (OPENROUTER_API_KEY, GEMINI_API_KEY) and database credentials (POSTGRES_USER, POSTGRES_PASSWORD) and GDRIVE_PROJECT_PATH (pointing to your local CompanyBrainProject folder containing the .md source documents). 
* **Webhook Configuration:** Copy config.example.json to config.json inside src/automations/recruitment/ to map your active n8n webhook URLs.
* **Infrastructure:** Start the PostgreSQL (port 5434) and Qdrant (port 6337) databases by running docker-compose up -d from the repository root.
* **External Integrations:** Ensure your local n8n instance is running on port 5678 and import the automation workflows from the integrations/n8n/ folder.
* **Application Startup:** Open two separate terminals, navigate to the src directory, and start the services:
  * **Backend:** cd src then python -m backend.main
  * **Frontend:** cd src then streamlit run frontend/app.py

## 15. Extension Guide

### Deploying a New Automation Pack
The platform is designed to scale dynamically. To add an entirely new automated workflow (e.g., "Employee Onboarding" or "IT Ticket Triage"), follow this lifecycle:
1. **Document Ingestion:** Add the raw SOP or policy document to your source directory. The Procedural Pipeline will automatically extract the steps and generate the required JSON schema.
2. **Webhook Creation:** Build the required execution logic (e.g., sending an email, updating a database) in your n8n instance and export the webhook URLs.
3. **Tool Registration:** Open src/automations/recruitment/tools.py to add the new tool names to the KNOWN_TOOLS registry, then map those tools to their respective webhooks in agent_dynamic_worker.py.

### Modify Procedural Retrieval
* Update the system prompts or the Pydantic schema in src/procedural_pipeline/proc_retrieval.py.
* Ensure the 'procedure' field inside the ProceduralResponse schema remains Optional so the system can gracefully reject workflows that do not match the user's command.
.

## 16. Known Limitations
* **In-Memory State Persistence:** The LangGraph state machine currently uses in-memory checkpointing. If the FastAPI backend restarts, all active or paused human-in-the-loop workflows are wiped. Production deployment will require migrating to a persistent database checkpointer (e.g., integrating LangGraph with PostgreSQL).
* **Authentication and Access Control:** The FastAPI endpoints and external n8n webhooks assume a trusted internal environment and lack explicit authorization. Currently, anyone with access to the Streamlit UI can trigger administrative HR workflows.
* **Manual Integration Bottleneck:** While the extraction pipeline automatically identifies required actions, mapping those actions to specific APIs (the system_or_tool field) requires manual developer intervention to build the corresponding n8n webhooks before the automation becomes executable.
* **Batch Ingestion Overhead:** The ingestion pipeline handles static file drops well but does not support real-time document streaming or targeted single-file updates. Modifying a policy requires re-running the offline Docling and embedding scripts.

## 17. Future Roadmap
* **Persistent State Management:** Migrate LangGraph state management from in-memory checkpointing to a persistent database (e.g., PostgreSQL) to ensure paused human-in-the-loop workflow threads survive server reboots.
* **Role-Based Access Control (RBAC):** Implement authentication across the FastAPI backend and Streamlit UI to ensure only authorized personnel can approve and execute sensitive operational workflows.
* **Real-Time Delta Ingestion:** Upgrade the ingestion pipeline from a manual batch process to a real-time event listener (e.g., Google Drive webhooks) that automatically re-chunks and re-embeds only the specific documents that have been modified.
* **Automated Developer Handoff:** Connect the Capability Gatekeeper to an internal ticketing API (like Jira or Linear). When a workflow halts due to an unbuilt tool, the system will automatically generate a ticket for the engineering team containing the required JSON payload.
* **Automated Tool Mapping:** Introduce an LLM evaluation step post-extraction that intelligently maps generic SOP instructions (e.g., "Post the job online") directly to the existing KNOWN_TOOLS registry, reducing the need for manual JSON configuration.

## 19. Key Takeaways
Company Brain V3 transforms passive corporate knowledge bases into active operational engines. By strictly decoupling conversational Q&A from structured procedural execution, the platform ensures that autonomous agents only act on validated, schema-enforced data. Through Parent-Child context recovery, intelligent Capability Gatekeepers, and Human-in-the-Loop approvals, the system delivers high-speed enterprise automation without sacrificing accuracy, safety, or governance. 

## Legacy Versions
Versions V1 and V2 have been preserved in this repository under the legacy-versions directory for reference and to document the project's architectural evolution. These versions are no longer actively maintained or developed, as all future enhancements, research, and new features are focused exclusively on V3, which introduces the platform's current enterprise architecture and serves as the foundation for future development.

## About the Author
Muhammad Abdullah Iftikhar is a Computer Science undergraduate at PIEAS and an AI Engineer Intern focused on building practical enterprise AI systems.
His interests lie at the intersection of knowledge retrieval, workflow intelligence, agent orchestration, and business process automation. Company Brain represents his ongoing effort to explore how organizations can transform unstructured knowledge into reliable, actionable intelligence while maintaining strong human oversight.
The project serves as both a research and engineering platform for experimenting with advanced retrieval architectures, procedural knowledge extraction, multi-agent systems, and human-in-the-loop automation.