from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routers import conversational_mode, recruitment_mode

app = FastAPI(title="Company Brain API", version="3.0")

# Enable CORS for Streamlit / external frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the routers with updated file references
app.include_router(conversational_mode.router, prefix="/api/v1/chat", tags=["Conversational"])
app.include_router(recruitment_mode.router, prefix="/api/v1/recruitment", tags=["Recruitment Automations"])

if __name__ == "__main__":
    import uvicorn
    # Execute from 'src/' directory using: python -m backend.main
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)