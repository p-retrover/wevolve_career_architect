import csv
import sys
import os
import re

# --- SETUP PATHS ---
backend_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_path)

from app.core.database import SessionLocal, engine, Base
from app.models import Job, SkillTaxonomy

# --- CONFIG ---
IMPORT_LIMIT = 2000 

# Master list for extraction (The Engine uses these to scan the description text)
SKILL_KEYWORDS = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "Angular", "Vue", "Node.js", 
    "FastAPI", "Flask", "Django", "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", 
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "CI/CD", "Git", "Jenkins", 
    "Terraform", "Ansible", "Linux", "System Design", "Microservices", "REST API",
    "GraphQL", "Machine Learning", "Data Analysis", "C++", "C#", "Spring Boot",
    "Tailwind", "Redux", "Kafka", "Elasticsearch", "Selenium", "PyTest"
]

def extract_skills_from_text(text):
    """
    Scans the description text for known tech keywords.
    """
    if not text: return []
    found = []
    text_lower = text.lower()
    for skill in SKILL_KEYWORDS:
        # Uses word boundaries to avoid matching 'Go' in 'Google'
        pattern = rf'\b{re.escape(skill.lower())}\b'
        if re.search(pattern, text_lower):
            found.append(skill)
    return list(set(found))

def clean_salary(min_sal, max_sal, period):
    try:
        if not min_sal and not max_sal: return None
        mn = float(min_sal) if min_sal else 0.0
        mx = float(max_sal) if max_sal else mn
        if period and "HOUR" in str(period).upper():
            mn, mx = mn * 2080, mx * 2080
        elif period and "MONTH" in str(period).upper():
            mn, mx = mn * 12, mx * 12
        return [mn, mx]
    except: return None

def load_data():
    print("☢️  Wiping old database tables...")
    Base.metadata.drop_all(bind=engine)
    print("🛠️  Creating fresh tables...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    csv_file_path = os.path.join(backend_path, "jobs.csv")
    
    if not os.path.exists(csv_file_path):
        print(f"❌ Error: 'jobs.csv' not found!")
        return

    print(f"🚀 Starting Import (Extracting REAL skills from text)...")
    count = 0
    
    with open(csv_file_path, encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if count >= IMPORT_LIMIT: break
                
            try:
                raw_id = row.get('job_id')
                title = row.get('title')
                company = row.get('company_name')
                desc = row.get('description', '')
                location = row.get('location', 'Remote')
                
                real_salary = clean_salary(row.get('min_salary'), row.get('max_salary'), row.get('pay_period'))
                
                # --- CRITICAL CHANGE: EXTRACT REAL SKILLS ---
                # We scan the actual LinkedIn description for the keywords listed above
                real_skills = extract_skills_from_text(desc)
                
                # Fallback if no specific keywords are found
                if not real_skills:
                    real_skills = ["Problem Solving", "Communication"]

                if title and company:
                    job = Job(
                        job_id=str(raw_id),
                        title=title,
                        company=company,
                        location=location,
                        description=desc[:1000], 
                        required_skills=real_skills, # These are now real requirements
                        salary_range=real_salary,
                        experience_required=row.get('formatted_experience_level', 'Entry level')
                    )
                    db.add(job)
                    count += 1
                    if count % 100 == 0:
                        print(f"   Imported {count} jobs...")
                        db.commit()
                
            except Exception: continue

    db.commit()
    db.close()
    print(f"✅ Success! {count} jobs with extracted skills are ready.")

if __name__ == "__main__":
    load_data()