from typing import List, Dict, Any, Set
import re
from sqlalchemy.orm import Session
from app.models import SkillTaxonomy

class SkillEngine:
    
    # ==========================================
    # 🧠 PROBLEM 1: JOB MATCHING ALGORITHM
    # ==========================================
    
    @staticmethod
    def calculate_job_match(candidate: Dict, job: Dict) -> Dict:
        """
        Calculates a weighted compatibility score between a candidate and a job.
        Reqs: Skill (40%), Location (20%), Salary (15%), Experience (15%), Role (10%)
        """
        
        # --- 1. Skill Match (40%) ---
        # Guard: Use .get() with default empty list/set to prevent NoneType errors
        job_skills_list = job.get("required_skills") or []
        cand_skills_list = candidate.get("skills") or []
        
        job_skills = set([s.lower() for s in job_skills_list])
        cand_skills = set([s.lower() for s in cand_skills_list])
        
        if not job_skills:
            skill_score = 100.0
        else:
            matching_skills = job_skills.intersection(cand_skills)
            skill_score = (len(matching_skills) / len(job_skills)) * 100.0

        # --- 2. Location Match (20%) ---
        job_loc = str(job.get("location") or "").lower()
        cand_locs = [str(l).lower() for l in (candidate.get("preferred_locations") or [])]
        
        # Simple string check or "Remote" check
        location_score = 0.0
        if any(job_loc in cl for cl in cand_locs) or "remote" in job_loc:
            location_score = 100.0

        # --- 3. Salary Match (15%) ---
        expected = candidate.get("expected_salary") or 0
        budget_range = job.get("salary_range") # Could be None or [min, max]
        
        # CRITICAL FIX: Guard against NoneType for salary_range
        salary_score = 0.0
        if budget_range and isinstance(budget_range, list) and len(budget_range) > 0:
            budget_max = budget_range[1] if len(budget_range) > 1 else budget_range[0]
            
            if expected <= budget_max:
                salary_score = 100.0
            elif budget_max > 0:
                diff = expected - budget_max
                penalty = (diff / budget_max) * 100
                salary_score = max(0.0, 100.0 - penalty)
        else:
            # If no salary info in CSV, give a neutral 50% score so it doesn't zero out the job
            salary_score = 50.0

        # --- 4. Experience Match (15%) ---
        cand_exp = candidate.get("experience_years") or 0
        job_exp_str = str(job.get("experience_required") or "0")
        
        # Robust parsing: Extract the first number found in strings like "3-5 years" or "Senior (7+)"
        job_min_exp = 0
        match = re.search(r'\d+', job_exp_str)
        if match:
            job_min_exp = int(match.group())
            
        if cand_exp >= job_min_exp:
            experience_score = 100.0
        else:
            experience_score = 50.0 if (job_min_exp - cand_exp) <= 1 else 0.0

        # --- 5. Role Match (10%) ---
        job_title = str(job.get("title") or "").lower()
        pref_roles = [str(r).lower() for r in (candidate.get("preferred_roles") or [])]
        
        role_score = 100.0 if any(pr in job_title for pr in pref_roles) else 0.0

        # --- FINAL WEIGHTED CALCULATION ---
        final_score = (
            (skill_score * 0.40) +
            (location_score * 0.20) +
            (salary_score * 0.15) +
            (experience_score * 0.15) +
            (role_score * 0.10)
        )

        return {
            "job_id": job.get("job_id"),
            "match_score": round(final_score, 1),
            "breakdown": {
                "skill_match": round(skill_score, 1),
                "location_match": round(location_score, 1),
                "salary_match": round(salary_score, 1),
                "experience_match": round(experience_score, 1),
                "role_match": round(role_score, 1)
            },
            "missing_skills": list(job_skills - cand_skills),
            "recommendation_reason": _generate_reason(skill_score, role_score, experience_score)
        }

    # ==========================================
    # 🗺️ PROBLEM 5: GAP ANALYSIS & ROADMAP
    # ==========================================

    @staticmethod
    def generate_roadmap(candidate_skills: List[str], target_skills: List[str], db: Session) -> Dict:
        cand_set = set(s.lower() for s in candidate_skills)
        targ_set = set(s.lower() for s in target_skills)
        
        missing_skills = list(targ_set - cand_set)
        matching_skills = list(targ_set.intersection(cand_set))
        
        # 1. Readiness Score Calculation
        # Factor in: Skill match (70%) + Estimated Difficulty of missing skills (30%)
        skill_match_ratio = len(matching_skills) / len(targ_set) if targ_set else 1
        readiness_score = skill_match_ratio * 100

        # 2. Dependency-Based Roadmap Generation
        roadmap = []
        # Fetch taxonomy for missing skills
        taxonomy_items = db.query(SkillTaxonomy).filter(SkillTaxonomy.name.in_(missing_skills)).all()
        tax_map = {item.name.lower(): item for item in taxonomy_items}

        # Divide into Phases
        phase1 = [] # No prerequisites missing
        phase2 = [] # Prerequisites are in phase 1 or already known
        
        for skill in missing_skills:
            item = tax_map.get(skill.lower())
            if not item or not item.prerequisites:
                phase1.append(skill)
            else:
                # Check if prerequisites are already met by candidate
                missing_reqs = [p for p in item.prerequisites if p.lower() not in cand_set]
                if not missing_reqs:
                    phase1.append(skill)
                else:
                    phase2.append(skill)

        if phase1:
            roadmap.append({
                "phase": 1,
                "focus": "Core Fundamentals",
                "skills_to_learn": phase1,
                "duration_months": max(1, len(phase1) // 2),
                "reasoning": "These skills have no unmet prerequisites."
            })
        if phase2:
            roadmap.append({
                "phase": 2,
                "focus": "Advanced Integration",
                "skills_to_learn": phase2,
                "duration_months": max(1, len(phase2) // 2),
                "reasoning": "Building upon foundational knowledge from Phase 1."
            })

        return {
            "matching_skills": matching_skills,
            "missing_skills": missing_skills,
            "readiness_score": round(readiness_score, 1),
            "skill_gap_percentage": round(100 - readiness_score, 1),
            "estimated_learning_time_months": sum(p["duration_months"] for p in roadmap),
            "learning_roadmap": roadmap
        }
    @staticmethod
    def extract_skills_from_text(text: str, db: Session) -> List[str]:
        """Scans job description text against our Taxonomy to find real requirements."""
        if not text:
            return []
        
        # Fetch all known skills from our Taxonomy
        all_taxonomy_skills = db.query(SkillTaxonomy.name).all()
        skill_keywords = [s[0] for s in all_taxonomy_skills]
        
        found_skills = []
        text_lower = text.lower()
        
        for skill in skill_keywords:
            # Use regex to find whole words only (prevents matching 'Go' in 'Google')
            pattern = rf'\b{re.escape(skill.lower())}\b'
            if re.search(pattern, text_lower):
                found_skills.append(skill)
                
        return list(set(found_skills))

def _generate_reason(skill, role, exp):
    if skill > 80 and role > 80: return "Perfect alignment with your skills and career goals."
    if skill > 70: return "Strong technical match for your current skill set."
    if exp > 90: return "You meet or exceed the experience requirements for this seniority."
    return "Matches several of your profile criteria."