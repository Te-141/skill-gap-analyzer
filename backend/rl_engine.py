import json
import os
from database import get_rl_model, update_rl_model, get_sessions_by_role

# Learning rate and discount factor for Q-learning
ALPHA = 0.1  # Learning rate
GAMMA = 0.9  # Discount factor
EPSILON = 0.2  # Exploration rate

# Resource database - maps skills to learning resources
RESOURCES = {
    "python": {"url": "https://www.learnpython.org", "platform": "LearnPython", "time": "4 weeks"},
    "machine learning": {"url": "https://www.coursera.org/learn/machine-learning", "platform": "Coursera", "time": "11 weeks"},
    "deep learning": {"url": "https://www.deeplearning.ai", "platform": "DeepLearning.AI", "time": "8 weeks"},
    "sql": {"url": "https://www.sqltutorial.org", "platform": "SQL Tutorial", "time": "2 weeks"},
    "react": {"url": "https://react.dev/learn", "platform": "React Docs", "time": "4 weeks"},
    "javascript": {"url": "https://javascript.info", "platform": "JavaScript.info", "time": "6 weeks"},
    "typescript": {"url": "https://www.typescriptlang.org/docs", "platform": "TypeScript Docs", "time": "2 weeks"},
    "docker": {"url": "https://docs.docker.com/get-started", "platform": "Docker Docs", "time": "2 weeks"},
    "kubernetes": {"url": "https://kubernetes.io/docs/tutorials", "platform": "Kubernetes Docs", "time": "3 weeks"},
    "aws": {"url": "https://aws.amazon.com/training/free", "platform": "AWS Training", "time": "6 weeks"},
    "tensorflow": {"url": "https://www.tensorflow.org/tutorials", "platform": "TensorFlow", "time": "4 weeks"},
    "pytorch": {"url": "https://pytorch.org/tutorials", "platform": "PyTorch", "time": "4 weeks"},
    "pandas": {"url": "https://pandas.pydata.org/docs/getting_started", "platform": "Pandas Docs", "time": "2 weeks"},
    "numpy": {"url": "https://numpy.org/learn", "platform": "NumPy Docs", "time": "1 week"},
    "git": {"url": "https://learngitbranching.js.org", "platform": "Learn Git Branching", "time": "1 week"},
    "linux": {"url": "https://linuxjourney.com", "platform": "Linux Journey", "time": "3 weeks"},
    "flask": {"url": "https://flask.palletsprojects.com/tutorial", "platform": "Flask Docs", "time": "1 week"},
    "django": {"url": "https://docs.djangoproject.com/en/stable/intro/tutorial01", "platform": "Django Docs", "time": "3 weeks"},
    "nodejs": {"url": "https://nodejs.org/en/learn/getting-started/introduction-to-nodejs", "platform": "Node.js Docs", "time": "3 weeks"},
    "mongodb": {"url": "https://learn.mongodb.com", "platform": "MongoDB University", "time": "2 weeks"},
    "postgresql": {"url": "https://www.postgresqltutorial.com", "platform": "PostgreSQL Tutorial", "time": "2 weeks"},
    "figma": {"url": "https://www.figma.com/resources/learn-design", "platform": "Figma Learn", "time": "2 weeks"},
    "communication": {"url": "https://www.coursera.org/learn/wharton-communication-skills", "platform": "Coursera", "time": "4 weeks"},
    "leadership": {"url": "https://www.coursera.org/learn/leading-teams", "platform": "Coursera", "time": "4 weeks"},
    "agile": {"url": "https://www.atlassian.com/agile", "platform": "Atlassian", "time": "1 week"},
    "scrum": {"url": "https://www.scrum.org/resources/what-is-scrum", "platform": "Scrum.org", "time": "1 week"},
    "tableau": {"url": "https://www.tableau.com/learn/training", "platform": "Tableau Training", "time": "3 weeks"},
    "power bi": {"url": "https://learn.microsoft.com/en-us/power-bi", "platform": "Microsoft Learn", "time": "3 weeks"},
    "scikit-learn": {"url": "https://scikit-learn.org/stable/tutorial", "platform": "Scikit-learn Docs", "time": "3 weeks"},
    "html": {"url": "https://developer.mozilla.org/en-US/docs/Learn/HTML", "platform": "MDN Web Docs", "time": "2 weeks"},
    "css": {"url": "https://developer.mozilla.org/en-US/docs/Learn/CSS", "platform": "MDN Web Docs", "time": "2 weeks"},
    "rest api": {"url": "https://restfulapi.net", "platform": "RESTful API", "time": "1 week"},
    "graphql": {"url": "https://graphql.org/learn", "platform": "GraphQL Docs", "time": "2 weeks"},
    "microservices": {"url": "https://microservices.io", "platform": "Microservices.io", "time": "3 weeks"},
    "terraform": {"url": "https://developer.hashicorp.com/terraform/tutorials", "platform": "HashiCorp Learn", "time": "2 weeks"},
    "jenkins": {"url": "https://www.jenkins.io/doc/tutorials", "platform": "Jenkins Docs", "time": "2 weeks"},
    "ui/ux": {"url": "https://www.coursera.org/professional-certificates/google-ux-design", "platform": "Google UX Design", "time": "6 weeks"},
    "data analysis": {"url": "https://www.kaggle.com/learn/pandas", "platform": "Kaggle Learn", "time": "3 weeks"},
    "product management": {"url": "https://www.coursera.org/learn/uva-darden-digital-product-management", "platform": "Coursera", "time": "4 weeks"}
}

