import fitz  # PyMuPDF
import json
import os
import re

# Load skill database
SKILLS_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'skills.json')

with open(SKILLS_PATH, 'r') as f:
    SKILLS_DB = json.load(f)

def extract_text_from_pdf(pdf_bytes):
    """Extract raw text from PDF bytes"""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = ""
    for page in doc:
        text += page.get_text()
    return text.lower()

def extract_skills_from_text(text):
    """Extract skills from text by matching against skill database"""
    text = text.lower()
    found_skills = {
        "technical": [],
        "soft": [],
        "domain": [],
        "tools": []
    }

    for category, skills in SKILLS_DB.items():
        for skill in skills:
            # Match whole word only
            pattern = r'\b' + re.escape(skill.lower()) + r'\b'
            if re.search(pattern, text):
                found_skills[category].append(skill)

    return found_skills

def extract_experience_years(text):
    """Extract years of experience from resume text"""
    patterns = [
        r'(\d+)\+?\s*years?\s*of\s*experience',
        r'(\d+)\+?\s*years?\s*experience',
        r'experience\s*of\s*(\d+)\+?\s*years?',
    ]
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            return int(match.group(1))
    return 0

def extract_education(text):
    """Extract education level from resume"""
    text = text.lower()
    if any(word in text for word in ['phd', 'doctorate', 'ph.d']):
        return 'phd'
    elif any(word in text for word in ['master', 'msc', 'm.tech', 'mba', 'me ']):
        return 'masters'
    elif any(word in text for word in ['bachelor', 'bsc', 'b.tech', 'be ', 'b.e']):
        return 'bachelors'
    elif any(word in text for word in ['diploma', 'polytechnic']):
        return 'diploma'
    return 'unknown'
def extract_real_world_metrics(text):
    text = text.lower()
    metrics = {
        'cgpa': 0.0,
        'has_portfolio': False,
        'hackathons_events': 0
    }
    
    # 1. Extract CGPA using Regex
    cgpa_match = re.search(r'([1-9]\.\d{1,2})\s*(?:cgpa|gpa|/10)', text)
    if cgpa_match:
        metrics['cgpa'] = float(cgpa_match.group(1))
        
    # 2. Check for Links
    if re.search(r'(github\.com|linkedin\.com)', text):
        metrics['has_portfolio'] = True
        
    # 3. Count Hackathons & Events
    event_keywords = ['hackathon', 'datathon', 'competition', 'first place', 'runner up', 'symposium']
    for word in event_keywords:
        if word in text:
            metrics['hackathons_events'] += 1
            
    return metrics

def parse_resume(pdf_bytes):
    """Main resume parser - returns structured data"""
    text = extract_text_from_pdf(pdf_bytes)
    skills = extract_skills_from_text(text)
    experience = extract_experience_years(text)
    education = extract_education(text)

    return {
        "raw_text": text,
        "skills": skills,
        "experience_years": experience,
        "education": education,
        "total_skills_found": sum(len(v) for v in skills.values())
    }

def parse_resume(pdf_bytes):
    """Main resume parser - returns structured data with metrics"""
    text = extract_text_from_pdf(pdf_bytes)
    skills = extract_skills_from_text(text)
    experience = extract_experience_years(text)
    education = extract_education(text)
    metrics = extract_real_world_metrics(text) 

    return {
        "raw_text": text,
        "skills": skills,
        "experience_years": experience,
        "education": education,
        "metrics": metrics, 
        "total_skills_found": sum(len(v) for v in skills.values())
    }

def parse_job_description(jd_text):
    """Parse job description text and extract required skills"""
    # Note: jd_text is usually a string from the frontend, not PDF bytes
    skills = extract_skills_from_text(jd_text)
    experience = extract_experience_years(jd_text)

    return {
        "skills": skills,
        "experience_required": experience,
        "total_skills_required": sum(len(v) for v in skills.values())
    }