from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, EmailStr, field_validator

# --- SHARED BASES ---

class JobBase(BaseModel):
    job_id: str
    title: str
    company: str
    location: str
    required_skills: List[str] = []
    # UPDATED: Changed to List[float] to handle decimals (e.g. 20.0)
    salary_range: Optional[List[float]] = None 
    experience_required: Optional[str] = "Not Specified"
    description: Optional[str] = None # Added Description

    class Config:
        from_attributes = True

class Job(JobBase):
    id: int # Internal DB ID (optional in API usually, but kept for consistency)

# --- MATCHING ENGINE MODELS ---

class CandidateProfile(BaseModel):
    skills: List[str] = Field(..., example=["Python", "FastAPI"])
    experience_years: float = Field(..., example=1.5)
    preferred_locations: List[str] = Field(..., example=["Bangalore"])
    preferred_roles: List[str] = Field(..., example=["Backend Developer"])
    expected_salary: int = Field(..., example=800000)
    education: Dict[str, Any] = Field(..., example={"degree": "B.Tech"})

class MatchScoreBreakdown(BaseModel):
    skill_match: float
    location_match: float
    salary_match: float
    experience_match: float
    role_match: float

class JobMatchResult(BaseModel):
    job_id: str
    match_score: float
    breakdown: MatchScoreBreakdown
    missing_skills: List[str]
    recommendation_reason: str

    # --- DISPLAY FIELDS ---
    title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[List[float]] = None # Updated to float
    description: Optional[str] = None # The Real Description!
    already_applied: Optional[bool] = False 

class MatchRequest(BaseModel):
    candidate: CandidateProfile
    jobs: Optional[List[JobBase]] = None
    candidate_id: Optional[int] = None
    filters: Optional[Dict[str, Any]] = None

class MatchResponse(BaseModel):
    matches: List[JobMatchResult]

# --- GAP ANALYSIS & PARSER SCHEMAS (Keep these exactly as they were) ---

class TargetRoleInput(BaseModel):
    title: str
    required_skills: List[str]
    typical_experience: str

class GapAnalysisRequest(BaseModel):
    candidate: CandidateProfile 
    target_role: TargetRoleInput

class LearningPhase(BaseModel):
    phase: int
    duration_months: int
    focus: str
    skills_to_learn: List[str]
    priority: str
    reasoning: str

class GapAnalysisResponse(BaseModel):
    matching_skills: List[str]
    missing_skills: List[str]
    skill_gap_percentage: float
    readiness_score: float
    estimated_learning_time_months: int
    learning_roadmap: List[LearningPhase]

class EducationInfo(BaseModel):
    degree: str
    field: str

class ConfidenceScores(BaseModel):
    email: float
    phone: float
    name: float
    skills: float
    overall: float

class ParsingMetadata(BaseModel):
    total_text_length: int
    skills_found: int
    contact_info_found: bool

class ParsedResumeResponse(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: List[str] = []
    experience_years: float = 1.0
    education: EducationInfo
    confidence_scores: ConfidenceScores
    raw_text: str
    parsing_metadata: ParsingMetadata
    error: Optional[str] = None

class CandidateUpdateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(..., description="Valid email address")
    phone: str = Field(..., min_length=10, max_length=15)
    skills: List[str] = Field(..., min_length=1, description="At least one skill required")
    experience_years: float = Field(..., ge=0, le=50, description="Must be between 0 and 50")
    education: Optional[Dict[str, str]] = None
    
    @field_validator('skills')
    @classmethod
    def validate_skills(cls, v):
        cleaned = [s.strip() for s in v if s.strip()]
        if not cleaned:
            raise ValueError("At least one valid skill is required")
        return list(set(cleaned))
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()

class SaveResponse(BaseModel):
    success: bool
    message: str
    candidate_id: int