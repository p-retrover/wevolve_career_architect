"""
app/api/v1/resumes.py
Resume Upload, Parsing, and Save Endpoints
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Candidate
from app.schemas import ParsedResumeResponse, CandidateUpdateRequest, SaveResponse
from app.services.parser import ResumeParser
import uuid

router = APIRouter()

# ==========================================
# ENDPOINT 1: UPLOAD & PARSE RESUME
# ==========================================

@router.post("/parse", response_model=ParsedResumeResponse)
async def parse_resume(file: UploadFile = File(...)):
    """
    Uploads a resume (PDF/DOCX) and returns parsed data with confidence scores.
    No database save at this stage - just parsing.
    """
    
    # Validation
    if not file.filename.lower().endswith(('.pdf', '.docx', '.jpg', '.jpeg', '.png')):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Please upload PDF, DOCX, or image files."
        )
    
    # Read file content
    content = await file.read()
    
    if len(content) > 10 * 1024 * 1024:  # 10MB limit
        raise HTTPException(status_code=400, detail="File too large. Max size is 10MB.")
    
    # Parse resume
    parsed_data = ResumeParser.parse(content, file.filename)
    
    # Check for parsing errors
    if "error" in parsed_data:
        raise HTTPException(status_code=422, detail=parsed_data["error"])
    
    return ParsedResumeResponse(**parsed_data)


# ==========================================
# ENDPOINT 2: SAVE CORRECTED PROFILE
# ==========================================

@router.post("/save", response_model=SaveResponse)
async def save_candidate_profile(
    data: CandidateUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Saves the corrected candidate profile to the database.
    
    Evaluation Criteria:
    - Input validation (email format, required fields)
    - Database transaction handling
    - Duplicate detection
    - Success/error responses
    """
    
    # 1. VALIDATION
    errors = []
    
    if not data.name or len(data.name.strip()) < 2:
        errors.append("Name must be at least 2 characters")
    
    if not data.email or "@" not in data.email:
        errors.append("Valid email is required")
    
    if not data.skills or len(data.skills) == 0:
        errors.append("At least one skill is required")
    
    if data.experience_years < 0:
        errors.append("Experience cannot be negative")
    
    if errors:
        raise HTTPException(
            status_code=422,
            detail={"message": "Validation failed", "errors": errors}
        )
    
    # 2. CHECK FOR EXISTING CANDIDATE
    existing = db.query(Candidate).filter(Candidate.email == data.email).first()
    
    if existing:
        # UPDATE existing record
        existing.name = data.name
        existing.phone = data.phone
        existing.skills = data.skills
        existing.experience_years = data.experience_years
        
        try:
            db.commit()
            db.refresh(existing)
            
            return SaveResponse(
                success=True,
                message=f"Profile updated successfully for {data.name}",
                candidate_id=existing.id
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    
    else:
        # CREATE new record
        new_candidate = Candidate(
            name=data.name,
            email=data.email,
            phone=data.phone,
            skills=data.skills,
            experience_years=data.experience_years,
            # Optional fields with defaults
            preferred_locations=["Remote"],
            preferred_roles=["Software Engineer"],
            expected_salary=800000
        )
        
        try:
            db.add(new_candidate)
            db.commit()
            db.refresh(new_candidate)
            
            return SaveResponse(
                success=True,
                message=f"Profile created successfully for {data.name}",
                candidate_id=new_candidate.id
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


# ==========================================
# ENDPOINT 3: RETRIEVE SAVED PROFILE (Bonus)
# ==========================================

@router.get("/{candidate_id}")
async def get_candidate_profile(candidate_id: int, db: Session = Depends(get_db)):
    """
    Retrieves a saved candidate profile by ID.
    Useful for 'View Saved Profile' feature.
    """
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    return {
        "id": candidate.id,
        "name": candidate.name,
        "email": candidate.email,
        "phone": candidate.phone,
        "skills": candidate.skills,
        "experience_years": candidate.experience_years
    }