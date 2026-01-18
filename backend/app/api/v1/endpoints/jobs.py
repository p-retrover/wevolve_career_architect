from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import get_db
from app.models import Job, Candidate

router = APIRouter()

# Schema for the application request
class ApplicationRequest(BaseModel):
    candidate_id: int
    job_id: str

@router.post("/apply")
async def apply_to_job(request: ApplicationRequest, db: Session = Depends(get_db)):
    """
    Simulates a job application. 
    In a real app, this would send an email or save to an 'Applications' table.
    """
    # 1. Verify Job exists
    job = db.query(Job).filter(Job.job_id == request.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # 2. Verify Candidate exists
    candidate = db.query(Candidate).filter(Candidate.id == request.candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    return {
        "status": "success",
        "message": f"Application successfully submitted to {job.company} for {job.title}!",
        "company": job.company,
        "job_title": job.title
    }