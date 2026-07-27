# Company Brain V3: Project Documentation and Architecture Reference

## 1. Project Overview

### Purpose

Company Brain V3 is an enterprise-grade hybrid AI platform designed to unify static corporate knowledge and dynamic workflow execution. It transforms standard operating procedures (SOPs) and company manuals from passive reading materials into actively executable, automated workflows.

### Problem Being Solved

Traditional Retrieval-Augmented Generation (RAG) systems act exclusively as search engines. They can answer "How do I onboard an employee?" by summarizing an HR document, but they cannot actually execute the onboarding process. Conversely, traditional automation tools require rigid, pre-programmed logic that breaks when policies change. Company Brain solves this by dynamically extracting actionable workflows from raw policy text and orchestrating multi-agent execution across internal systems with strict human oversight.

### High-Level Capabilities

* **Grounded Conversational Q&A:** Accurate policy retrieval with zero hallucination, enforced by parent-child context reconstruction and exact source citations.
* **Autonomous Agentic Orchestration:** Dynamic execution of HR and IT workflows using LangGraph state machines.
* **Human-in-the-Loop (HITL) Execution:** Safe workflow pausing for human approvals, data injection, and manual fallback when integrations are missing.
* **Capability Gatekeeping:** Intelligent pre-execution scanning to prevent the system from attempting to automate unbuilt or unauthorized tasks.

### Overall Design Philosophy

* **Decoupled Pipelines:** Information retrieval (Conversational) and task execution (Procedural) are isolated to prevent cross-contamination of logic.
* **Safety First:** The system assumes LLMs are prone to hallucination. Execution is gated by strict Pydantic schemas, Python validation logic, and human approval checkpoints.
* **Graceful Degradation:** If an agent lacks a required tool, the system does not crash. It pauses, provides manual instructions to the user, and waits for confirmation to proceed.

## 2. System Architecture

The architecture is divided into four major subsystems:

### Conversational Pipeline

* **Purpose:** Handle user Q&A regarding company policies.
* **Responsibilities:** Embed queries, retrieve child chunks, recover parent context, and generate grounded answers.
* **Interactions:** Receives queries from the FastAPI chat router, queries Qdrant and PostgreSQL, calls the Gemini LLM.
* **Dependencies:** Qdrant, PostgreSQL, Google Gemini API, OpenRouter (Nemotron embeddings).

### Procedural Pipeline

* **Purpose:** Extract and retrieve actionable workflows from raw text.
* **Responsibilities:** Filter noisy corporate documents, extract structured JSON schemas (`WorkflowSkill`), embed procedures, and retrieve the most relevant procedure for a given operational command.
* **Interactions:** Read from `extracted_data`, output to `extracted_procedures`, provide data to the LangGraph Orchestrator.
* **Dependencies:** Docling (parsing), LangChain, Gemini API, Nemotron-3-Ultra, Qdrant.

### Automation Framework (LangGraph)

* **Purpose:** Execute the retrieved procedural JSONs.
* **Responsibilities:** Maintain state across steps, validate tool availability, execute webhook integrations, pause for human approval, and handle state transitions.
* **Interactions:** Invoked by the FastAPI recruitment router, reads from the Procedural Pipeline, triggers external n8n webhooks.
* **Dependencies:** LangGraph, FastAPI.

### External Integrations Layer

* **Purpose:** Connect the AI to real-world software.
* **Responsibilities:** Execute specific actions like posting to Discord, dispatching emails, or connecting to external APIs.
* **Interactions:** Receives HTTP POST payloads from the LangGraph Dynamic Worker node.
* **Dependencies:** n8n workflow automation server.

## 3. Repository Structure

### `src/backend/`

* **Purpose:** The core REST API layer.
* **Responsibilities:** Serve HTTP endpoints, manage CORS, and route requests to the appropriate AI pipelines.
* **Important Files:**
* `main.py`: Application initialization and middleware configuration.
* `routers/chat_mode.py`: Endpoint for conversational Q&A.
* `routers/recruitment_mode.py`: Endpoints for initiating and advancing LangGraph automations.



### `src/frontend/`

* **Purpose:** The user interface.
* **Responsibilities:** Render a multi-page Streamlit app, maintain UI session state, poll the backend for graph status, and translate raw JSON state into a human-readable progress map.
* **Important Files:**
* `app.py`: Contains the Platform Showcase, Chat Mode, and Automations Command Center.



### `src/automations/recruitment/`

