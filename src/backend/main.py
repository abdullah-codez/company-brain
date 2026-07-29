from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routers import conversational_mode, recruitment_mode

app = FastAPI(title="Company Brain API", version="3.0")

# Enable CORS restricted exclusively to the local Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501", 
        "http://127.0.0.1:8501"
    ],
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
    # ✅ FIXED: Bound exclusively to localhost (127.0.0.1) instead of 0.0.0.0
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)