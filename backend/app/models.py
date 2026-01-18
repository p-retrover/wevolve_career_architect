from sqlalchemy import Column, Integer, String, Float, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Candidate(Base):
    __tablename__ = "candidates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    phone = Column(String)
    
    skills = Column(JSON, default=list) 
    experience_years = Column(Float)
    preferred_locations = Column(JSON, default=list)
    preferred_roles = Column(JSON, default=list)
    expected_salary = Column(Integer)
    
    education = Column(JSON, default=dict)
    parsing_confidence = Column(Float, default=0.0)
    raw_resume_text = Column(Text)

class Job(Base):
    __tablename__ = "jobs"
    
    # We use String for job_id to accommodate the raw CSV ID "921716" directly
    job_id = Column(String, primary_key=True, index=True)
    
    title = Column(String, index=True)
    company = Column(String, index=True)
    location = Column(String, index=True)
    
    # Text is crucial for the long descriptions in your CSV
    description = Column(Text)
    
    required_skills = Column(JSON)  
    salary_range = Column(JSON) # We will store this as [min, max] floats
    experience_required = Column(String)
    
    posted_at = Column(DateTime(timezone=True), server_default=func.now())

# ... (Keep TargetRole and SkillTaxonomy classes if you have them, they are fine)
class TargetRole(Base):
    __tablename__ = "target_roles"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, unique=True, index=True)
    required_skills = Column(JSON)
    typical_experience = Column(String)

class SkillTaxonomy(Base):
    __tablename__ = "skill_taxonomy"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    category = Column(String)  # e.g., "DevOps", "Frontend"
    difficulty = Column(String) # "Beginner", "Intermediate", "Advanced"
    prerequisites = Column(JSON, default=list) # e.g., ["Docker"] for Kubernetes
    learning_time_weeks = Column(Integer, default=4)