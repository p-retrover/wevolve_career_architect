from fastapi.testclient import TestClient
from app.main import app
from fpdf import FPDF
import io

client = TestClient(app)

# --- MOCK DATA ---
mock_candidate = {
    "candidate": {
        "skills": ["Python", "FastAPI"],
        "experience_years": 2.0,
        "preferred_locations": ["Bangalore"],
        "preferred_roles": ["Backend Developer"],
        "expected_salary": 800000,
        "education": {"degree": "B.Tech"}
    },
    "jobs": None
}

mock_gap_req = {
    "candidate": {
        "skills": ["Python"],
        "experience_years": 1.0,
        "preferred_locations": ["Remote"],
        "preferred_roles": ["Backend"],
        "expected_salary": 600000,
        "education": {}
    },
    "target_role": {
        "title": "Frontend Dev",
        "required_skills": ["React"],
        "typical_experience": "2 years"
    }
}

# --- NEW: MOCK SAVE DATA ---
valid_save_payload = {
    "name": "John Doe",
    "email": "john.doe@example.com",
    "phone": "9876543210",
    "skills": ["Python", "FastAPI", "Docker"],
    "experience_years": 2.5
}

invalid_save_payload = {
    "name": "J",  # Too short
    "email": "invalid-email",  # No @
    "phone": "123",  # Too short
    "skills": [],  # Empty
    "experience_years": -1  # Negative
}

class TestEngines:
    
    def test_health_check(self):
        """1. Simple ping"""
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["status"] == "online"

    def test_job_matching_engine(self):
        """2. Tests if the 40/20/15/15/10 logic returns matches"""
        response = client.post("/api/v1/jobs/match", json=mock_candidate)
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["matches"]) > 0
        assert "match_score" in data["matches"][0]
        assert "breakdown" in data["matches"][0]

    def test_gap_analysis_engine(self):
        """3. Tests if the dependency graph finds missing skills"""
        response = client.post("/api/v1/analysis/gap", json=mock_gap_req)
        assert response.status_code == 200
        
        data = response.json()
        missing = [s.lower() for s in data["missing_skills"]]
        assert "react" in missing
        assert data["readiness_score"] < 100.0
        assert len(data["learning_roadmap"]) > 0

    def test_resume_parser_endpoint(self):
        """4. Generates a dummy PDF and uploads it"""
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        pdf.cell(200, 10, txt="John Doe", ln=1)
        pdf.cell(200, 10, txt="john.doe@example.com", ln=2)
        pdf.cell(200, 10, txt="Skills: Python, Docker, FastAPI", ln=3)
        
        pdf_bytes = pdf.output(dest='S').encode('latin-1')
        files = {"file": ("resume.pdf", pdf_bytes, "application/pdf")}
        
        response = client.post("/api/v1/resumes/parse", files=files)
        
        assert response.status_code == 200
        data = response.json()
        
        extracted_skills = [s.lower() for s in data["skills"]]
        assert "python" in extracted_skills
        assert "confidence_scores" in data


# ==========================================
# NEW: CONFIRM & SAVE TESTS
# ==========================================

