import sqlite3
import pandas as pd

conn = sqlite3.connect('workout_data.db')
print("--- Exercises ---")
print(pd.read_sql("SELECT * FROM exercises_master", conn))

print("\n--- Workout Logs (Summary) ---")
try:
    print(pd.read_sql("SELECT program_name, count(*) as count FROM workout_logs GROUP BY program_name", conn))
except:
    print("Could not group by program_name")

print("\n--- Workout Logs (First 5) ---")
print(pd.read_sql("SELECT * FROM workout_logs LIMIT 5", conn))

conn.close()
