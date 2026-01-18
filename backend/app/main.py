from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine, Base
from app.api.v1.api import api_router  # <--- This connects your new endpoints

# 1. Initialize the Application
app = FastAPI(
    title="Wevolve Career Architect",
    description="Unified API for Job Matching (PS1), Resume Parsing (PS2), and Gap Analysis (PS5).",
    version="1.0.0"
)

# 2. CORS Configuration (Critical for React)
# Allows your frontend (running on localhost:5173 or 3000) to talk to this backend
origins = [
    "http://localhost:3000",
    "http://localhost:5173",  # Vite default
    "http://localhost:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],
)

# 3. Database Initialization
# This automatically creates the tables (jobs, candidates, etc.) 
# if they don't exist when the server starts.
Base.metadata.create_all(bind=engine)

# 4. Register Routes
# All endpoints in matching.py and analysis.py will now be available under /api/v1
app.include_router(api_router, prefix="/api/v1")

# 5. Health Check Endpoint
@app.get("/")
def read_root():
    return {
        "status": "online",
        "message": "Wevolve AI Career Architect is running 🚀",
        "docs_url": "http://127.0.0.1:8000/docs"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "database": "connected"}