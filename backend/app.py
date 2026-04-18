from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import sys
import os
sys.path.append(os.path.dirname(__file__))

from matcher import run_matching, ROLES_DB
from resume_parser import parse_resume, parse_job_description
from rl_engine import generate_roadmap, update_rl_from_feedback
from database import init_db, save_session, get_all_sessions, save_rl_feedback, clear_all_sessions

app = Flask(__name__)
CORS(app)

# Initialize database on startup
init_db()

@app.route('/api/analyze', methods=['POST'])
def analyze():
    try:
        if 'resume' not in request.files:
            return jsonify({'error': 'No resume uploaded'}), 400

        resume_file = request.files['resume']
        jd_text = request.form.get('jd_text', '')
        role_key = request.form.get('role', 'backend_developer')

        # 1. Parse Data
        resume_data = parse_resume(resume_file.read())
        jd_data = parse_job_description(jd_text)
        
        # 2. Set Locked Weights
        locked_weights = {
            'skills': 0.60,
            'experience': 0.30,
            'extras': 0.10
        }

        # 3. Run Matching
        match_result = run_matching(resume_data, jd_data, role_key, weights=locked_weights)

        # 4. GENERATE THE RL ROADMAP (The Missing Fix)
        # This takes the gaps identified and uses RL Q-values to prioritize learning
        roadmap = generate_roadmap(
            match_result['critical_gaps'], 
            match_result['major_gaps'], 
            match_result['minor_gaps'], 
            role_key
        )

        # 5. Save session to Database
        session_id = save_session(role_key, match_result['match_percentage'], match_result['critical_gaps'])

        # 6. Return comprehensive data to Frontend
        return jsonify({
            'session_id': session_id,
            'match_percentage': match_result['match_percentage'],
            'technical_score': match_result['technical_score'],
            'soft_score': match_result['soft_score'],
            'domain_score': match_result['domain_score'],
            'tools_score': match_result['tools_score'],
            'critical_gaps': match_result['critical_gaps'],
            'major_gaps': match_result['major_gaps'],
            'minor_gaps': match_result['minor_gaps'],
            'matched_skills': match_result['matched_skills'],
            'roadmap': roadmap,  # This is what the frontend roadmap-list needs
            'resume_data': resume_data
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@app.route('/api/sessions', methods=['DELETE'])
def clear_sessions():
    """Endpoint to wipe all history"""
    try:
        clear_all_sessions()
        return jsonify({'message': 'History cleared successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@app.route('/api/feedback', methods=['POST'])
def feedback():
    """RL feedback endpoint - called when user returns for second analysis"""
    try:
        data = request.json
        session_id = data.get('session_id')
        role = data.get('role')
        previous_gaps = data.get('previous_gaps', [])
        current_gaps = data.get('current_gaps', [])

        # Update RL model based on improvement
        update_rl_from_feedback(role, previous_gaps, current_gaps)

        # Calculate improvement score
        filled = len([g for g in previous_gaps if g not in current_gaps])
        improvement = (filled / len(previous_gaps) * 100) if previous_gaps else 0

        save_rl_feedback(
            session_id, role, previous_gaps, [], improvement
        )

        return jsonify({
            'improvement_score': round(improvement, 1),
            'skills_filled': filled,
            'total_gaps': len(previous_gaps)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sessions', methods=['GET'])
def sessions():
    """Get all past sessions for dashboard"""
    try:
        rows = get_all_sessions()
        result = []
        for row in rows:
            result.append({
                'id': row[0],
                'timestamp': row[1],
                'target_role': row[2],
                'match_percentage': row[5],
                'technical_score': row[6],
                'soft_score': row[7],
                'domain_score': row[8],
                'tools_score': row[9]
            })
        return jsonify({'sessions': result})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/predict_fit', methods=['POST'])
def predict_fit():
    """Evaluates a single resume against ALL available roles."""
    try:
        if 'resume' not in request.files:
            return jsonify({'error': 'No resume file provided'}), 400

        resume_file = request.files['resume']
        pdf_bytes = resume_file.read()
        resume_data = parse_resume(pdf_bytes)

        fit_results = []
        
        # Loop through all roles in roles.json
        for role_key, role_info in ROLES_DB.items():
            # Dynamically generate a JD based on the role's ideal skills
            ideal_skills = role_info.get('must_have', []) + role_info.get('good_to_have', []) + role_info.get('soft_skills', [])
            fake_jd_text = " ".join(ideal_skills)
            
            jd_data = parse_job_description(fake_jd_text)
            match_result = run_matching(resume_data, jd_data, role_key)

            fit_results.append({
                'role_key': role_key,
                'title': role_info.get('title', role_key.replace('_', ' ').title()),
                'match_percentage': match_result['match_percentage'],
                'critical_gaps': match_result['critical_gaps'],
                'technical_score': match_result['technical_score']
            })

        # Sort to find the highest match percentage
        fit_results.sort(key=lambda x: x['match_percentage'], reverse=True)

        return jsonify({
            'best_fit': fit_results[0],
            'runner_ups': fit_results[1:4], # Top 3 alternatives
            'resume_data': {
                'skills': resume_data['skills'],
                'experience_years': resume_data['experience_years'],
                'education': resume_data['education']
            }
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/analyze_bulk', methods=['POST'])
def analyze_bulk():
    
    """HR Endpoint: Ranks multiple resumes using Dynamic Weights."""
    try:
        resumes = request.files.getlist('resumes')
        jd_text = request.form.get('jd_text', '')
        role_key = request.form.get('role', 'backend_developer')
        
        weights = {
            'skills': float(request.form.get('weight_skills', 50)) / 100,
            'experience': float(request.form.get('weight_exp', 30)) / 100,
            'extras': float(request.form.get('weight_extras', 20)) / 100
        }

        if not resumes or not jd_text:
            return jsonify({'error': 'Missing resumes or job description'}), 400

        jd_data = parse_job_description(jd_text)
        candidates = []

        for resume_file in resumes:
            filename = resume_file.filename
            pdf_bytes = resume_file.read()
            resume_data = parse_resume(pdf_bytes)
            
            match_result = run_matching(resume_data, jd_data, role_key, weights=weights)

            candidates.append({
                'candidate_name': filename.replace('.pdf', ''), 
                'match_percentage': match_result['match_percentage'],
                'experience_years': resume_data['experience_years'],
                'critical_gaps': len(match_result['critical_gaps']),
                'top_missing': match_result['critical_gaps'][:3] # Quick glance for HR
            })

        # Rank candidates from best to worst
        candidates.sort(key=lambda x: x['match_percentage'], reverse=True)

        return jsonify({
            'target_role': role_key,
            'total_candidates': len(candidates),
            'leaderboard': candidates
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'running', 'message': 'Skill Gap Analyzer API is live'})

if __name__ == '__main__':
    # ADD THIS LINE: This forces the database to build its tables before the server turns on!
    init_db() 
    
    # Your existing app.run line
    app.run(debug=True, port=5000)