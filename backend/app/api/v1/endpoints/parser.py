"""
Parser & Resume Management Endpoint
File: backend/app/api/v1/endpoints/parser.py
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from app.services.parser import ResumeParser
from app.schemas import ParsedResumeResponse
from app.core.database import get_db
from app.models import Candidate

router = APIRouter()
# Allowed file extensions and MIME types
ALLOWED_EXTENSIONS = {'.pdf', '.jpg', '.jpeg', '.png', '.docx'}
ALLOWED_MIME_TYPES = {
    'application/pdf', 
    'image/jpeg', 
    'image/png',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document' # <--- DOCX MIME TYPE
}

# --- NEW SCHEMA FOR MANUAL SAVE ---
class ProfileSaveRequest(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    skills: List[str]
    experience_years: float
    education: Optional[Dict[str, Any]] = None

# --- ENDPOINTS ---

@router.post("/parse", response_model=ParsedResumeResponse)
async def parse_resume(file: UploadFile = File(...)):
    """
    Problem 2: Parse resume (PDF or Image) and extract structured data
    """
    # 1. Validate Filename
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    filename = file.filename.lower()
    if not any(filename.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(status_code=400, detail="Only PDF, JPG, and PNG files supported")
    
    # 2. Validate MIME Type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid content type: {file.content_type}")
    
    # 3. Read File
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")
    
    # 4. Validate Size (Max 10MB)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Max 10MB")
    
    # 5. Parse
    try:
        parsed_data = ResumeParser.parse(content, file.filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error parsing: {str(e)}")
    
    # 6. Check for Errors
    if "error" in parsed_data:
        if parsed_data.get("confidence_scores", {}).get("overall", 0) == 0:
             raise HTTPException(status_code=422, detail=parsed_data["error"])
    
    return parsed_data


@router.post("/parse-and-save")
async def parse_and_save_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Parse resume AND save to database in one step.
    """
    # Reuse the parse logic (calling the function above internally is tricky with async, 
    # so we repeat the validation/parsing steps briefly or extract them. 
    # For safety, I'll repeat the core parse call to ensure it works standalone)
    
    # 1. Basic Validation
    filename = file.filename.lower() if file.filename else ""
    if not any(filename.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(status_code=400, detail="Only PDF, JPG, and PNG files supported")
    
    content = await file.read()
    parsed_data = ResumeParser.parse(content, file.filename or "resume.pdf")
    
    if "error" in parsed_data and parsed_data.get("confidence_scores", {}).get("overall", 0) == 0:
        raise HTTPException(status_code=422, detail=parsed_data["error"])
    
    # 2. Save to DB using Helper
    candidate = _save_candidate_to_db(db, parsed_data)
    
    return {
        "message": "Resume parsed and saved",
        "candidate_id": candidate.id,
        "parsed_data": parsed_data,
        "next_steps": {
            "get_job_matches": f"/api/v1/jobs/match (use candidate_id: {candidate.id})"
        }
    }


# --- NEW ENDPOINT: THE FIX FOR 404 ---
@router.post("/save")
def save_manual_profile(
    data: ProfileSaveRequest, 
    db: Session = Depends(get_db)
):
    """
    Saves the EDITED profile data from the Frontend form.
    """
    # Convert Pydantic model to dict
    candidate_data = data.dict()
    
    # Use the same helper function to save/update
    candidate = _save_candidate_to_db(db, candidate_data)
    
    return {
        "message": "Profile saved successfully",
        "candidate_id": candidate.id,
        "status": "success"
    }


# --- HELPER FUNCTION (Prevents Code Duplication) ---
def _save_candidate_to_db(db: Session, data: dict) -> Candidate:
    """
    Internal logic to Create or Update a candidate by Email.
    """
    email = data.get("email")
    
    # 1. Try to find existing candidate
    existing_candidate = None
    if email:
        existing_candidate = db.query(Candidate).filter(Candidate.email == email).first()
    
    if existing_candidate:
        # UPDATE
        candidate = existing_candidate
        candidate.name = data["name"]
        candidate.phone = data.get("phone")
        candidate.skills = data["skills"]
        candidate.experience_years = data["experience_years"]
        
        # Update education only if it exists in data
        if data.get("education"):
            candidate.education = data["education"]
            
        # Update raw text only if it exists (from parser)
        if data.get("raw_text"):
            candidate.raw_resume_text = data["raw_text"]
            
        # Update confidence only if it exists
        if data.get("confidence_scores"):
            candidate.parsing_confidence = data["confidence_scores"].get("overall", 0.0)
            
    else:
        # CREATE NEW
        candidate = Candidate(
            name=data["name"],
            email=data["email"],
            phone=data.get("phone"),
            skills=data["skills"],
            experience_years=data["experience_years"],
            education=data.get("education", {}),
            parsing_confidence=data.get("confidence_scores", {}).get("overall", 0.0),
            raw_resume_text=data.get("raw_text", ""),
            # Set defaults
            preferred_locations=["Bangalore", "Mumbai"],
            expected_salary=800000
        )
        db.add(candidate)
    
    db.commit()
    db.refresh(candidate)
    return candidate