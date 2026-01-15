import sqlite3
import pandas as pd
import streamlit as st
import datetime
import uuid
import json

DB_FILE = "workout_data.db"

def get_connection():
    try:
        conn = sqlite3.connect(DB_FILE, check_same_thread=False)
        return conn
    except Exception as e:
        return None

def init_db():
    """Initializes the SQLite database with a simplified schema."""
    conn = get_connection()
    if not conn:
        return False, "Could not connect to SQLite Database."
    
    try:
        cur = conn.cursor()
        
        # Enable Foreign Keys
        cur.execute("PRAGMA foreign_keys = ON;")
        
        # 1. Users Meta Table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users_meta (
                user_id TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                height REAL,
                weight REAL,
                age INTEGER,
                gender TEXT,
                goal TEXT,
                frequency INTEGER,
                experience_level TEXT
            );
        """)
        
        # Schema Migration: Add columns if they don't exist (for existing DBs)
        try: 
            cur.execute("ALTER TABLE users_meta ADD COLUMN age INTEGER")
        except: pass
        try: 
            cur.execute("ALTER TABLE users_meta ADD COLUMN gender TEXT")
        except: pass
        try: 
            cur.execute("ALTER TABLE users_meta ADD COLUMN goal TEXT")
        except: pass
        try: 
            cur.execute("ALTER TABLE users_meta ADD COLUMN frequency INTEGER")
        except: pass
        try: 
            cur.execute("ALTER TABLE users_meta ADD COLUMN experience_level TEXT")
        except: pass
        try: 
            cur.execute("ALTER TABLE users_meta ADD COLUMN current_program TEXT DEFAULT 'Program A'")
        except: pass
        try: 
            cur.execute("ALTER TABLE users_meta ADD COLUMN program_start_date DATE")
        except: pass
        
        # 2. Exercises Master Table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS exercises_master (
                exercise_id TEXT PRIMARY KEY,
                name_kr TEXT NOT NULL,
                target_muscle TEXT
            );
        """)
        
        # 3. Workout Logs Table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS workout_logs (
                log_id TEXT PRIMARY KEY,
                user_id TEXT REFERENCES users_meta(user_id),
                exercise_id TEXT REFERENCES exercises_master(exercise_id),
                program_name TEXT DEFAULT 'Program A',
                date DATE DEFAULT CURRENT_DATE,
                weight REAL,
                reps INTEGER,
                sets INTEGER,
                rest_seconds INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # 4. User Programs Table (Custom Routines)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_programs (
                program_id TEXT PRIMARY KEY,
                user_id TEXT REFERENCES users_meta(user_id),
                program_name TEXT NOT NULL,
                routine_data JSON,
                is_active BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Migration for workout_logs
        try: 
            cur.execute("ALTER TABLE workout_logs ADD COLUMN program_name TEXT DEFAULT 'Program A'")
        except: pass
        try:
            cur.execute("ALTER TABLE workout_logs ADD COLUMN rest_seconds INTEGER")
        except: pass
        
        conn.commit()
        cur.close()
        conn.close()
        return True, "Database initialized successfully (SQLite)"
    except Exception as e:
        return False, str(e)