def get_default_resource(skill):
    """Return default resource if skill not in database"""
    return {
        "url": f"https://www.google.com/search?q=learn+{skill.replace(' ', '+')}",
        "platform": "Google Search",
        "time": "2-4 weeks"
    }

def calculate_q_value(times_recommended, times_successful):
    """Calculate Q value based on success rate"""
    if times_recommended == 0:
        return 0.5  # Default Q value for new skills
    success_rate = times_successful / times_recommended
    return round(success_rate, 3)

def get_skill_priority(skill, role, is_critical, is_major):
    """
    Get priority score for a skill using RL Q-values
    Higher Q value = higher priority in roadmap
    """
    rl_data = get_rl_model(role, skill)
    
    if rl_data:
        q_value = rl_data[4]  # q_value column
    else:
        q_value = 0.5  # Default

    # Base priority from gap severity
    if is_critical:
        base_priority = 1.0
    elif is_major:
        base_priority = 0.6
    else:
        base_priority = 0.3

    # RL adjusted priority
    final_priority = (base_priority * 0.7) + (q_value * 0.3)
    return round(final_priority, 3)

def generate_roadmap(critical_gaps, major_gaps, minor_gaps, role):
    """
    Generate prioritized learning roadmap using RL Q-values
    This is the core RL-driven decision making
    """
    roadmap = []

    # Process critical gaps first
    for skill in critical_gaps:
        priority = get_skill_priority(skill, role, True, False)
        resource = RESOURCES.get(skill.lower(), get_default_resource(skill))
        roadmap.append({
            "skill": skill,
            "severity": "critical",
            "priority_score": priority,
            "reason": f"Required skill missing — will likely reject application",
            "resource": resource["url"],
            "platform": resource["platform"],
            "estimated_time": resource["time"]
        })

    # Process major gaps
    for skill in major_gaps:
        priority = get_skill_priority(skill, role, False, True)
        resource = RESOURCES.get(skill.lower(), get_default_resource(skill))
        roadmap.append({
            "skill": skill,
            "severity": "major",
            "priority_score": priority,
            "reason": f"Strongly preferred skill — improves chances significantly",
            "resource": resource["url"],
            "platform": resource["platform"],
            "estimated_time": resource["time"]
        })

    # Process minor gaps
    for skill in minor_gaps:
        priority = get_skill_priority(skill, role, False, False)
        resource = RESOURCES.get(skill.lower(), get_default_resource(skill))
        roadmap.append({
            "skill": skill,
            "severity": "minor",
            "priority_score": priority,
            "reason": f"Bonus skill — helps stand out from other candidates",
            "resource": resource["url"],
            "platform": resource["platform"],
            "estimated_time": resource["time"]
        })

    # Sort by priority score — RL decides the order
    roadmap.sort(key=lambda x: x['priority_score'], reverse=True)

    return roadmap

def update_rl_from_feedback(role, previous_gaps, current_gaps):
    """
    Q-Learning update formula:
    Q(s,a) = Q(s,a) + alpha * (reward + gamma * max(Q(s')) - Q(s,a))
    
    State: gap profile
    Action: skill recommended
    Reward: 1 if gap filled, 0 if not
    """
    for skill in previous_gaps:
        was_filled = skill not in current_gaps
        reward = 1.0 if was_filled else 0.0

        existing = get_rl_model(role, skill)
        if existing:
            old_q = existing[4]
            times_rec = existing[5]
            times_suc = existing[6]
        else:
            old_q = 0.5
            times_rec = 0
            times_suc = 0

        # Q-learning update
        new_q = old_q + ALPHA * (reward + GAMMA * old_q - old_q)
        new_q = round(min(1.0, max(0.0, new_q)), 3)

        update_rl_model(role, skill, new_q, was_filled)

    return True