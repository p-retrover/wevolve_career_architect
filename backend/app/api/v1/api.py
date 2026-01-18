
from fastapi import APIRouter
from app.api.v1.endpoints import matching, analysis, parser, jobs, resumes
# ...
api_router = APIRouter()

# Register the endpoints
api_router.include_router(matching.router, prefix="/jobs", tags=["Job Matching"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["Gap Analysis"])
api_router.include_router(parser.router, prefix="/resumes", tags=["Resume Parser"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["Resumes"])