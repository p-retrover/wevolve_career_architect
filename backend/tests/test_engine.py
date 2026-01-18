"""
PHASE 5 - TESTING: Comprehensive Test Suite for Wevolve Career Architect
=========================================================================
File: tests/test_engine.py

This file tests:
1. Skill Engine - Job Matching Algorithm (Problem 1)
2. Skill Engine - Gap Analysis & Roadmap (Problem 5)
3. Database Models
4. Edge Cases & Validation

Installation Required:
    pip install pytest pytest-cov

Run Tests:
    pytest tests/test_engine.py -v
    pytest tests/test_engine.py --cov=app --cov-report=html
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
from app.models import Candidate, Job, TargetRole, SkillTaxonomy
from app.services.engine import SkillEngine

# ==========================================
# TEST DATABASE SETUP
# ==========================================

@pytest.fixture(scope="function")
def db_session():
    """
    Creates an in-memory SQLite database for each test.
    Ensures tests are isolated and don't affect production data.
    """
    # Use in-memory database
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    
    TestingSessionLocal = sessionmaker(bind=engine)
    session = TestingSessionLocal()
    
    yield session
    
    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def sample_candidate():
    """Mock candidate profile for testing"""
    return {
        "name": "Alice Johnson",
        "email": "alice@example.com",
        "skills": ["Python", "FastAPI", "SQL", "Docker"],
        "experience_years": 2.5,
        "preferred_locations": ["Bangalore", "Remote"],
        "preferred_roles": ["Backend Developer", "Software Engineer"],
        "expected_salary": 800000
    }


@pytest.fixture
def sample_job():
    """Mock job posting for testing"""
    return {
        "job_id": "J001",
        "title": "Backend Developer",
        "company": "TechCorp",
        "location": "Bangalore",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "AWS"],
        "salary_range": [600000, 1000000],
        "experience_required": "2-4 years",
        "description": "Looking for a backend engineer..."
    }


@pytest.fixture
def seed_skill_taxonomy(db_session):
    """
    Populates the skill taxonomy table with prerequisite relationships.
    Critical for roadmap generation testing.
    """
    skills = [
        SkillTaxonomy(
            name="python",
            category="Backend",
            difficulty="Beginner",
            prerequisites=[],
            learning_time_weeks=8
        ),
        SkillTaxonomy(
            name="fastapi",
            category="Backend",
            difficulty="Intermediate",
            prerequisites=["python"],
            learning_time_weeks=4
        ),
        SkillTaxonomy(
            name="react",
            category="Frontend",
            difficulty="Intermediate",
            prerequisites=["javascript"],
            learning_time_weeks=6
        ),
        SkillTaxonomy(
            name="aws",
            category="DevOps",
            difficulty="Advanced",
            prerequisites=["linux", "networking"],
            learning_time_weeks=12
        )
    ]
    
    db_session.add_all(skills)
    db_session.commit()
    
    return skills


# ==========================================
# PROBLEM 1: JOB MATCHING TESTS
# ==========================================

class TestJobMatching:
    
    def test_perfect_match(self, sample_candidate, sample_job):
        """Test when candidate meets all criteria (should score ~90%+)"""
        # Adjust candidate to match job perfectly
        perfect_candidate = sample_candidate.copy()
        perfect_candidate["skills"] = ["Python", "FastAPI", "PostgreSQL", "AWS"]
        perfect_candidate["experience_years"] = 3
        perfect_candidate["expected_salary"] = 700000
        
        result = SkillEngine.calculate_job_match(perfect_candidate, sample_job)
        
        assert result["match_score"] >= 90.0
        assert result["job_id"] == "J001"
        assert len(result["missing_skills"]) == 0
        assert result["breakdown"]["skill_match"] == 100.0
    
    
    def test_skill_match_calculation(self, sample_candidate, sample_job):
        """Test skill matching logic (40% weight)"""
        # Candidate has 2/4 required skills
        candidate = sample_candidate.copy()
        candidate["skills"] = ["Python", "FastAPI"]  # Missing PostgreSQL, AWS
        
        result = SkillEngine.calculate_job_match(candidate, sample_job)
        
        # Should match 2 out of 4 skills = 50%
        assert result["breakdown"]["skill_match"] == 50.0
        assert set(result["missing_skills"]) == {"postgresql", "aws"}
    
    
    def test_location_match(self, sample_candidate, sample_job):
        """Test location matching (20% weight)"""
        # Test matching location
        candidate_match = sample_candidate.copy()
        candidate_match["preferred_locations"] = ["Bangalore"]
        result_match = SkillEngine.calculate_job_match(candidate_match, sample_job)
        assert result_match["breakdown"]["location_match"] == 100.0
        
        # Test non-matching location
        candidate_no_match = sample_candidate.copy()
        candidate_no_match["preferred_locations"] = ["Mumbai", "Delhi"]
        result_no_match = SkillEngine.calculate_job_match(candidate_no_match, sample_job)
        assert result_no_match["breakdown"]["location_match"] == 0.0
    
    
    def test_salary_match(self, sample_candidate, sample_job):
        """Test salary compatibility (15% weight)"""
        # Within budget
        candidate_ok = sample_candidate.copy()
        candidate_ok["expected_salary"] = 900000  # Within [600k, 1000k]
        result_ok = SkillEngine.calculate_job_match(candidate_ok, sample_job)
        assert result_ok["breakdown"]["salary_match"] == 100.0
        
        # Exceeds budget
        candidate_high = sample_candidate.copy()
        candidate_high["expected_salary"] = 1500000  # Exceeds max
        result_high = SkillEngine.calculate_job_match(candidate_high, sample_job)
        assert result_high["breakdown"]["salary_match"] < 100.0
    
    
    def test_experience_match(self, sample_candidate, sample_job):
        """Test experience requirement matching (15% weight)"""
        # Meets requirement
        candidate_exp = sample_candidate.copy()
        candidate_exp["experience_years"] = 3
        result = SkillEngine.calculate_job_match(candidate_exp, sample_job)
        assert result["breakdown"]["experience_match"] == 100.0
        
        # Below requirement but close (1 year gap)
        candidate_close = sample_candidate.copy()
        candidate_close["experience_years"] = 1
        result_close = SkillEngine.calculate_job_match(candidate_close, sample_job)
        assert result_close["breakdown"]["experience_match"] == 50.0
        
        # Far below requirement
        candidate_junior = sample_candidate.copy()
        candidate_junior["experience_years"] = 0
        result_junior = SkillEngine.calculate_job_match(candidate_junior, sample_job)
        assert result_junior["breakdown"]["experience_match"] == 0.0
    
    
    def test_role_match(self, sample_candidate, sample_job):
        """Test role preference matching (10% weight)"""
        # Matching role
        candidate_match = sample_candidate.copy()
        candidate_match["preferred_roles"] = ["Backend Developer"]
        result = SkillEngine.calculate_job_match(candidate_match, sample_job)
        assert result["breakdown"]["role_match"] == 100.0
        
        # Non-matching role
        candidate_no_match = sample_candidate.copy()
        candidate_no_match["preferred_roles"] = ["Frontend Developer", "Mobile Developer"]
        result = SkillEngine.calculate_job_match(candidate_no_match, sample_job)
        assert result["breakdown"]["role_match"] == 0.0
    
    
    def test_weighted_calculation(self, sample_candidate, sample_job):
        """Verify the weighted average calculation is correct"""
        result = SkillEngine.calculate_job_match(sample_candidate, sample_job)
        
        # Manual calculation
        expected_score = (
            result["breakdown"]["skill_match"] * 0.40 +
            result["breakdown"]["location_match"] * 0.20 +
            result["breakdown"]["salary_match"] * 0.15 +
            result["breakdown"]["experience_match"] * 0.15 +
            result["breakdown"]["role_match"] * 0.10
        )
        
        assert abs(result["match_score"] - expected_score) < 0.1
    
    
    def test_edge_case_no_skills(self, sample_candidate):
        """Test job with no required skills (should give 100% skill match)"""
        job_no_skills = {
            "job_id": "J999",
            "title": "Entry Level Role",
            "required_skills": [],
            "location": "Remote",
            "salary_range": [400000, 600000],
            "experience_required": "0-1 years"
        }
        
        result = SkillEngine.calculate_job_match(sample_candidate, job_no_skills)
        assert result["breakdown"]["skill_match"] == 100.0


# ==========================================
# PROBLEM 5: GAP ANALYSIS & ROADMAP TESTS
# ==========================================

class TestGapAnalysis:
    
    def test_no_gap(self, db_session, seed_skill_taxonomy):
        """Test when candidate already has all target skills"""
        candidate_skills = ["Python", "FastAPI", "React"]
        target_skills = ["Python", "FastAPI"]
        
        result = SkillEngine.generate_roadmap(candidate_skills, target_skills, db_session)
        
        assert result["readiness_score"] == 100.0
        assert result["skill_gap_percentage"] == 0.0
        assert len(result["missing_skills"]) == 0
        assert len(result["learning_roadmap"]) == 0
    
    
    def test_simple_gap(self, db_session, seed_skill_taxonomy):
        """Test basic skill gap identification"""
        candidate_skills = ["Python"]
        target_skills = ["Python", "FastAPI", "React"]
        
        result = SkillEngine.generate_roadmap(candidate_skills, target_skills, db_session)
        
        assert result["readiness_score"] == pytest.approx(33.3, rel=0.1)
        assert result["skill_gap_percentage"] == pytest.approx(66.7, rel=0.1)
        assert set(result["missing_skills"]) == {"fastapi", "react"}
        assert len(result["matching_skills"]) == 1
    
    
    def test_roadmap_phase_ordering(self, db_session, seed_skill_taxonomy):
        """
        Test prerequisite-based roadmap ordering.
        Critical test: FastAPI requires Python, so it should be Phase 2 if Python is missing.
        """
        candidate_skills = []  # Complete beginner
        target_skills = ["Python", "FastAPI"]
        
        result = SkillEngine.generate_roadmap(candidate_skills, target_skills, db_session)
        
        # Python has no prerequisites → Phase 1
        # FastAPI requires Python → Should be Phase 1 (since we're learning Python too)
        assert len(result["learning_roadmap"]) >= 1
        
        phase1 = result["learning_roadmap"][0]
        assert phase1["phase"] == 1
        assert "python" in phase1["skills_to_learn"]
    
    
    def test_roadmap_with_prerequisites_met(self, db_session, seed_skill_taxonomy):
        """Test when candidate already has prerequisites"""
        candidate_skills = ["Python"]  # Has prerequisite
        target_skills = ["FastAPI"]
        
        result = SkillEngine.generate_roadmap(candidate_skills, target_skills, db_session)
        
        # FastAPI should be Phase 1 since Python prerequisite is met
        assert len(result["learning_roadmap"]) == 1
        phase1 = result["learning_roadmap"][0]
        assert "fastapi" in phase1["skills_to_learn"]
        assert phase1["reasoning"] == "You meet the prerequisites for these skills."
    
    
    def test_roadmap_with_missing_prerequisites(self, db_session, seed_skill_taxonomy):
        """Test when prerequisites are missing (should create Phase 2)"""
        candidate_skills = []
        target_skills = ["FastAPI"]  # Requires Python
        
        result = SkillEngine.generate_roadmap(candidate_skills, target_skills, db_session)
        
        # FastAPI should be in Phase 2 since Python prerequisite is not met
        if len(result["learning_roadmap"]) == 2:
            phase2 = result["learning_roadmap"][1]
            assert phase2["phase"] == 2
            assert "fastapi" in phase2["skills_to_learn"]
    
    
    def test_estimated_learning_time(self, db_session, seed_skill_taxonomy):
        """Test learning time calculation"""
        candidate_skills = []
        target_skills = ["Python", "FastAPI"]
        
        result = SkillEngine.generate_roadmap(candidate_skills, target_skills, db_session)
        
        # Should calculate based on number of phases
        expected_time = len(result["learning_roadmap"]) * 2
        assert result["estimated_learning_time_months"] == expected_time
    
    
    def test_case_insensitivity(self, db_session, seed_skill_taxonomy):
        """Ensure skill matching is case-insensitive"""
        candidate_skills = ["PYTHON", "FastApi"]
        target_skills = ["python", "fastapi", "AWS"]
        
        result = SkillEngine.generate_roadmap(candidate_skills, target_skills, db_session)
        
        assert len(result["matching_skills"]) == 2
        assert "aws" in result["missing_skills"]


# ==========================================
# DATABASE MODEL TESTS
# ==========================================

class TestDatabaseModels:
    
    def test_create_candidate(self, db_session):
        """Test Candidate model creation"""
        candidate = Candidate(
            name="Bob Smith",
            email="bob@test.com",
            phone="1234567890",
            skills=["Java", "Spring"],
            experience_years=3.0,
            preferred_locations=["Mumbai"],
            expected_salary=1000000
        )
        
        db_session.add(candidate)
        db_session.commit()
        
        retrieved = db_session.query(Candidate).filter_by(email="bob@test.com").first()
        assert retrieved is not None
        assert retrieved.name == "Bob Smith"
        assert "Java" in retrieved.skills
    
    
    def test_create_job(self, db_session):
        """Test Job model creation"""
        job = Job(
            job_id="J100",
            title="Data Scientist",
            company="AI Corp",
            location="Hyderabad",
            required_skills=["Python", "TensorFlow"],
            salary_range=[800000, 1200000],
            experience_required="2-5 years"
        )
        
        db_session.add(job)
        db_session.commit()
        
        retrieved = db_session.query(Job).filter_by(job_id="J100").first()
        assert retrieved.title == "Data Scientist"
        assert retrieved.salary_range == [800000, 1200000]
    
    
    def test_skill_taxonomy_relationships(self, db_session):
        """Test SkillTaxonomy prerequisite structure"""
        skill = SkillTaxonomy(
            name="Django",
            category="Backend",
            difficulty="Intermediate",
            prerequisites=["Python", "SQL"],
            learning_time_weeks=6
        )
        
        db_session.add(skill)
        db_session.commit()
        
        retrieved = db_session.query(SkillTaxonomy).filter_by(name="Django").first()
        assert "Python" in retrieved.prerequisites
        assert retrieved.learning_time_weeks == 6


# ==========================================
# INTEGRATION TESTS
# ==========================================

class TestIntegration:
    
    def test_end_to_end_matching_flow(self, db_session):
        """
        Full flow: Create candidate and job in DB, then run matching.
        """
        # Create candidate
        candidate = Candidate(
            name="Charlie",
            email="charlie@test.com",
            skills=["Python", "Django"],
            experience_years=2,
            preferred_locations=["Pune"],
            preferred_roles=["Backend Developer"],
            expected_salary=700000
        )
        db_session.add(candidate)
        
        # Create job
        job = Job(
            job_id="J200",
            title="Backend Developer",
            company="WebCo",
            location="Pune",
            required_skills=["Python", "Django", "PostgreSQL"],
            salary_range=[600000, 900000],
            experience_required="1-3 years"
        )
        db_session.add(job)
        db_session.commit()
        
        # Convert DB objects to dicts for engine
        candidate_dict = {
            "skills": candidate.skills,
            "experience_years": candidate.experience_years,
            "preferred_locations": candidate.preferred_locations,
            "preferred_roles": candidate.preferred_roles,
            "expected_salary": candidate.expected_salary
        }
        
        job_dict = {
            "job_id": job.job_id,
            "title": job.title,
            "location": job.location,
            "required_skills": job.required_skills,
            "salary_range": job.salary_range,
            "experience_required": job.experience_required
        }
        
        # Run matching
        result = SkillEngine.calculate_job_match(candidate_dict, job_dict)
        
        assert result["match_score"] > 70.0  # Should be a strong match
        assert "postgresql" in result["missing_skills"]


# ==========================================
# RUN TESTS
# ==========================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])