"""
Candidate scoring rubric for evaluating match quality
"""
from typing import Dict, List, Any
import re


class CandidateScorer:
    """
    Score candidates based on a comprehensive rubric
    
    Scoring Categories:
    1. Experience Level Match (0-20 points)
    2. Skills Match (0-30 points)
    3. Education Relevance (0-20 points)
    4. Recency/Availability (0-15 points)
    5. Location Match (0-10 points)
    6. Domain Experience (0-5 points)
    
    Total: 100 points possible
    """
    
    def __init__(self):
        self.current_year = 2025
        
        # Scoring weights (can be customized)
        self.weights = {
            "experience_level": 20,
            "skills": 30,
            "education": 20,
            "recency": 15,
            "location": 10,
            "domain": 5
        }
    
    def score_candidate(self, candidate: Dict[str, Any], job_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Score a candidate against job requirements
        
        Returns:
            Dict with total_score, breakdown, and grade
        """
        scores = {}
        reasons = []
        
        # 1. Experience Level Match
        exp_score, exp_reasons = self._score_experience_level(candidate, job_info)
        scores["experience_level"] = exp_score
        reasons.extend(exp_reasons)
        
        # 2. Skills Match
        skills_score, skills_reasons = self._score_skills(candidate, job_info)
        scores["skills"] = skills_score
        reasons.extend(skills_reasons)
        
        # 3. Education Relevance
        edu_score, edu_reasons = self._score_education(candidate, job_info)
        scores["education"] = edu_score
        reasons.extend(edu_reasons)
        
        # 4. Recency/Availability
        recency_score, recency_reasons = self._score_recency(candidate, job_info)
        scores["recency"] = recency_score
        reasons.extend(recency_reasons)
        
        # 5. Location Match
        location_score, location_reasons = self._score_location(candidate, job_info)
        scores["location"] = location_score
        reasons.extend(location_reasons)
        
        # 6. Domain Experience
        domain_score, domain_reasons = self._score_domain(candidate, job_info)
        scores["domain"] = domain_score
        reasons.extend(domain_reasons)
        
        # Calculate total
        total_score = sum(scores.values())
        grade = self._calculate_grade(total_score)
        
        return {
            "total_score": total_score,
            "grade": grade,
            "breakdown": scores,
            "reasons": reasons,
            "max_possible": sum(self.weights.values())
        }
    
    def _score_experience_level(self, candidate: Dict, job_info: Dict) -> tuple:
        """Score: 0-20 points"""
        max_points = self.weights["experience_level"]
        score = 0
        reasons = []
        
        required_level = job_info.get("experience_level", "").lower()
        
        if not required_level:
            return max_points * 0.5, ["No experience level specified, neutral score"]
        
        if required_level in ["entry", "intern", "internship"]:
            # For entry-level/intern positions
            if self._is_recent_graduate_or_student(candidate):
                score += max_points
                reasons.append(f"✓ Perfect fit: Recent graduate/student (+{max_points})")
            elif self._has_some_experience_but_not_senior(candidate):
                score += max_points * 0.6
                reasons.append(f"± Has some experience but not senior (+{max_points * 0.6:.0f})")
            elif self._has_senior_experience(candidate):
                score += 0
                reasons.append("✗ Overqualified: Senior-level experience (+0)")
            else:
                score += max_points * 0.3
                reasons.append(f"± Limited experience information (+{max_points * 0.3:.0f})")
        
        elif required_level in ["mid", "mid-level", "intermediate"]:
            years_exp = self._estimate_years_experience(candidate)
            if 2 <= years_exp <= 5:
                score += max_points
                reasons.append(f"✓ Perfect fit: ~{years_exp} years experience (+{max_points})")
            elif years_exp < 2:
                score += max_points * 0.5
                reasons.append(f"± Slightly junior: ~{years_exp} years (+{max_points * 0.5:.0f})")
            else:
                score += max_points * 0.7
                reasons.append(f"± More senior: ~{years_exp} years (+{max_points * 0.7:.0f})")
        
        elif required_level in ["senior", "lead", "principal"]:
            if self._has_senior_experience(candidate):
                score += max_points
                reasons.append(f"✓ Senior experience confirmed (+{max_points})")
            else:
                score += max_points * 0.4
                reasons.append(f"± May lack senior experience (+{max_points * 0.4:.0f})")
        
        return score, reasons
    
    def _score_skills(self, candidate: Dict, job_info: Dict) -> tuple:
        """Score: 0-30 points"""
        max_points = self.weights["skills"]
        score = 0
        reasons = []
        
        required_skills = [s.lower() for s in job_info.get("required_skills", [])]
        preferred_skills = [s.lower() for s in job_info.get("preferred_skills", [])]
        
        if not required_skills and not preferred_skills:
            return max_points * 0.5, ["No skills specified, neutral score"]
        
        # Get candidate's skills text
        candidate_text = self._get_candidate_skills_text(candidate).lower()
        
        # Check required skills (worth more)
        required_matches = []
        for skill in required_skills:
            # Try exact match and partial match
            if self._skill_matches(skill, candidate_text):
                required_matches.append(skill)
        
        # Check preferred skills
        preferred_matches = []
        for skill in preferred_skills:
            if self._skill_matches(skill, candidate_text):
                preferred_matches.append(skill)
        
        # Calculate score
        if required_skills:
            required_pct = len(required_matches) / len(required_skills)
            score += max_points * 0.7 * required_pct
            
            if required_pct >= 0.8:
                reasons.append(f"✓ Excellent: {len(required_matches)}/{len(required_skills)} required skills")
            elif required_pct >= 0.5:
                reasons.append(f"± Good: {len(required_matches)}/{len(required_skills)} required skills")
            else:
                reasons.append(f"✗ Limited: {len(required_matches)}/{len(required_skills)} required skills")
        
        if preferred_skills:
            preferred_pct = len(preferred_matches) / len(preferred_skills)
            score += max_points * 0.3 * preferred_pct
            
            if preferred_matches:
                reasons.append(f"+ Bonus: {len(preferred_matches)} preferred skills")
        
        return score, reasons
    
    def _score_education(self, candidate: Dict, job_info: Dict) -> tuple:
        """Score: 0-20 points"""
        max_points = self.weights["education"]
        score = 0
        reasons = []
        
        educations = candidate.get("educations", [])
        
        if not educations:
            return max_points * 0.3, ["⚠ No education information available"]
        
        # Look for relevant degrees
        job_title = job_info.get("title", "").lower()
        required_skills = [s.lower() for s in job_info.get("required_skills", [])]
        
        relevant_fields = self._extract_relevant_fields(job_title, required_skills)
        
        for edu in educations:
            degree = edu.get("degree", "").lower()
            field = edu.get("field_of_study", "").lower()
            school = edu.get("school", "").lower()
            
            # Check degree level
            degree_points = 0
            if "phd" in degree or "doctorate" in degree:
                degree_points = max_points * 0.5
            elif "master" in degree or "m.s" in degree or "mba" in degree:
                degree_points = max_points * 0.4
            elif "bachelor" in degree or "b.s" in degree or "b.a" in degree:
                degree_points = max_points * 0.35
            
            # Check field relevance
            field_match = any(rel_field in field for rel_field in relevant_fields)
            if field_match:
                score += degree_points
                reasons.append(f"✓ Relevant {degree} in {field}")
                break  # Only count best match
            elif degree_points > 0:
                score += degree_points * 0.5
                reasons.append(f"± {degree} (different field)")
        
        # Boost for recent/ongoing education (especially for interns)
        if job_info.get("experience_level", "").lower() in ["entry", "intern"]:
            if self._is_recent_graduate_or_student(candidate):
                score = min(score + max_points * 0.3, max_points)
                reasons.append("+ Recent/current student (good for internship)")
        
        return min(score, max_points), reasons
    
    def _score_recency(self, candidate: Dict, job_info: Dict) -> tuple:
        """Score: 0-15 points"""
        max_points = self.weights["recency"]
        score = 0
        reasons = []
        
        experiences = candidate.get("experiences", [])
        
        if not experiences:
            return max_points * 0.3, ["⚠ No experience information"]
        
        # Check if currently employed or recently active
        has_current_role = any(exp.get("is_current", False) for exp in experiences)
        
        if has_current_role:
            score += max_points * 0.6
            reasons.append("✓ Currently employed")
        
        # Check most recent activity
        most_recent_exp = experiences[0] if experiences else None
        if most_recent_exp:
            end_year = most_recent_exp.get("end_year")
            
            if not end_year:  # Current
                score += max_points * 0.4
            elif isinstance(end_year, int):
                years_since = self.current_year - end_year
                if years_since <= 1:
                    score += max_points * 0.4
                    reasons.append("✓ Recently active")
                elif years_since <= 2:
                    score += max_points * 0.2
                    reasons.append("± Active within 2 years")
                else:
                    reasons.append(f"⚠ Last active {years_since} years ago")
        
        return min(score, max_points), reasons
    
    def _score_location(self, candidate: Dict, job_info: Dict) -> tuple:
        """Score: 0-10 points"""
        max_points = self.weights["location"]
        
        candidate_location = candidate.get("location", "").lower()
        
        # Get locations from job info (NOT from preferences)
        job_locations = job_info.get("locations", [])
        
        # If no locations specified in job, give neutral score
        if not job_locations or len(job_locations) == 0:
            return max_points * 0.5, ["No location requirement specified"]
        
        # Filter out empty strings
        job_locations = [loc.lower() for loc in job_locations if loc and loc.strip()]
        
        # If after filtering, no valid locations, give neutral score
        if not job_locations:
            return max_points * 0.5, ["No location requirement specified"]
        
        # Check for remote
        if "remote" in job_locations or "anywhere" in job_locations:
            return max_points, ["✓ Remote position (location flexible)"]
        
        # Check for location match
        for job_loc in job_locations:
            if job_loc in candidate_location or candidate_location in job_loc:
                return max_points, [f"✓ Location match: {candidate_location}"]
        
        # Check for same country/region
        us_states = ["california", "new york", "texas", "washington", "massachusetts"]
        candidate_in_us = any(state in candidate_location for state in us_states)
        job_in_us = any(state in loc for loc in job_locations for state in us_states)
        
        if candidate_in_us and job_in_us:
            return max_points * 0.4, ["± Same country, different region"]
        
        return 0, ["✗ Location mismatch"]
    
    def _score_domain(self, candidate: Dict, job_info: Dict) -> tuple:
        """Score: 0-5 points (bonus category)"""
        max_points = self.weights["domain"]
        score = 0
        reasons = []
        
        # Extract domain/industry from job
        job_title = job_info.get("title", "").lower()
        company_info = candidate.get("company_info", {})
        experiences = candidate.get("experiences", [])
        
        # Domain keywords to look for
        domain_keywords = []
        if any(kw in job_title for kw in ["ml", "machine learning", "ai", "data science"]):
            domain_keywords = ["machine learning", "ai", "artificial intelligence", "data science", "ml"]
        elif "software" in job_title or "engineer" in job_title:
            domain_keywords = ["software", "engineering", "tech", "technology"]
        
        if not domain_keywords:
            return max_points * 0.5, []
        
        # Check company industry
        industry = company_info.get("company_industry", "").lower()
        if any(kw in industry for kw in domain_keywords):
            score += max_points * 0.5
            reasons.append(f"+ Relevant industry: {industry}")
        
        # Check past companies
        for exp in experiences[:3]:
            company = exp.get("company", "").lower()
            description = exp.get("description", "").lower()
            
            if any(kw in company or kw in description for kw in domain_keywords):
                score = max_points
                reasons.append("+ Domain experience confirmed")
                break
        
        return min(score, max_points), reasons
    
    def _calculate_grade(self, score: float) -> str:
        """Convert numeric score to letter grade"""
        if score >= 85:
            return "A+ (Excellent Match)"
        elif score >= 75:
            return "A (Strong Match)"
        elif score >= 65:
            return "B+ (Good Match)"
        elif score >= 55:
            return "B (Decent Match)"
        elif score >= 45:
            return "C+ (Moderate Match)"
        elif score >= 35:
            return "C (Weak Match)"
        else:
            return "D (Poor Match)"
    
    # Helper methods (reuse from core.py)
    def _is_recent_graduate_or_student(self, candidate):
        """Check if candidate is a recent graduate or current student"""
        educations = candidate.get("educations", [])
        
        for edu in educations:
            end_year = edu.get("end_year")
            degree = edu.get("degree", "").lower()
            
            if not end_year and edu.get("start_year"):
                return True
            
            if end_year and isinstance(end_year, int):
                if self.current_year - end_year <= 3:
                    return True
            
            if "bachelor" in degree or "b.s" in degree or "b.a" in degree:
                if not end_year or (end_year and self.current_year - end_year <= 3):
                    return True
        
        return False
    
    def _has_senior_experience(self, candidate):
        """Check if candidate has senior-level experience"""
        experiences = candidate.get("experiences", [])
        headline = candidate.get("headline", "").lower()
        
        senior_keywords = ["director", "vp", "head of", "senior", "lead", "principal", "chief"]
        if any(kw in headline for kw in senior_keywords):
            return True
        
        total_years = 0
        for exp in experiences:
            title = exp.get("title", "").lower()
            if any(kw in title for kw in senior_keywords):
                return True
            
            duration_str = exp.get("duration", "")
            if "yr" in duration_str:
                try:
                    years = int(duration_str.split("yr")[0].strip().split()[-1])
                    total_years += years
                except:
                    pass
        
        if total_years > 8:
            return True
        
        return False
    
    def _has_some_experience_but_not_senior(self, candidate):
        """Has 1-5 years experience but not senior"""
        years = self._estimate_years_experience(candidate)
        return 1 <= years <= 5 and not self._has_senior_experience(candidate)
    
    def _estimate_years_experience(self, candidate):
        """Estimate total years of experience"""
        experiences = candidate.get("experiences", [])
        total_years = 0
        
        for exp in experiences:
            duration_str = exp.get("duration", "")
            
            if "yr" in duration_str:
                try:
                    years = int(duration_str.split("yr")[0].strip().split()[-1])
                    total_years += years
                except:
                    pass
        
        return total_years
    
    def _get_candidate_skills_text(self, candidate):
        """Get all skills-related text for matching"""
        text_parts = []
        
        skills = candidate.get("skills", [])
        if skills:
            text_parts.extend([str(s) for s in skills])
        
        for field in ["headline", "about"]:
            if candidate.get(field):
                text_parts.append(candidate[field])
        
        experiences = candidate.get("experiences", [])[:3]
        for exp in experiences:
            for field in ["description", "skills"]:
                if exp.get(field):
                    text_parts.append(exp[field])
        
        return " ".join(text_parts)
    
    def _skill_matches(self, skill, text):
        """Check if a skill matches in the text"""
        # Direct match
        if skill in text:
            return True
        
        # Handle common variations
        variations = {
            "machine learning": ["ml", "machine-learning"],
            "deep learning": ["dl", "deep-learning"],
            "python": ["py"],
            "javascript": ["js"],
            "tensorflow": ["tf"],
            "pytorch": ["torch"],
        }
        
        if skill in variations:
            return any(var in text for var in variations[skill])
        
        return False
    
    def _extract_relevant_fields(self, job_title, skills):
        """Extract relevant academic fields from job requirements"""
        fields = set()
        
        keywords_map = {
            "computer science": ["software", "ml", "machine learning", "ai", "data", "engineer"],
            "data science": ["data", "ml", "machine learning", "ai", "analytics"],
            "engineering": ["engineer", "software", "hardware", "systems"],
            "mathematics": ["math", "statistics", "quantitative"],
            "physics": ["physics", "computational"],
        }
        
        combined_text = job_title + " " + " ".join(skills)
        
        for field, keywords in keywords_map.items():
            if any(kw in combined_text for kw in keywords):
                fields.add(field)
        
        return fields