def save_workout_log(log_data):
    conn = get_connection()
    if not conn:
        return False, "No Connection"
    
    try:
        cur = conn.cursor()
        dummy_user_uuid = "user-001" 
        
        # Check current program
        # Priority: Log Data > User Profile > Default
        program_name = log_data.get('Program')
        if not program_name:
             cur.execute("SELECT current_program FROM users_meta WHERE user_id = ?", (dummy_user_uuid,))
             row = cur.fetchone()
             if row and row[0]:
                 program_name = row[0]
             else:
                 program_name = "Program A"
        
        # Insert Exercise
        ex_name = log_data['Exercise']
        ex_id = ex_name.replace(" ", "_").upper()[:50]
        
        cur.execute("""
            INSERT OR IGNORE INTO exercises_master (exercise_id, name_kr, target_muscle)
            VALUES (?, ?, ?)
        """, (ex_id, ex_name, log_data['Major Group']))
        
        # Insert Log
        log_id = str(uuid.uuid4())
        log_date = log_data.get('Date', datetime.date.today())
        
        cur.execute("""
            INSERT INTO workout_logs (log_id, user_id, exercise_id, program_name, date, weight, reps, sets, rest_seconds)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (log_id, dummy_user_uuid, ex_id, program_name, log_date, log_data['Lift Weight'], log_data['Reps'], log_data['Sets'], log_data.get('Rest', 0)))
        
        conn.commit()
        conn.close()
        return True, log_id
    except Exception as e:
        return False, str(e)

def get_workout_history(program_filter=None):
    conn = get_connection()
    if not conn: return pd.DataFrame()
        
    try:
        query = """
            SELECT 
                l.log_id,
                l.created_at,
                l.date, 
                e.target_muscle as "Muscle Group",
                e.name_kr as "Exercise",
                l.program_name as "Program",
                (l.weight * l.reps * l.sets) as volume,
                l.weight as max_weight,
                l.reps as reps,
                l.sets as sets,
                l.rest_seconds as rest_seconds
            FROM workout_logs l
            JOIN exercises_master e ON l.exercise_id = e.exercise_id
        """
        params = []
        if program_filter:
            query += " WHERE l.program_name = ?"
            params.append(program_filter)
            
        # Deterministic sort: Date DESC, CreatedAt DESC
        query += " ORDER BY l.date DESC, l.created_at DESC"
        
        df = pd.read_sql(query, conn, params=params)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date']).dt.date
            # log_id is UUID string, keep as is
            
        conn.close()
        return df
    except Exception as e:
        return pd.DataFrame()

def delete_workout_log(log_id):
    conn = get_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM workout_logs WHERE log_id = ?", (log_id,))
        conn.commit()
        conn.close()
        return True
    except: return False

def update_workout_log(log_id, field, value):
    conn = get_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        # Allowlist fields to prevent SQL injection
        allowed_fields = {'date', 'weight', 'reps', 'sets', 'program_name', 'rest_seconds'}
        if field not in allowed_fields: return False
        
        query = f"UPDATE workout_logs SET {field} = ? WHERE log_id = ?"
        cur.execute(query, (value, log_id))
        conn.commit()
        conn.close()
        return True
    except: return False

def update_workout_log_entry(log_id, updates):
    """Updates multiple fields of a log entry."""
    conn = get_connection()
    if not conn: return False, "No DB"
    try:
        cur = conn.cursor()
        allowed = {'weight', 'reps', 'sets', 'rest_seconds'}
        
        # Filter updates
        valid_updates = {k: v for k, v in updates.items() if k in allowed}
        if not valid_updates: return False, "No valid fields"
        
        # Build Query
        clauses = [f"{k} = ?" for k in valid_updates.keys()]
        values = list(valid_updates.values())
        values.append(log_id)
        
        query = f"UPDATE workout_logs SET {', '.join(clauses)} WHERE log_id = ?"
        cur.execute(query, values)
        conn.commit()
        conn.close()
        return True, "Updated"
    except Exception as e:
        return False, str(e)

def update_user_profile(user_id, profile_data):
    conn = get_connection()
    if not conn: return False, "No Connection"
    
    try:
        cur = conn.cursor()
        # Update existing fields or insert new
        # We use INSERT OR REPLACE which might overwrite created_at, but for now it's fine or we use UPDATE.
        # Let's use UPDATE since we assume user exists from save_workout_log or we create them now.
        
        # Check if user exists first
        cur.execute("SELECT 1 FROM users_meta WHERE user_id = ?", (user_id,))
        exists = cur.fetchone()
        
        if exists:
            cur.execute("""
                UPDATE users_meta 
                SET age=?, gender=?, goal=?, frequency=?, experience_level=?, height=?, weight=?
                WHERE user_id=?
            """, (
                profile_data.get('Age'), 
                profile_data.get('Gender'), 
                profile_data.get('Goal'), 
                profile_data.get('Frequency'),
                profile_data.get('Experience'),
                profile_data.get('Height'),
                profile_data.get('Weight'),
                user_id
            ))
        else:
            cur.execute("""
                INSERT INTO users_meta (user_id, age, gender, goal, frequency, experience_level, height, weight)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                profile_data.get('Age'), 
                profile_data.get('Gender'), 
                profile_data.get('Goal'), 
                profile_data.get('Frequency'),
                profile_data.get('Experience'),
                profile_data.get('Height'),
                profile_data.get('Weight')
            ))
            
        conn.commit()
        cur.close()
        conn.close()
        return True, "Profile Updated"
    except Exception as e:
        return False, str(e)

def get_user_profile(user_id):
    conn = get_connection()
    if not conn: return None
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users_meta WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        conn.close()
        
        if row:
            # Map tuple to dict (based on schema order or description)
            # Schema: user_id, created_at, height, weight, age, gender, goal, frequency, experience_level
            # Ideally use row_factory or pandas for robustness
            cols = [d[0] for d in cur.description]
            return dict(zip(cols, row))
        return None
    except:
        return None

def save_user_program(user_id, program_name, routine_data, is_active=False):
    """Saves a custom routine to the database."""
    conn = get_connection()
    if not conn: return False, "No DB"
    
    try:
        cur = conn.cursor()
        
        # If setting as active, deactivate others
        if is_active:
            cur.execute("UPDATE user_programs SET is_active = 0 WHERE user_id = ?", (user_id,))
            
        program_id = str(uuid.uuid4())
        json_data = json.dumps(routine_data, ensure_ascii=False)
        
        cur.execute("""
            INSERT INTO user_programs (program_id, user_id, program_name, routine_data, is_active)
            VALUES (?, ?, ?, ?, ?)
        """, (program_id, user_id, program_name, json_data, 1 if is_active else 0))
        
        conn.commit()
        conn.close()
        return True, program_id
    except Exception as e:
        return False, str(e)

def get_user_programs(user_id):
    """Returns list of programs for the user."""
    conn = get_connection()
    if not conn: return []
    
    try:
        df = pd.read_sql("SELECT * FROM user_programs WHERE user_id = ? ORDER BY created_at DESC", conn, params=(user_id,))
        if df.empty: return []
        
        # Parse JSON
        programs = []
        for _, row in df.iterrows():
            try:
                data = json.loads(row['routine_data'])
                programs.append({
                    'program_id': row['program_id'],
                    'program_name': row['program_name'],
                    'routine': data,
                    'is_active': bool(row['is_active']),
                    'created_at': row['created_at']
                })
            except: continue
            
        conn.close()
        return programs
    except:
        return []

def get_active_program_data(user_id):
    """Returns the routine dict of the active program, or None."""
    progs = get_user_programs(user_id)
    for p in progs:
        if p['is_active']:
            return p['routine']
    return None