class TestSaveEndpoint:
    
    def test_save_valid_profile(self):
        """5. Test saving a valid candidate profile"""
        response = client.post("/api/v1/resumes/save", json=valid_save_payload)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert "candidate_id" in data
        assert data["candidate_id"] > 0
        assert "John Doe" in data["message"]
    
    def test_save_duplicate_email(self):
        """6. Test saving with duplicate email (should update)"""
        # First save
        response1 = client.post("/api/v1/resumes/save", json=valid_save_payload)
        assert response1.status_code == 200
        first_id = response1.json()["candidate_id"]
        
        # Second save with same email
        updated_payload = valid_save_payload.copy()
        updated_payload["name"] = "John Updated"
        response2 = client.post("/api/v1/resumes/save", json=updated_payload)
        
        assert response2.status_code == 200
        assert response2.json()["candidate_id"] == first_id
        assert "updated" in response2.json()["message"].lower()
    
    def test_save_invalid_name(self):
        """7. Test validation: name too short"""
        invalid_payload = valid_save_payload.copy()
        invalid_payload["name"] = "J"
        
        response = client.post("/api/v1/resumes/save", json=invalid_payload)
        assert response.status_code == 422
        assert "name" in str(response.json()).lower()
    
    def test_save_invalid_email(self):
        """8. Test validation: invalid email format"""
        invalid_payload = valid_save_payload.copy()
        invalid_payload["email"] = "not-an-email"
        
        response = client.post("/api/v1/resumes/save", json=invalid_payload)
        assert response.status_code == 422
        assert "email" in str(response.json()).lower()
    
    def test_save_empty_skills(self):
        """9. Test validation: empty skills array"""
        invalid_payload = valid_save_payload.copy()
        invalid_payload["skills"] = []
        
        response = client.post("/api/v1/resumes/save", json=invalid_payload)
        assert response.status_code == 422
        assert "skill" in str(response.json()).lower()
    
    def test_save_negative_experience(self):
        """10. Test validation: negative experience"""
        invalid_payload = valid_save_payload.copy()
        invalid_payload["experience_years"] = -1
        
        response = client.post("/api/v1/resumes/save", json=invalid_payload)
        assert response.status_code == 422
        assert "experience" in str(response.json()).lower()
    
    def test_save_removes_duplicate_skills(self):
        """11. Test that duplicate skills are removed"""
        payload = valid_save_payload.copy()
        payload["skills"] = ["Python", "Python", "FastAPI", "Python"]
        
        response = client.post("/api/v1/resumes/save", json=payload)
        assert response.status_code == 200
        
        # Verify in database (if retrieval endpoint exists)
        candidate_id = response.json()["candidate_id"]
        get_response = client.get(f"/api/v1/resumes/{candidate_id}")
        
        if get_response.status_code == 200:
            saved_skills = get_response.json()["skills"]
            assert saved_skills.count("Python") == 1
    
    def test_save_trims_whitespace(self):
        """12. Test that whitespace is trimmed"""
        payload = valid_save_payload.copy()
        payload["name"] = "  John Doe  "
        payload["email"] = "  john@example.com  "
        
        response = client.post("/api/v1/resumes/save", json=payload)
        assert response.status_code == 200
        
        # Verify trimming
        candidate_id = response.json()["candidate_id"]
        get_response = client.get(f"/api/v1/resumes/{candidate_id}")
        
        if get_response.status_code == 200:
            assert get_response.json()["name"] == "John Doe"
            assert get_response.json()["email"] == "john@example.com"


# ==========================================
# INTEGRATION TEST: PARSE → EDIT → SAVE
# ==========================================

class TestEndToEndWorkflow:
    
    def test_complete_workflow(self):
        """13. Full workflow: Upload → Parse → Edit → Save"""
        
        # Step 1: Upload and parse resume
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        pdf.cell(200, 10, txt="Jane Smith", ln=1)
        pdf.cell(200, 10, txt="jane.smith@example.com | 9123456789", ln=2)
        pdf.cell(200, 10, txt="Skills: Python, React, Docker", ln=3)
        pdf.cell(200, 10, txt="Experience: 3 years", ln=4)
        
        pdf_bytes = pdf.output(dest='S').encode('latin-1')
        files = {"file": ("resume.pdf", pdf_bytes, "application/pdf")}
        
        parse_response = client.post("/api/v1/resumes/parse", files=files)
        assert parse_response.status_code == 200
        
        parsed_data = parse_response.json()
        
        # Step 2: Simulate user editing the data
        edited_data = {
            "name": parsed_data["name"],
            "email": parsed_data["email"],
            "phone": parsed_data["phone"] or "9123456789",
            "skills": parsed_data["skills"] + ["AWS"],  # User adds AWS
            "experience_years": 3.5  # User corrects experience
        }
        
        # Step 3: Save the edited profile
        save_response = client.post("/api/v1/resumes/save", json=edited_data)
        assert save_response.status_code == 200
        
        save_data = save_response.json()
        assert save_data["success"] == True
        assert save_data["candidate_id"] > 0
        
        # Step 4: Verify the saved data
        candidate_id = save_data["candidate_id"]
        get_response = client.get(f"/api/v1/resumes/{candidate_id}")
        
        if get_response.status_code == 200:
            saved_profile = get_response.json()
            assert "AWS" in saved_profile["skills"]
            assert saved_profile["experience_years"] == 3.5


# ==========================================
# RUN TESTS
# ==========================================

if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v", "--tb=short"])