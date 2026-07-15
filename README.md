# **Company Brain**

## **Enterprise Knowledge & Workflow Intelligence Platform**

Company Brain is an enterprise AI system designed to transform scattered organizational documentation into structured, searchable, and eventually executable organizational intelligence.

Unlike traditional RAG systems that simply answer questions from documents, Company Brain separates conversational knowledge from procedural knowledge, enabling the system to not only explain how an organization works but also understand how organizational processes are executed.

The long-term vision is to evolve Company Brain from a passive knowledge retrieval system into a human-supervised multi-agent execution platform capable of assisting departments such as HR, Operations, Compliance, and Internal Support.

---

# **Project Evolution**

## **V1 \- Markdown Knowledge Assistant**

The first version focused on proving the viability of organizational knowledge retrieval.

### **Features**

* Markdown document ingestion  
* Basic chunking  
* Embedding generation  
* Vector search  
* Conversational question answering

### **Limitations**

* Markdown-only support  
* No procedural understanding  
* No parent-child retrieval  
* No workflow extraction  
* No document hierarchy preservation

This version validated the core idea that organizational knowledge could be made searchable through semantic retrieval.

---

## **V2 – Multi-Format Enterprise Ingestion**

As real companies rarely store knowledge exclusively in Markdown, the project evolved to support enterprise document formats.

### **Major Addition**

* Docling-based ingestion

### **Supported Formats**

* PDF  
* PPTX  
* Markdown

### **Goal**

Validate whether complex organizational documents could be converted into AI-consumable formats without losing valuable information.

### **Key Learnings**

While Docling successfully handled document conversion, it flattened document structures and converted all headings into generic markdown representations.

This exposed a major challenge:

Enterprise knowledge retrieval requires preserving document hierarchy.

The lessons learned in V2 directly influenced the architecture of V3.

---

# **V3 \- Dual Pipeline Knowledge Architecture**

V3 represents the first complete version of Company Brain.

This architecture introduces specialized pipelines for different types of organizational knowledge.

---

# **Core Philosophy**

Not all organizational knowledge is the same.

Some information is:

### **Conversational**

Examples:

* What is the company leave policy?  
* What are the responsibilities of engineering managers?  
* What is our onboarding process?

These require contextual retrieval and natural language generation.

---

### 

### **Procedural**

Examples:

* How do I onboard a new employee?  
* How do I publish a job posting?  
* How do I process a resignation request?

These require structured workflows rather than paragraph generation.

Treating both types identically leads to poor retrieval quality and weak execution capabilities.

V3 solves this problem through dedicated pipelines.

---

# **Ingestion Layer**

One of the most important innovations in the project.

---

## **Problem**

Traditional chunking destroys context.

Small chunks improve retrieval precision but reduce context quality.

Large chunks improve context quality but reduce retrieval precision.

---

## **Solution**

Custom 3-Step Chunking Architecture

### **Step 1**

Semantic Header Split

Documents are divided using their logical section structure.

---

### **Step 2**

Smart Aggregation

Small adjacent sections are merged together until approximately:

2500 characters

These become Parent Chunks.

---

### **Step 3**

Recursive Splitting

Parent chunks are recursively divided into:

Chunk Size: 1000  
Overlap: 200

These become Child Chunks.

---

# **Parent-Child Retrieval**

A major improvement introduced in V3.

---

## **Storage**

### **Parent Chunks**

Stored inside PostgreSQL.

Purpose:

* Preserve full context  
* Preserve section hierarchy  
* Preserve surrounding information

---

### **Child Chunks**

Stored inside Qdrant.

Purpose:

* Efficient vector search  
* High retrieval precision

---

## **Retrieval Process**

User Query

↓

Vector Search

↓

Top 30 Child Chunks

↓

Nemotron Reranking

↓

Top 5 Child Chunks

↓

Parent Recovery

↓

Gemini Answer Generation  
---

# **Conversational Pipeline**

The conversational pipeline handles informational questions.

Examples:

* Policy questions  
* Documentation lookup  
* Department knowledge  
* Organizational information

---

## **Workflow**

User Query

↓

Embedding Generation

↓

Qdrant Retrieval

↓

Top 30 Results

↓

Nemotron Cross Encoder

↓

Top 5 Results

↓

Parent Recovery

↓

Gemini 2.5 Flash

↓

Final Answer  
---

## **Features**

### **Citation Awareness**

Responses are grounded in retrieved context.

### **Anti-Hallucination Design**

The model is instructed to avoid unsupported claims.

### **Related Documents**

The system surfaces additional highly relevant documents that were not included in final answer generation.

This improves discoverability and user trust.

---

# 

# **Procedural Pipeline**

The procedural pipeline is designed to extract and retrieve executable organizational workflows.

Unlike conversational retrieval, procedural knowledge must be represented as structured data.

---

## **Goal**

Convert organizational procedures into machine-readable workflows.

---

## **Extraction Process**

### **Stage 1**

Heuristic Filtering

Removes obviously irrelevant content.

---

### **Stage 2**

Gemini Flash Filtering

Removes conversational noise and focuses only on actionable content.

---

### **Stage 3**

Nemotron Extraction

Converts procedure text into structured JSON.

