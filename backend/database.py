import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'db', 'sessions.db')

def init_db():
    # ADD THIS LINE: This forces Python to create the 'db' folder if it doesn't exist
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Sessions table - stores every analysis
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            target_role TEXT,
            resume_skills TEXT,
            jd_skills TEXT,
            match_percentage REAL,
            technical_score REAL,
            soft_score REAL,
            domain_score REAL,
            tools_score REAL,
            critical_gaps TEXT,
            major_gaps TEXT,
            minor_gaps TEXT,
            roadmap TEXT
        )
    ''')

    # RL table - stores what worked
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rl_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            role TEXT,
            gap_profile TEXT,
            roadmap_given TEXT,
            improvement_score REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        )
    ''')

    # RL model table - stores learned Q values
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rl_model (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            gap_signature TEXT,
            skill TEXT,
            q_value REAL,
            times_recommended INTEGER DEFAULT 0,
            times_successful INTEGER DEFAULT 0,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
# HR Campaigns table - tracks bulk screening events
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS hr_campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            target_role TEXT,
            candidates_screened INTEGER
        )
    ''')

    conn.commit()
    conn.close()
    
import sqlite3
import json
from datetime import datetime

def save_session(role_key, match_percentage, critical_gaps):
    """Saves the analysis session to the database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # We convert the list of gaps into a JSON string so SQLite can store it easily
    import json
    gaps_json = json.dumps(critical_gaps)
    
    # Notice we changed 'role' to 'target_role' to match your advanced database!
    # We also removed timestamp because your database automatically generates it (DEFAULT CURRENT_TIMESTAMP)
    cursor.execute('''
        INSERT INTO sessions (target_role, match_percentage, critical_gaps)
        VALUES (?, ?, ?)
    ''', (role_key, match_percentage, gaps_json))
    
    session_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return session_id

def get_sessions_by_role(role):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM sessions WHERE target_role = ? ORDER BY timestamp DESC
    ''', (role,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def save_rl_feedback(session_id, role, gap_profile, roadmap_given, improvement_score):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO rl_feedback (session_id, role, gap_profile, roadmap_given, improvement_score)
        VALUES (?, ?, ?, ?, ?)
    ''', (session_id, role, json.dumps(gap_profile), json.dumps(roadmap_given), improvement_score))
    conn.commit()
    conn.close()

def get_rl_model(role, skill):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM rl_model WHERE role = ? AND skill = ?
    ''', (role, skill))
    row = cursor.fetchone()
    conn.close()
    return row

def update_rl_model(role, skill, q_value, success):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    existing = get_rl_model(role, skill)
    if existing:
        cursor.execute('''
            UPDATE rl_model 
            SET q_value = ?, 
                times_recommended = times_recommended + 1,
                times_successful = times_successful + ?,
                last_updated = CURRENT_TIMESTAMP
            WHERE role = ? AND skill = ?
        ''', (q_value, 1 if success else 0, role, skill))
    else:
        cursor.execute('''
            INSERT INTO rl_model (role, skill, q_value, times_recommended, times_successful)
            VALUES (?, ?, ?, 1, ?)
        ''', (role, skill, q_value, 1 if success else 0))
    conn.commit()
    conn.close()

def get_all_sessions():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM sessions ORDER BY timestamp DESC')
    rows = cursor.fetchall()
    conn.close()
    return rows
def clear_all_sessions():
    """Deletes all records from the sessions and rl_feedback tables"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM sessions')
    cursor.execute('DELETE FROM rl_feedback')
    conn.commit()
    conn.close()
    return True