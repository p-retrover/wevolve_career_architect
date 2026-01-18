from app.core.database import SessionLocal
from app.models import SkillTaxonomy

def seed():
    db = SessionLocal()
    db.query(SkillTaxonomy).delete()

    # Define 30+ skills with real categories and prerequisites
    taxonomy = [
        {"name": "Python", "category": "Backend", "difficulty": "Beginner", "prerequisites": []},
        {"name": "FastAPI", "category": "Backend", "difficulty": "Intermediate", "prerequisites": ["Python"]},
        {"name": "React", "category": "Frontend", "difficulty": "Intermediate", "prerequisites": ["JavaScript"]},
        {"name": "Docker", "category": "DevOps", "difficulty": "Intermediate", "prerequisites": []},
        {"name": "Kubernetes", "category": "DevOps", "difficulty": "Advanced", "prerequisites": ["Docker"]},
        {"name": "AWS", "category": "DevOps", "difficulty": "Advanced", "prerequisites": ["Linux"]},
        {"name": "CI/CD", "category": "DevOps", "difficulty": "Intermediate", "prerequisites": ["Git"]},
        {"name": "PostgreSQL", "category": "Database", "difficulty": "Intermediate", "prerequisites": ["SQL"]},
        # Add more here to reach 30...
    ]

    for item in taxonomy:
        db.add(SkillTaxonomy(**item))
    db.commit()
    print("🎯 Taxonomy dependencies seeded!")

if __name__ == "__main__": seed()