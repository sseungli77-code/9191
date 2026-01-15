import database
import streamlit as st

# Force init to be sure
database.init_db()
conn = database.get_connection()
if conn:
    cur = conn.cursor()
    cur.execute("DELETE FROM workout_logs") # Clear all for now as single user demo
    conn.commit()
    conn.close()
    print("Database cleared successfully.")