* **Purpose:** The execution engine for HR workflows.
* **Responsibilities:** Define the graph topology, state schema, and node logic.
* **Important Files:**
* `state.py`: Defines `RecruitmentState` TypedDict.
* `graph.py`: Compiles the LangGraph `StateGraph` and conditional edges.
* `agent_orchestrator.py`: Retrieves the procedure and runs the Capability Gatekeeper.
* `agent_dynamic_worker.py`: Executes individual steps based on the `current_step_index`.
* `tools.py`: Maintains the `KNOWN_TOOLS` registry and webhook trigger functions.



### `src/procedural_pipeline/`

* **Purpose:** Offline extraction and runtime retrieval of procedures.
* **Responsibilities:** Convert raw Markdown into structured JSON and search the vector database.
* **Important Files:**
* `proc_extractor.py`: The 3-stage heuristic and LLM extraction script.
* `proc_embedder.py`: Batches and embeds the JSON skills into Qdrant.
* `proc_retrieval.py`: Embeds runtime commands, queries Qdrant, and forces the LLM to output a validated `ProceduralResponse` schema.



### `src/ingestion/` & `src/chunker.py`

* **Purpose:** Raw document ingestion for the conversational pipeline.
* **Responsibilities:** Parse PDFs via Docling, split text into parent and child chunks, and persist to databases.
* **Important Files:**
* `parser.py`: Cloud-based (Colab) Docling execution script.
* `chunker.py`: Connects to PostgreSQL, manages `MarkdownHeaderTextSplitter` and `RecursiveCharacterTextSplitter`.



## 4. Ingestion Pipeline

### Document Sources

Raw corporate policies, HR manuals, and IT handbooks in PDF or PPTX format.

### Extraction

Processed using Docling (running on a T4 GPU in Google Colab). Docling is used because of its superior ability to handle complex tables, optical character recognition (OCR), and mathematical formulas, outputting highly clean Markdown.

### Chunking Strategy and Parent-Child Architecture

Standard chunking destroys document context. If a bullet point says "- Must have 5 years experience", standard chunking loses the header indicating this applies to a "Senior AI Engineer".
The system uses a Parent-Child architecture:

* **Parent Chunks:** The document is split at major Markdown headers (`#`, `##`, `###`) using LangChain's `MarkdownHeaderTextSplitter`. These large, context-rich chunks are stored in a PostgreSQL database with a UUID.
* **Child Chunks:** The Parent Chunks are further split into strict 500-character blocks using `RecursiveCharacterTextSplitter`. These blocks contain a metadata reference (`parent_id`) to their specific PostgreSQL parent.

### Embedding and Storage

Child chunks are embedded using Nemotron (`nvidia/llama-nemotron-embed-vl-1b-v2:free`) and stored in Qdrant (`conversational_library_v3`). This allows the system to achieve high-precision semantic search on small text blocks while retrieving massive context blocks for the LLM.

## 5. Conversational Pipeline

### Request Lifecycle

* User submits a query via the Streamlit Chat UI.
* Request is routed to `chat_mode.py`.

### Retrieval and Context Reconstruction

* The query is embedded via Nemotron.
* Qdrant returns the top-$k$ closest child chunk vectors.
* The system extracts the `parent_id` from the metadata of each child chunk.
* The system queries PostgreSQL to fetch the complete parent text for those UUIDs.

### Generation and Guardrails

* The prompt is constructed using the user query and the retrieved parent context.
* Gemini generates the response.
* **Guardrail:** The system is explicitly prompted to state "information not found" if the context does not contain the answer, preventing hallucination.
* **Citations:** Source document names are appended to the response payload and rendered in an expandable UI widget in Streamlit.

## 6. Procedural Pipeline

### Procedural Extraction

Corporate manuals mix actionable steps with philosophical filler. The `proc_extractor.py` isolates actions via a 3-stage process.

### Heuristic Filtering

A regular expression function scans the Markdown and drops any sections that do not contain list markers (numbers or bullets), instantly eliminating heavy narrative prose.

### Gemini Filtering

The surviving text is passed to Gemini 2.5 Flash Lite with instructions to drop FAQs and simple Q&A, returning only multi-step operational instructions.

### Nemotron Structuring and JSON Generation

The filtered text is passed to Nemotron-3-Ultra with a strict Pydantic schema requirement (`WorkflowSkill`). Nemotron maps the text into discrete steps, identifying the `actor`, `condition`, `ats_criteria`, and required `system_or_tool`.

### Embedding, Retrieval, and Validation