---

# **Procedural Schema**

Examples of extracted fields:

{  
  "trigger": "",  
  "steps": \[\],  
  "exceptions": \[\],  
  "systems": \[\],  
  "roles": \[\]  
}  
---

# **ProceduralResponse**

The latest version outputs:

### **Structured Workflow**

Machine-readable JSON

### **Human Summary**

Plain-language explanation

This allows both:

* Agent consumption  
* Human consumption

---

# **Storage Isolation**

Procedural workflows are stored in their own Qdrant collection.

Purpose:

* Avoid retrieval contamination  
* Improve procedural relevance  
* Support future agent execution

---

# **Main Orchestrator**

The orchestrator acts as the central routing system.

---

## **Responsibility**

Determine user intent.

Examples:

### **Conversational Query**

What is our leave policy?

Route to:

Conversational Pipeline  
---

### **Procedural Query**

How do I recruit a new employee?

Route to:

Procedural Pipeline  
---

# **Current Status**

## **Completed**

### **Ingestion**

* Multi-format support  
* Semantic chunking  
* Parent-child architecture

### **Conversational Pipeline**

* Fully operational  
* Citation aware  
* Anti-hallucination

### **Procedural Pipeline**

* Fully operational  
* Structured workflow extraction

### **Orchestration**

* Intent-based routing

### **Retrieval**

* Nemotron reranking  
* Parent recovery

### **Knowledge Storage**

* PostgreSQL  
* Qdrant

---

# **Technology Stack**

## **LLMs**

* Gemini 2.5 Flash  
* Nemotron Models

## 

## **Vector Database**

* Qdrant

## **Relational Database**

* PostgreSQL

## **Backend**

* Python

## **Containerization**

* Docker  
* Docker Compose

## **Orchestration (Future)**

* LangGraph

## **Workflow Automation (Future)**

* n8n

---

# **Future Vision (Agentic Shift)**

The next phase transforms Company Brain into an execution engine.

---

# 

# **Objective**

Move from:

Knowledge Retrieval

to

Knowledge \+ Action  
---

# **Automation Framework**

Future development will be implemented inside:

src/automations/  
---

# **Specialized Automation Packs**

The platform will support domain-specific automation packs.

Examples:

* Recruitment  
* Onboarding  
* IT Support  
* Compliance  
* Operations

---

# **Automation Pack 01 — Recruitment**

The first implementation target.

---

---

## **Supervisor Agent**

Responsibilities:

* Workflow orchestration  
* Procedure interpretation  
* Human approval management  
* Agent delegation

---

## **Job Posting Agent**

Responsibilities:

* Publish vacancies  
* Trigger n8n workflows  
* Coordinate hiring platforms

---

## **ATS Screening Agent**

Responsibilities:

* Resume ingestion  
* Candidate filtering  
* Criteria matching

---

## **Assessment Dispatch Agent**

Responsibilities:

* Assessment distribution  
* Candidate communication

---

## **Interview Invitation Agent**

Responsibilities:

* Schedule interview invitations  
* Notify shortlisted candidates

---

# **Human-in-the-Loop Design**

A core design principle.

The system is intentionally bounded.

No action is executed without explicit human approval.

Example:

Agent proposes action

↓

Human reviews

↓

Human approves

↓

Action executes

This maintains organizational control and auditability.

---

# **Graceful Degradation**

The system is designed to handle unsupported tasks safely.

If an agent encounters a step requiring an unavailable capability:

Notify User

↓

Request Manual Completion

↓

Wait For Approval

↓

Continue Workflow

Instead of failing, the workflow remains operational.

---

# **Shared Operational Memory**

Future agents will share a centralized configuration layer.

Examples:

* Assessment links  
* Internal URLs  
* Department configurations  
* Workflow settings

This prevents hallucinated resources and broken references.

---

# **LangGraph \+ n8n Integration**

The future architecture combines:

### **LangGraph**

For:

* Agent orchestration  
* State management  
* Non-deterministic reasoning

### **n8n**

For:

* Deterministic execution  
* API integrations  
* Workflow automation

This separation ensures reliability while preserving flexibility.

---

# **Long-Term Vision**

Company Brain aims to become an enterprise intelligence layer capable of:

* Understanding organizational knowledge  
* Extracting procedural workflows  
* Assisting employees  
* Coordinating business processes  
* Executing approved actions  
* Operating as a trusted organizational co-pilot

---

# **Disclaimer**

This project is under active development.

The current release represents the completion of the V3 Knowledge Architecture.

The Agentic Automation Layer is the next major milestone and will be developed incrementally through future releases and commits.

## **About the Author**

Muhammad Abdullah Iftikhar is a Computer Science undergraduate at PIEAS and an AI Engineer Intern focused on building practical enterprise AI systems.

His interests lie at the intersection of knowledge retrieval, workflow intelligence, agent orchestration, and business process automation. Company Brain represents his ongoing effort to explore how organizations can transform unstructured knowledge into reliable, actionable intelligence while maintaining strong human oversight.

The project serves as both a research and engineering platform for experimenting with advanced retrieval architectures, procedural knowledge extraction, multi-agent systems, and human-in-the-loop automation.