import sqlite3
import uuid
import datetime
import random

def generate_mock_data():
    conn = sqlite3.connect('workout_data.db')
    cur = conn.cursor()
    
    user_id = "user-001"
    program_name = "Program A"
    
    # Clear existing logs for a clean demo
    # cur.execute("DELETE FROM workout_logs")
    
    start_date = datetime.date.today() - datetime.timedelta(days=30)
    
    exercises = [
        {"name": "Bench Press", "muscle": "가슴 (Chest)", "base_weight": 60},
        {"name": "Squat", "muscle": "하체 (Legs)", "base_weight": 80},
        {"name": "Overhead Press", "muscle": "팔 (Arms)", "base_weight": 40}
    ]
    
    print("Generating 4 weeks of data...")
    
    for i in range(30):
        current_date = start_date + datetime.timedelta(days=i)
        
        # Train every other day
        if i % 2 == 0:
            # Pick an exercise focus
            ex = exercises[i % 3] 
            
            # Progressive Overload Simulation
            # Week 1-2: Base Weight
            # Week 3-4: +5kg
            progression = 0
            if i > 14: progression = 5
            
            weight = ex['base_weight'] + progression
            
            # Randomize reps/sets slightly
            reps = 10
            sets = 4
            
            # Simulate "Strong Day" occasionally (triggering AI rec)
            if i > 25: 
                reps = 12 # 2 reps over target -> Should trigger +2.5kg rec
            
            log_id = str(uuid.uuid4())
            ex_id = ex['name'].replace(" ", "_").upper()[:50]
            
            # Ensure exercise exists
            cur.execute("INSERT OR IGNORE INTO exercises_master (exercise_id, name_kr, target_muscle) VALUES (?, ?, ?)", 
                        (ex_id, ex['name'], ex['muscle']))
            
            # Insert Log
            cur.execute("""
                INSERT INTO workout_logs (log_id, user_id, exercise_id, program_name, date, weight, reps, sets)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (log_id, user_id, ex_id, program_name, current_date, weight, reps, sets))
            
            print(f"Logged: {ex['name']} {weight}kg x {reps} on {current_date}")

    conn.commit()
    conn.close()
    print("Mock Data Generation Complete!")

if __name__ == "__main__":
    generate_mock_data()