* JSONs are embedded via `proc_embedder.py` and stored in Qdrant (`procedural_library_v3`).
* At runtime, `proc_retrieval.py` searches Qdrant using the user's operational command.
* **Validation Guardrail:** Gemini reviews the retrieved JSON against the user query. If they are irrelevant to each other, Pydantic's `Optional` field allows the LLM to return `None`. The system catches this and cleanly returns an empty dictionary `{}` to prevent executing the wrong workflow.

## 7. Automation Framework

### Orchestration and LangGraph Workflow

The state machine is built using LangGraph. The `RecruitmentState` dictionary serves as the shared memory across nodes, tracking `messages`, `procedural_json`, `hr_approval_status`, `current_step_index`, and integration-specific variables (like `assessment_test_link`).

### Capability Gatekeeper (Orchestrator Node)

When a workflow begins, the Orchestrator Node acts as a firewall. It fetches the procedural JSON and scans the `steps` array.

* It cross-references every `system_or_tool` against the `KNOWN_TOOLS` array defined in `tools.py`.
* **Zero Tools Found:** If the procedure requires tools that do not exist or are `null`, the orchestrator halts execution, sets state to `Unbuilt_Capability_Detected`, and prompts the user to contact a developer.
* **Partial Tools Found:** If at least one known tool exists, it sets the state to `Pending_JSON_Approval` to allow partial automation.

### Agent Responsibilities and Tool Execution

* The **Dynamic Worker Node** reads the `current_step_index` from the state.
* It extracts the `system_or_tool` for that specific step.
* If the tool is in `KNOWN_TOOLS`, it executes the mapped Python function (e.g., triggering an n8n webhook via `requests.post`).
* It then increments the `current_step_index` and updates the `hr_approval_status` for the next required human checkpoint.

### Fallback Behavior and Error Recovery

* If the Worker hits a step where the tool is unbuilt, it safely pauses the graph by setting `hr_approval_status = "Pending_Manual_Action"`.
* The Streamlit UI instructs the user to perform the step manually.
* When the user clicks "Confirm Manual Action", the frontend explicitly forces the state machine downstream (e.g., injecting `current_step_index: 4` and `hr_approval_status: Pending_Email_Draft`) to break the graph out of the manual pause and prevent infinite execution micro-loops.

## 8. Backend

### API Structure

The backend is a FastAPI application running on Uvicorn. It acts strictly as an HTTP bridge between the stateful LangGraph engine and the stateless Streamlit frontend.

### Endpoints

* `POST /api/v1/chat/query`: Processes conversational queries.
* `POST /api/v1/recruitment/initiate`: Triggers the Orchestrator node to fetch a procedure.
* `GET /api/v1/recruitment/status/{thread_id}`: Returns the current JSON state of a specific LangGraph thread.
* `POST /api/v1/recruitment/approve-step`: Accepts state mutation payloads from the frontend (e.g., human approvals, form data) and invokes the LangGraph instance to resume execution.

## 9. Frontend

### Streamlit Application

The frontend is a multi-page Streamlit application designed for business users, deliberately hiding the underlying JSON state machine mechanics.

### UI Behavior and Interaction

* The Automations Hub uses a visual Status Mapper. It translates raw backend statuses (like `Pending_JSON_Approval`) into human-readable progress indicators (e.g., "Step 1 of 4: Procedure Verification").
* Conditional rendering is used to display action forms. For example, if the status is `Pending_Assessment`, the UI renders a text input for the test link and a "Dispatch" button.
* Session state is maintained locally in Streamlit to hold the current `thread_id` and the latest fetched `recruitment_state`.

## 10. Data Storage

### PostgreSQL

* **Role:** Stores the full-text Parent Chunks for conversational RAG.
* **Details:** Runs on port 5434. Database: `doc_store_v3`. Table: `parent_chunks` (`id UUID PRIMARY KEY`, `content TEXT`, `metadata JSONB`).

### Qdrant

* **Role:** Stores dense vector embeddings.
* **Details:** Runs on port 6337. Contains two collections: `conversational_library_v3` (child chunks) and `procedural_library_v3` (JSON workflow skills).

## 11. Models Used

### Gemini 2.5 Flash

* **Role:** Main logic and generation engine.
* **Why it was chosen:** High speed, strong instruction following, and generous (though volatile) free-tier access.
* **Where it is used:** Conversational answer generation, procedural extraction filtering, and runtime procedural validation (`proc_retrieval.py`).
* **Note on versioning:** The system briefly used `gemini-3.1-flash-lite` during a quota exhaustion event but was reverted to `gemini-2.5-flash` for maximum stability and LangChain `StrOutputParser` compatibility.

