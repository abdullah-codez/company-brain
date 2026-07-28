import sys
import os
import json
import requests

# Dynamically add project root to path so we can import from procedural_pipeline
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
if project_root not in sys.path:
    sys.path.append(project_root)

# ---> NEW: Define the absolute path to config.json here <---
CONFIG_PATH = os.path.join(current_dir, "config.json")

# Import the live RAG pipeline
from procedural_pipeline.proc_retrieval import procedural_rag_pipeline

KNOWN_TOOLS = ["n8n_discord", "n8n_email", "n8n_custom_email"]

def fetch_procedure_tool(query: str) -> dict:
    """Fetches the actual procedure from the Qdrant vector database."""
    print(f"\n[Tool] 🔍 Fetching procedure for: '{query}'...")
    
    # Execute the live retrieval pipeline
    retrieved_json = procedural_rag_pipeline(query)
    
    if not retrieved_json:
        print("[Tool] ⚠️ Warning: Vector DB returned no results.")
        return {}
        
    return retrieved_json

def trigger_n8n_job_post(payload: dict) -> str:
    """Fires the webhook to your local n8n instance."""
    # ---> NEW: Use absolute path <---
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)
    
    webhook_url = config.get("n8n_job_posting_webhook")
    print(f"\n[Tool] 🚀 Firing n8n Webhook: {webhook_url}")
    
    try:
        response = requests.post(webhook_url, json=payload)
        response.raise_for_status()
        return "Success"
    except Exception as e:
        return f"Failed: {str(e)}"
    
def trigger_n8n_assessment_email(payload: dict) -> str:
    """Fires the webhook to dispatch assessment emails via n8n."""
    # ---> NEW: Use absolute path <---
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)
    
    webhook_url = config.get("n8n_assessment_webhook")
    print(f"\n[Tool] 🚀 Firing Assessment Webhook: {webhook_url}")
    
    try:
        response = requests.post(webhook_url, json=payload)
        response.raise_for_status()
        return "Success"
    except Exception as e:
        return f"Failed: {str(e)}"
    
def trigger_n8n_custom_email(payload: dict) -> str:
    """Fires the webhook to dispatch custom final invitations via n8n."""
    # ---> NEW: Use absolute path <---
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)
    
    webhook_url = config.get("n8n_custom_email_webhook")
    print(f"\n[Tool] 🚀 Firing Custom Email Webhook: {webhook_url}")
    
    try:
        response = requests.post(webhook_url, json=payload)
        response.raise_for_status()
        return "Success"
    except Exception as e:
        return f"Failed: {str(e)}"