import sys
import os

# --- PATH FIX ---
# This ensures python can find the 'app' module
backend_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_path)
# ----------------

from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine, Base
from app.models import Job, TargetRole, SkillTaxonomy

# Create tables
Base.metadata.create_all(bind=engine)

def seed_data():
    db = SessionLocal()
    try:
        # 1. Seed Taxonomy (The Rules)
        # Requirement: "Dependency-based ordering" for Problem 5
        skills = [
            {"name": "Python", "category": "Backend", "difficulty": "Beginner", "prerequisites": [], "learning_time_weeks": 4},
            {"name": "FastAPI", "category": "Backend", "difficulty": "Intermediate", "prerequisites": ["Python"], "learning_time_weeks": 2},
            {"name": "SQL", "category": "Database", "difficulty": "Beginner", "prerequisites": [], "learning_time_weeks": 2},
            {"name": "PostgreSQL", "category": "Database", "difficulty": "Intermediate", "prerequisites": ["SQL"], "learning_time_weeks": 3},
            {"name": "System Design", "category": "Backend", "difficulty": "Advanced", "prerequisites": ["FastAPI", "PostgreSQL"], "learning_time_weeks": 6},
            {"name": "JavaScript", "category": "Frontend", "difficulty": "Beginner", "prerequisites": [], "learning_time_weeks": 4},
            {"name": "React", "category": "Frontend", "difficulty": "Intermediate", "prerequisites": ["JavaScript"], "learning_time_weeks": 3},
        ]
        
        for s in skills:
            if not db.query(SkillTaxonomy).filter_by(name=s["name"]).first():
                db.add(SkillTaxonomy(**s))

        # 2. Seed Jobs (The Inventory)
        # Requirement: Different salaries/locations to test Weighting for Problem 1
        jobs = [
            {
                "job_id": "J001", "title": "Backend Developer", "company": "TechCorp",
                "required_skills": ["Python", "FastAPI", "PostgreSQL"],
                "location": "Bangalore", "salary_range": [600000, 1000000], "experience_required": "0-2 years", "description": "Backend Role"
            },
            {
                "job_id": "J002", "title": "Senior Data Engineer", "company": "DataGiant",
                "required_skills": ["Python", "Spark", "Hadoop"],
                "location": "Remote", "salary_range": [2000000, 3000000], "experience_required": "3-5 years", "description": "Data Role"
            }
        ]
        
        for j in jobs:
            if not db.query(Job).filter_by(job_id=j["job_id"]).first():
                db.add(Job(**j))

        db.commit()
        print("✅ Database successfully seeded!")
    except Exception as e:
        print(f"❌ Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()