### NVIDIA Nemotron-3-Ultra

* **Role:** Complex JSON schema extraction.
* **Why it was chosen:** Massive parameter size allows for highly accurate structured data extraction from noisy text without hallucinating Pydantic keys.
* **Where it is used:** Stage 3 of the offline `proc_extractor.py` pipeline.

### NVIDIA Llama-Nemotron-Embed-VL-1B-V2

* **Role:** Vector generation.
* **Why it was chosen:** Creates highly accurate 2048-dimensional embeddings suitable for Qdrant.
* **Where it is used:** Both conversational child chunk embedding and procedural JSON embedding.

## 12. Complete Runtime Flow

### Conversational Request

1. User enters a policy question in the Streamlit Chat UI.
2. Streamlit sends a POST request with the message history to the FastAPI backend.
3. The RAG engine embeds the latest query using Nemotron.
4. Qdrant returns the closest child chunk vectors and their associated `parent_id` metadata.
5. The backend queries PostgreSQL using the `parent_id`s to retrieve the complete parent paragraphs.
6. The full parent context and user query are passed to Gemini.
7. Gemini generates an answer explicitly grounded in the context.
8. The backend returns the text and source file names to Streamlit.
9. Streamlit displays the response and updates the chat history.

### Procedural Execution

1. HR Manager issues an operational command (e.g., "Hire an AI engineer") and provides a Thread ID in the Automations UI.
2. Streamlit sends a POST request to initiate the LangGraph workflow.
3. The Orchestrator Node extracts the raw query and searches Qdrant for a matching procedure.
4. Gemini validates the match. If valid, it returns the JSON procedure.
5. The Capability Gatekeeper scans the JSON steps against `KNOWN_TOOLS`. If executable tools exist, it updates the state to `Pending_JSON_Approval`.
6. The UI detects the state change and renders an editable data grid showing the extracted steps.
7. The HR Manager reviews the steps and clicks "Approve & Execute".
8. Streamlit posts the approval to the backend, invoking the Dynamic Worker Node.
9. The Worker executes Step 1 by firing the mapped n8n webhook (e.g., Discord Job Post) and updates the state to await the next human input.
10. The UI renders the next form (e.g., Assessment Link injection). This loop continues until all steps are complete or a manual fallback is required.
11. Upon completion of the final step, the state transitions to `Completed`.

## 13. Important Design Decisions

* **Parent-Child Retrieval:** Standard chunking often truncates the surrounding context necessary for LLMs to generate accurate answers. Storing full sections in PostgreSQL while searching on granular child vectors in Qdrant ensures maximum semantic precision without context loss.
* **Separate Pipelines:** Conversational data (policies) and Procedural data (workflows) require entirely different structures. Trying to execute an automation based on unstructured conversational text is unsafe. The dual-pipeline design ensures automations are driven strictly by schema-validated JSON.
* **Capability Gatekeeper:** Extracted corporate procedures usually contain steps the engineering team hasn't built integrations for yet. The Gatekeeper prevents the LangGraph engine from crashing or hallucinating actions by failing gracefully before execution begins.
* **List Index Safety & Output Parsers:** LangChain's `StrOutputParser` was explicitly added to the Orchestrator to prevent `AttributeError` crashes when Gemini returns list-formatted payloads. Similarly, explicit array bounds checking was added to the state manager to prevent `IndexError` crashes on empty message lists.

## 14. Configuration

### Environment Variables

Located in the `.env` file at the repository root:

* `OPENROUTER_API_KEY`: For Nemotron embeddings and extraction.
* `GEMINI_API_KEY` (or `GOOGLE_API_KEY`): For LangChain Gemini integrations.
* `POSTGRES_USER` and `POSTGRES_PASSWORD`: For the PostgreSQL document store.

### Required Services

* **PostgreSQL:** Running on `localhost:5434`.
* **Qdrant:** Running on `localhost:6337`.
* **n8n:** Running on `localhost:5678`.

### Startup Order

1. Ensure Docker/local services (Postgres, Qdrant, n8n) are running.
2. Start the FastAPI backend: `uvicorn src.backend.main:app --reload`
3. Start the Streamlit frontend: `streamlit run src/frontend/app.py`

### Assumptions

* Execution commands are run from the repository root to ensure absolute Python imports (`src.x.y`) resolve correctly.
* Webhook endpoints in `tools.py` assume n8n is running locally without authentication.

## 15. Repository Walkthrough

For a new developer joining the project, the recommended reading order is:

