import json
import os

ROLES_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'roles.json')

with open(ROLES_PATH, 'r') as f:
    ROLES_DB = json.load(f)

def calculate_category_score(resume_skills, jd_skills, category):
    """Calculate match score for a single category"""
    if not jd_skills:
        return 100.0, [], []
    
    resume_set = set(s.lower() for s in resume_skills)
    jd_set = set(s.lower() for s in jd_skills)
    
    matched = resume_set.intersection(jd_set)
    missing = jd_set - resume_set
    
    score = (len(matched) / len(jd_set)) * 100 if jd_set else 100.0
    
    return round(score, 1), list(matched), list(missing)

def classify_gaps(missing_skills, role_key):
    """Classify missing skills into critical, major, minor"""
    critical = []
    major = []
    minor = []

    if role_key not in ROLES_DB:
        # No role profile — treat all as major
        for skill in missing_skills:
            major.append(skill)
        return critical, major, minor

    role = ROLES_DB[role_key]
    must_have = [s.lower() for s in role.get('must_have', [])]
    good_to_have = [s.lower() for s in role.get('good_to_have', [])]

    for skill in missing_skills:
        skill_lower = skill.lower()
        if skill_lower in must_have:
            critical.append(skill)
        elif skill_lower in good_to_have:
            major.append(skill)
        else:
            minor.append(skill)

    return critical, major, minor

def calculate_overall_score(scores, experience_match):
    """
    Weighted scoring formula:
    Technical: 40%
    Soft: 20%
    Domain: 25%
    Tools: 15%
    Experience bonus: up to 5 points
    """
    weighted = (
        scores['technical'] * 0.40 +
        scores['soft'] * 0.20 +
        scores['domain'] * 0.25 +
        scores['tools'] * 0.15
    )

    # Experience bonus
    if experience_match == 'exceeds':
        weighted = min(100, weighted + 5)
    elif experience_match == 'meets':
        weighted = min(100, weighted + 2)

    return round(weighted, 1)

def check_experience_match(resume_exp, jd_exp):
    """Check if candidate experience meets job requirement"""
    if jd_exp == 0:
        return 'meets'
    if resume_exp >= jd_exp + 2:
        return 'exceeds'
    elif resume_exp >= jd_exp:
        return 'meets'
    else:
        return 'below'

def calculate_composite_score(tech_score, resume_data, jd_data, weights):
    # Use the actual technical score calculated from the skill sets
    skill_score = tech_score 
    
    # Calculate Experience Score
    req_exp = jd_data.get('experience_required', 0)
    actual_exp = resume_data.get('experience_years', 0)
    
    if req_exp == 0:
        exp_score = 100
    else:
        exp_score = min(actual_exp / req_exp, 1.0) * 100
    
    # Safely get metrics from parser
    metrics = resume_data.get('metrics', {'cgpa': 0.0, 'has_portfolio': False, 'hackathons_events': 0})
    
    extras_score = 0
    if metrics.get('cgpa', 0.0) > 8.0: extras_score += 30
    if metrics.get('has_portfolio', False): extras_score += 30
    if metrics.get('hackathons_events', 0) > 0: extras_score += 40
    
    extras_score = min(extras_score, 100)
    
    # Final Weighted Calculation
    final_score = (
        (skill_score * weights['skills']) + 
        (exp_score * weights['experience']) + 
        (extras_score * weights['extras'])
    )
    
    return round(final_score, 2)

def run_matching(resume_data, jd_data, role_key, weights=None):
    # 1. Safety fallback: If no weights are passed, use defaults
    if weights is None:
        weights = {'skills': 0.60, 'experience': 0.30, 'extras': 0.10}
    
    resume_skills = resume_data['skills']
    jd_skills = jd_data['skills']

    # Score each category (Keep this so your gap analysis still works!)
    tech_score, tech_matched, tech_missing = calculate_category_score(
        resume_skills['technical'], jd_skills['technical'], 'technical'
    )
    soft_score, soft_matched, soft_missing = calculate_category_score(
        resume_skills['soft'], jd_skills['soft'], 'soft'
    )
    domain_score, domain_matched, domain_missing = calculate_category_score(
        resume_skills['domain'], jd_skills['domain'], 'domain'
    )
    tools_score, tools_matched, tools_missing = calculate_category_score(
        resume_skills['tools'], jd_skills['tools'], 'tools'
    )

    # All missing skills combined
    all_missing = tech_missing + soft_missing + domain_missing + tools_missing

    # Classify gaps
    critical, major, minor = classify_gaps(all_missing, role_key)

    # Experience match
    exp_match = check_experience_match(
        resume_data['experience_years'],
        jd_data['experience_required']
    )

    # ==========================================
    # THE FIX: Use the new Dynamic Weighted Scoring Engine!
    # ==========================================
    overall = calculate_composite_score( tech_score , resume_data, jd_data, weights)

    return {
        'match_percentage': overall,  # Now correctly returns the weighted score
        'technical_score': tech_score,
        'soft_score': soft_score,
        'domain_score': domain_score,
        'tools_score': tools_score,
        'matched_skills': {
            'technical': tech_matched,
            'soft': soft_matched,
            'domain': domain_matched,
            'tools': tools_matched
        },
        'missing_skills': {
            'technical': tech_missing,
            'soft': soft_missing,
            'domain': domain_missing,
            'tools': tools_missing
        },
        'critical_gaps': critical,
        'major_gaps': major,
        'minor_gaps': minor,
        'experience_match': exp_match,
        'resume_experience': resume_data['experience_years'],
        'jd_experience': jd_data['experience_required'],
        'education': resume_data['education']
    }
    
    