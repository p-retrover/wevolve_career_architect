from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models import Job
from app.schemas import MatchRequest, MatchResponse, JobBase
from app.services.engine import SkillEngine

router = APIRouter()

@router.post("/match", response_model=MatchResponse)
def match_jobs(request: MatchRequest, db: Session = Depends(get_db)):
    # 1. Fetch Jobs
    if request.jobs:
        jobs_to_process = [j.dict() for j in request.jobs]
    else:
        db_jobs = db.query(Job).all()
        # Convert SQLAlchemy models to dicts
        jobs_to_process = [
            {
                "job_id": j.job_id,
                "title": j.title,
                "company": j.company,
                "location": j.location,
                "required_skills": j.required_skills,
                "salary_range": j.salary_range,
                "experience_required": j.experience_required,
                "description": j.description 
            }
            for j in db_jobs
        ]

    # 2. Run the Engine
    candidate_data = request.candidate.dict()
    scored_matches = []
    
    for job in jobs_to_process:
        score_result = SkillEngine.calculate_job_match(candidate_data, job)
        
        # 3. ENRICH DATA (Pass display fields to response)
        score_result["title"] = job.get("title")
        score_result["company"] = job.get("company")
        score_result["location"] = job.get("location")
        score_result["salary_range"] = job.get("salary_range")
        
        raw_desc = job.get("description", "") or ""
        score_result["description"] = raw_desc[:300] + "..." if len(raw_desc) > 300 else raw_desc
        
        # Default to False since we aren't using the Application table yet
        score_result["already_applied"] = False
        
        scored_matches.append(score_result)
        
    # 4. Sort
    scored_matches.sort(key=lambda x: x["match_score"], reverse=True)
    
    return {"matches": scored_matches}

@router.get("/", response_model=List[JobBase])
def get_all_jobs(db: Session = Depends(get_db)):
    """
    Utility endpoint to fetch all available jobs from the database.
    Useful for populating the frontend with jobs to match against.
    """
    jobs = db.query(Job).all()
    return jobs