1. **`src/automations/recruitment/state.py` & `tools.py**`: Understand the data structure that flows through the system and the available integration hooks.
2. **`src/automations/recruitment/graph.py`**: Review the LangGraph compilation to understand how the Orchestrator, Worker, and Approval nodes connect via conditional edges.
3. **`src/automations/recruitment/agent_orchestrator.py`**: Read the Gatekeeper logic to understand how workflows are validated before execution.
4. **`src/backend/routers/recruitment_mode.py`**: See how the FastAPI endpoints interact with the compiled LangGraph app.
5. **`src/frontend/app.py`**: Review the Streamlit UI, paying close attention to the `render_automations()` function where backend states are mapped to frontend user experiences.
6. **`src/procedural_pipeline/proc_retrieval.py`**: Understand how procedures are fetched and validated at runtime.

## 16. Extension Guide

### Add a New Tool Integration

1. Open `src/automations/recruitment/tools.py`.
2. Add the internal system name (e.g., `"greenhouse_api"`) to the `KNOWN_TOOLS` array.
3. Write a Python function in `tools.py` that executes the HTTP request to the target service.
4. Update the execution logic in `src/automations/recruitment/agent_dynamic_worker.py` to route to the new function when `step_tool == "greenhouse_api"`.

### Modify Retrieval Logic

* Alter the prompt instructions or Pydantic schema in `src/procedural_pipeline/proc_retrieval.py`.
* Ensure `ProceduralResponse` retains the `Optional` typing for the procedure field to prevent hallucinated fallback matches.

### Change LLMs

* Modify the `ChatGoogleGenerativeAI` or `ChatOpenAI` initializations in the relevant pipeline scripts (`proc_retrieval.py`, `rag_engine.py`, `agent_orchestrator.py`).
* Ensure `StrOutputParser()` remains in the chain to handle formatting quirks between different model providers.

## 17. Limitations

* **Free-Tier API Vulnerability:** The platform relies on free-tier keys for Gemini and OpenRouter. High query rates occasionally trigger `503 Service Unavailable` errors, requiring the user to wait for quota resets.
* **Manual Tool Mapping:** When `proc_extractor.py` processes raw PDFs, the `system_or_tool` field is often `null` because standard PDFs do not reference internal IT tools (like n8n webhooks). These fields must currently be manually updated in the extracted JSON files for full automation.
* **Hardcoded Webhooks:** The n8n integration URLs are hardcoded in `tools.py` and assume a local environment.
* **In-Memory Checkpointing:** LangGraph currently uses `MemorySaver`. Restarting the FastAPI server erases all active workflow threads.

## 18. Future Roadmap

* **Database Checkpointing:** Migrate LangGraph state management from `MemorySaver` to `PostgresSaver` to ensure workflow threads survive server reboots.
* **Dynamic Webhook Registry:** Move webhook URLs out of `tools.py` into environment variables or a configuration database.
* **Automated Ticket Generation:** Connect the "Contact Developer" UI button to an API that automatically generates a Jira/Trello ticket containing the `Unbuilt_Capability_Detected` JSON payload.
* **Automated Tool Mapping Layer:** Introduce an LLM step post-extraction that maps generic PDF instructions (e.g., "Post the job") to known company tools (e.g., "n8n_discord").

## 19. Key Takeaways

Company Brain V3 represents a shift from passive knowledge bases to active operational engines. By maintaining strict separation between unstructured conversation and structured procedural execution, enforcing Parent-Child context recovery, and routing autonomous agents through rigorous Capability Gatekeepers and Human-in-the-Loop approval screens, the system provides high-speed enterprise automation without sacrificing safety, accuracy, or governance.

## Legacy Versions

Versions V1 and V2 have been preserved in this repository under the legacy-versions directory for reference and to document the project's architectural evolution. These versions are no longer actively maintained or developed, as all future enhancements, research, and new features are focused exclusively on V3, which introduces the platform's current enterprise architecture and serves as the foundation for future development.

## **About the Author**

Muhammad Abdullah Iftikhar is a Computer Science undergraduate at PIEAS and an AI Engineer Intern focused on building practical enterprise AI systems.

His interests lie at the intersection of knowledge retrieval, workflow intelligence, agent orchestration, and business process automation. Company Brain represents his ongoing effort to explore how organizations can transform unstructured knowledge into reliable, actionable intelligence while maintaining strong human oversight.

The project serves as both a research and engineering platform for experimenting with advanced retrieval architectures, procedural knowledge extraction, multi-agent systems, and human-in-the-loop automation.
