"""
Advanced Skills Gap Analysis Engine
Implements sophisticated readiness scoring, dependency-aware roadmapping,
and explainable skill prioritization.
"""

import json
import os
from typing import List, Dict, Set, Tuple
from pathlib import Path


class AdvancedGapAnalysisEngine:
    """
    Enterprise-grade gap analysis with:
    - Structured skill taxonomy
    - Dependency-aware roadmapping
    - Multi-factor readiness scoring
    - Explainable recommendations
    """
    
    def __init__(self):
        self.taxonomy = self._load_taxonomy()
        self.skill_map = {s['name'].lower(): s for s in self.taxonomy['skills']}
    
    def _load_taxonomy(self) -> Dict:
        """Load skill taxonomy from JSON file"""
        taxonomy_path = Path(__file__).parent.parent / 'data' / 'skill_taxonomy.json'
        
        if not taxonomy_path.exists():
            # Fallback to minimal taxonomy if file doesn't exist
            return {
                "skills": [
                    {"name": skill, "category": "General", "difficulty": 3, 
                     "learning_time_weeks": 4, "prerequisites": [], "market_demand": 0.75}
                    for skill in ["Python", "JavaScript", "React", "Docker", "AWS"]
                ]
            }
        
        with open(taxonomy_path, 'r') as f:
            return json.load(f)
    
    def analyze_gap(
        self, 
        candidate_skills: List[str],
        target_skills: List[str],
        candidate_experience: float,
        target_experience_range: str = "3-5 years"
    ) -> Dict:
        """
        Comprehensive gap analysis with explainable scoring.
        
        Returns:
            Complete analysis with readiness breakdown, prioritized gaps,
            and dependency-aware roadmap
        """
        
        # Normalize skills
        candidate_skills_lower = [s.lower() for s in candidate_skills]
        target_skills_lower = [s.lower() for s in target_skills]
        
        # 1. Basic Gap Calculation
        matching_skills = [s for s in target_skills_lower if s in candidate_skills_lower]
        missing_skills = [s for s in target_skills_lower if s not in candidate_skills_lower]
        
        # 2. Multi-Factor Readiness Score
        readiness_breakdown = self._calculate_readiness_breakdown(
            matching_skills,
            target_skills_lower,
            candidate_experience,
            target_experience_range
        )
        
        # 3. Skill Prioritization
        prioritized_gaps = self._prioritize_missing_skills(
            missing_skills,
            candidate_skills_lower
        )
        
        # 4. Dependency-Aware Roadmap
        roadmap = self._generate_roadmap(prioritized_gaps, candidate_skills_lower)
        
        # 5. Learning Time Estimate
        total_time_estimate = sum(phase['duration_weeks'] for phase in roadmap)
        
        return {
            "matching_skills": matching_skills,
            "missing_skills": missing_skills,
            "readiness_score": readiness_breakdown['overall_score'],
            "readiness_breakdown": readiness_breakdown,
            "prioritized_gaps": prioritized_gaps,
            "roadmap": roadmap,
            "total_learning_weeks": total_time_estimate,
            "difficulty_analysis": self._analyze_difficulty(missing_skills)
        }
    
    def _calculate_readiness_breakdown(
        self,
        matching_skills: List[str],
        target_skills: List[str],
        candidate_experience: float,
        target_experience: str
    ) -> Dict:
        """
        Calculate explainable readiness score with multiple factors.
        
        Factors:
        1. Skill Coverage (50%)
        2. Skill Difficulty Alignment (25%)
        3. Experience Match (15%)
        4. Prerequisite Depth (10%)
        """
        
        # Factor 1: Skill Coverage (50% weight)
        if len(target_skills) == 0:
            skill_coverage_score = 100.0
        else:
            skill_coverage_score = (len(matching_skills) / len(target_skills)) * 100
        
        # Factor 2: Difficulty Alignment (25% weight)
        difficulty_score = self._calculate_difficulty_alignment(matching_skills, target_skills)
        
        # Factor 3: Experience Match (15% weight)
        experience_score = self._calculate_experience_match(candidate_experience, target_experience)
        
        # Factor 4: Prerequisite Depth (10% weight)
        prerequisite_score = self._calculate_prerequisite_depth(matching_skills)
        
        # Weighted Sum
        overall_score = (
            skill_coverage_score * 0.50 +
            difficulty_score * 0.25 +
            experience_score * 0.15 +
            prerequisite_score * 0.10
        )
        
        return {
            "overall_score": round(overall_score, 2),
            "skill_coverage": {
                "score": round(skill_coverage_score, 2),
                "weight": "50%",
                "matched": len(matching_skills),
                "total": len(target_skills)
            },
            "difficulty_alignment": {
                "score": round(difficulty_score, 2),
                "weight": "25%",
                "explanation": "How well your skills match the difficulty level"
            },
            "experience_match": {
                "score": round(experience_score, 2),
                "weight": "15%",
                "candidate_years": candidate_experience,
                "target_range": target_experience
            },
            "prerequisite_depth": {
                "score": round(prerequisite_score, 2),
                "weight": "10%",
                "explanation": "Foundation strength for learning new skills"
            }
        }
    
    def _calculate_difficulty_alignment(self, matching_skills: List[str], target_skills: List[str]) -> float:
        """Score based on difficulty of matched vs missing skills"""
        if not target_skills:
            return 100.0
        
        matched_difficulty_sum = sum(
            self.skill_map.get(skill, {}).get('difficulty', 3) 
            for skill in matching_skills
        )
        
        total_difficulty_sum = sum(
            self.skill_map.get(skill, {}).get('difficulty', 3) 
            for skill in target_skills
        )
        
        if total_difficulty_sum == 0:
            return 100.0
        
        return (matched_difficulty_sum / total_difficulty_sum) * 100
    
    def _calculate_experience_match(self, candidate_exp: float, target_range: str) -> float:
        """Score based on experience alignment"""
        try:
            parts = target_range.lower().replace('years', '').replace('+', '').split('-')
            min_exp = float(parts[0].strip())
            max_exp = float(parts[1].strip()) if len(parts) > 1 else min_exp + 3
        except:
            return 75.0  # Default if parsing fails
        
        if min_exp <= candidate_exp <= max_exp:
            return 100.0
        elif candidate_exp < min_exp:
            gap = min_exp - candidate_exp
            return max(0, 100 - (gap * 15))  # -15 points per year short
        else:
            excess = candidate_exp - max_exp
            return max(60, 100 - (excess * 5))  # -5 points per year over
    
    def _calculate_prerequisite_depth(self, matching_skills: List[str]) -> float:
        """Score based on foundational skills"""
        foundational_categories = {'Fundamentals', 'Backend', 'Frontend'}
        
        foundational_count = sum(
            1 for skill in matching_skills
            if self.skill_map.get(skill, {}).get('category') in foundational_categories
        )
        
        if not matching_skills:
            return 0.0
        
        return min(100, (foundational_count / len(matching_skills)) * 150)
    
    def _prioritize_missing_skills(
        self,
        missing_skills: List[str],
        candidate_skills: List[str]
    ) -> List[Dict]:
        """
        Prioritize missing skills using multi-criteria scoring.
        
        Criteria:
        1. Market demand
        2. Prerequisite readiness
        3. Difficulty (inverse - easier first)
        4. Dependency count (how many skills depend on this)
        """
        
        prioritized = []
        
        for skill in missing_skills:
            skill_data = self.skill_map.get(skill, {})
            
            # Calculate readiness for this skill
            prereqs = [p.lower() for p in skill_data.get('prerequisites', [])]
            prereqs_met = sum(1 for p in prereqs if p in candidate_skills)
            prereq_readiness = (prereqs_met / len(prereqs)) * 100 if prereqs else 100
            
            # Calculate dependency count (how many other skills need this)
            dependency_count = sum(
                1 for s in self.taxonomy['skills']
                if skill in [p.lower() for p in s.get('prerequisites', [])]
            )
            
            # Market demand score
            market_score = skill_data.get('market_demand', 0.5) * 100
            
            # Difficulty penalty (easier skills get higher priority)
            difficulty = skill_data.get('difficulty', 3)
            difficulty_score = max(0, 100 - (difficulty * 15))
            
            # Overall priority score (weighted sum)
            priority_score = (
                prereq_readiness * 0.35 +
                market_score * 0.30 +
                difficulty_score * 0.20 +
                min(dependency_count * 20, 100) * 0.15
            )
            
            prioritized.append({
                "skill": skill,
                "priority_score": round(priority_score, 2),
                "category": skill_data.get('category', 'General'),
                "difficulty": difficulty,
                "learning_time_weeks": skill_data.get('learning_time_weeks', 4),
                "prerequisites": prereqs,
                "prerequisites_met": prereqs_met,
                "prerequisite_readiness": round(prereq_readiness, 2),
                "market_demand": skill_data.get('market_demand', 0.5),
                "reasoning": self._generate_priority_reasoning(
                    prereq_readiness, market_score, difficulty, dependency_count
                )
            })
        
        # Sort by priority score
        prioritized.sort(key=lambda x: x['priority_score'], reverse=True)
        
        return prioritized
    
    def _generate_priority_reasoning(
        self,
        prereq_readiness: float,
        market_score: float,
        difficulty: int,
        dependency_count: int
    ) -> str:
        """Generate human-readable reasoning for priority"""
        reasons = []
        
        if prereq_readiness == 100:
            reasons.append("All prerequisites met")
        elif prereq_readiness >= 50:
            reasons.append("Most prerequisites met")
        else:
            reasons.append("Learn prerequisites first")
        
        if market_score >= 85:
            reasons.append("High market demand")
        
        if difficulty <= 2:
            reasons.append("Beginner-friendly")
        elif difficulty >= 5:
            reasons.append("Advanced skill")
        
        if dependency_count >= 3:
            reasons.append("Unlocks other skills")
        
        return " • ".join(reasons) if reasons else "Standard priority"
    
    def _generate_roadmap(
        self,
        prioritized_gaps: List[Dict],
        candidate_skills: List[str]
    ) -> List[Dict]:
        """
        Generate dependency-aware learning roadmap in phases.
        
        Algorithm:
        1. Group skills by prerequisite readiness
        2. Within each group, sort by priority
        3. Generate phases with justifications
        """
        
        phases = []
        remaining_skills = prioritized_gaps.copy()
        learned_skills = set(candidate_skills)
        phase_num = 1
        
        while remaining_skills and phase_num <= 5:  # Max 5 phases
            # Find skills learnable in this phase
            learnable_now = []
            
            for skill_info in remaining_skills:
                prereqs = set(skill_info['prerequisites'])
                if prereqs.issubset(learned_skills):
                    learnable_now.append(skill_info)
            
            if not learnable_now:
                # Deadlock - add highest priority regardless
                learnable_now = [remaining_skills[0]]
            
            # Calculate phase duration
            total_weeks = sum(s['learning_time_weeks'] for s in learnable_now)
            
            # Determine focus and reasoning
            categories = list(set(s['category'] for s in learnable_now))
            avg_difficulty = sum(s['difficulty'] for s in learnable_now) / len(learnable_now)
            
            if phase_num == 1:
                focus = "Foundation Phase"
                reasoning = "Build prerequisite skills and fundamentals"
            elif avg_difficulty <= 2.5:
                focus = "Skill Building Phase"
                reasoning = "Develop intermediate capabilities"
            else:
                focus = "Advanced Phase"
                reasoning = "Master complex skills"
            
            phases.append({
                "phase": phase_num,
                "focus": focus,
                "skills": [s['skill'] for s in learnable_now],
                "skill_details": learnable_now,
                "duration_weeks": total_weeks,
                "categories": categories,
                "average_difficulty": round(avg_difficulty, 1),
                "reasoning": reasoning,
                "learning_path": self._generate_learning_path(learnable_now)
            })
            
            # Update state
            learned_skills.update(s['skill'] for s in learnable_now)
            remaining_skills = [s for s in remaining_skills if s not in learnable_now]
            phase_num += 1
        
        return phases
    
    def _generate_learning_path(self, skills: List[Dict]) -> str:
        """Generate recommended learning order within a phase"""
        # Sort by difficulty then priority
        sorted_skills = sorted(skills, key=lambda x: (x['difficulty'], -x['priority_score']))
        return " → ".join(s['skill'].title() for s in sorted_skills)
    
    def _analyze_difficulty(self, missing_skills: List[str]) -> Dict:
        """Analyze overall difficulty of gap"""
        difficulties = [
            self.skill_map.get(skill, {}).get('difficulty', 3)
            for skill in missing_skills
        ]
        
        if not difficulties:
            return {"average": 0, "max": 0, "distribution": {}}
        
        avg_difficulty = sum(difficulties) / len(difficulties)
        max_difficulty = max(difficulties)
        
        distribution = {
            "beginner": sum(1 for d in difficulties if d <= 2),
            "intermediate": sum(1 for d in difficulties if 3 <= d <= 4),
            "advanced": sum(1 for d in difficulties if d >= 5)
        }
        
        return {
            "average_difficulty": round(avg_difficulty, 2),
            "max_difficulty": max_difficulty,
            "distribution": distribution,
            "assessment": self._get_difficulty_assessment(avg_difficulty)
        }
    
    def _get_difficulty_assessment(self, avg_difficulty: float) -> str:
        """Get human-readable difficulty assessment"""
        if avg_difficulty <= 2:
            return "Beginner-friendly path - You can start immediately"
        elif avg_difficulty <= 3.5:
            return "Moderate difficulty - Requires dedicated learning"
        else:
            return "Advanced path - Consider structured courses"