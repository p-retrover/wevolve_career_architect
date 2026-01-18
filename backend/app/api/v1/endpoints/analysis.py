from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import GapAnalysisRequest, GapAnalysisResponse
from app.services.engine import SkillEngine

router = APIRouter()

@router.post("/gap", response_model=GapAnalysisResponse)
def analyze_skill_gap(request: GapAnalysisRequest, db: Session = Depends(get_db)):
    """
    Problem 5: Skills Gap Analysis Engine.
    Identifies missing skills and generates a phased learning roadmap based on prerequisites.
    """
    
    candidate_skills = request.candidate.skills
    target_skills = request.target_role.required_skills
    
    # Run the Engine Logic
    # We pass 'db' because the engine needs to look up SkillTaxonomy rules
    analysis_result = SkillEngine.generate_roadmap(
        candidate_skills, 
        target_skills, 
        db
    )
    
    return analysis_result

@router.post("/analyze-job/{job_id}")
def analyze_specific_job(job_id: str, candidate_id: int, db: Session = Depends(get_db)):
    # 1. Get Candidate
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    # 2. Get Job
    job = db.query(Job).filter(Job.job_id == job_id).first()
    
    if not candidate or not job:
        raise HTTPException(status_code=404, detail="Candidate or Job not found")

    # 3. Generate Analysis
    analysis = SkillEngine.generate_roadmap(
        candidate_skills=candidate.skills,
        target_skills=job.required_skills,
        db=db
    )
    
    return analysis