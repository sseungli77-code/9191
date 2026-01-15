import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import altair as alt
import database
import ai_engine
import importlib
importlib.reload(database)
importlib.reload(ai_engine)
import time
import datetime
import copy
import json

st.set_page_config(page_title="AI Scientist Trainer", layout="wide", initial_sidebar_state="expanded")

# Standard theme restored
# (Custom CSS removed per user request)

# --- Session State Config ---
if 'user_id' not in st.session_state:
    st.session_state['user_id'] = None
if 'page_state' not in st.session_state:
    st.session_state['page_state'] = 'LOGIN' # LOGIN, ONBOARDING, HISTORY_ENTRY, MAIN_APP

# Initialize DB
if 'db_init' not in st.session_state:
    success, msg = database.init_db()
    st.session_state['db_init'] = True
    if not success:
        st.error(f"DB Init Failed: {msg}")

# --- Global Objects ---
trainer = ai_engine.AIScientist()

# --- Global Sidebar (Logout & Debug) ---
# (Removed to prevent duplicates with main_application sidebar)


# --- Initial Definitions ---
def delete_log_callback(log_id):
    database.delete_workout_log(log_id)
    # st.rerun() is implied by button click usually, but explicit ensures refresh
    
@st.dialog("✏️ Edit Record")
def edit_workout_log(log_id, current_weight, current_reps, current_sets, current_rpe, exercise_name, date_str):
    st.caption(f"{exercise_name} on {date_str}")
    
    col_e1, col_e2, col_e3 = st.columns(3)
    new_weight = col_e1.number_input("Weight", value=float(current_weight), step=0.5)
    new_reps = col_e2.number_input("Reps", value=int(current_reps), step=1)
    new_sets = col_e3.number_input("Sets", value=int(current_sets), step=1)
    
    col_btn1, col_btn2 = st.columns(2)
    if col_btn1.button("💾 Update", type="primary", use_container_width=True):
         database.update_workout_log(log_id, 'weight', new_weight)
         database.update_workout_log(log_id, 'reps', new_reps)
         database.update_workout_log(log_id, 'sets', new_sets)
         st.session_state['selected_log_id'] = None
         st.rerun()
         
    if col_btn2.button("🗑️ Delete", type="secondary", use_container_width=True):
         database.delete_workout_log(log_id)
         st.session_state['selected_log_id'] = None
         st.rerun()

# --- Pages ---

def login_page():
    st.markdown("<h1 style='text-align: center; margin-top: 100px;'>🧬 AI 과학자 트레이너</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center;'>데이터 기반의 스마트한 근성장 파트너</p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1,1.2,1])
    with col2:
        st.write("")
        custom_id = st.text_input("사용자 ID 입력 (다른 계정 접속용)", value="user-001")
        
        # Mock Google Login Button
        if st.button("🔵 Sign in with Google / Custom ID", use_container_width=True):
            with st.spinner("접속 중..."):
                time.sleep(0.5)
                st.session_state['user_id'] = custom_id
                
                # Check if user data exists
                if database.get_user_profile(st.session_state['user_id']):
                     st.session_state['page_state'] = 'MAIN_APP'
                else:
                     st.session_state['page_state'] = 'ONBOARDING'
                st.rerun()

def onboarding_page():
    if st.button("⬅️ Back to Login"):
        st.session_state['user_id'] = None
        st.session_state['page_state'] = 'LOGIN'
        st.rerun()
        
    st.title("Welcome! Let's set up your profile.")
    st.subheader("What represents you best?")
    
    col1, col2 = st.columns(2)
    
    selected_type = st.radio("Choose your path:", ["🌱 Beginner (New Program)", "💪 Experienced (Existing Logs)"], horizontal=True)
    st.divider()
    
    with st.form("onboarding_form"):
        col_a, col_b = st.columns(2)
        with col_a:
            height = st.number_input("Height (cm)", value=175.0)
            weight = st.number_input("Weight (kg)", value=75.0)
            age = st.number_input("Age", min_value=10, max_value=100, value=25)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            
        with col_b:
            goal = st.selectbox("Main Goal", ["Hypertrophy (Muscle Growth)", "Strength (Power)", "Endurance"])
            frequency = st.slider("Workout Days per Week", 1, 7, 4)
            
            # Context specific inputs
            if "Experienced" in selected_type:
                st.info("ℹ️ As an experienced lifter, you will be asked to input your recent PRs or logs in the next step to tailor the program.")
            else:
                st.info("ℹ️ As a beginner, we will generate a foundational full-body or split routine for you immediately.")
        
        submitted = st.form_submit_button("🚀 Start My Journey")
        
        if submitted:
            # Save Profile
            profile_data = {
                "Height": height, "Weight": weight, "Age": age, "Gender": gender,
                "Goal": goal, "Frequency": frequency,
                "Experience": "Beginner" if "Beginner" in selected_type else "Experienced"
            }
            database.update_user_profile(st.session_state['user_id'], profile_data)
            
            if "Experienced" in selected_type:
                st.session_state['page_state'] = 'HISTORY_ENTRY'
            else:
                st.session_state['show_recommendation_toast'] = True
                st.session_state['page_state'] = 'MAIN_APP'
            st.rerun()

def history_entry_page():
    if st.button("⬅️ Back to Setup"):
        st.session_state['page_state'] = 'ONBOARDING'
        st.rerun()
        
    st.title("🏋️‍♂️ 과거 운동 기록 (Past History)")
    st.info("AI가 당신의 근력 수준을 파악할 수 있도록, 최근 수행한 운동 기록(PR 또는 수행 세트)을 1개 이상 입력해주세요.")
    
    col1, col2 = st.columns([1, 2])
    
    # Define Exercise Catalog (8-12 representative exercises per group)
    EXERCISE_CATALOG = {
        "가슴 (Chest)": [
            "벤치프레스", "인클라인 벤치프레스", "덤벨 프레스", "인클라인 덤벨 프레스", 
            "체스트 플라이", "펙덱 플라이", "케이블 크로스오버", "푸쉬업", 
            "딥스", "머신 체스트 프레스", "스미스머신 벤치프레스", "인클라인 머신 프레스"
        ],
        "등 (Back)": [
            "데드리프트", "바벨 로우", "덤벨 로우", "래트 풀다운", "시티드 케이블 로우", 
            "풀업", "친업", "티바 로우", "원암 덤벨 로우", "암 풀다운", "백 익스텐션", "머신 로우"
        ],
        "하체 (Legs)": [
            "스쿼트", "레그 프레스", "런지", "레그 익스텐션", "레그 컬", 
            "루마니안 데드리프트", "불가리안 스플릿 스쿼트", "핵 스쿼트", 
            "힙 쓰러스트", "카프 레이즈", "스텝업", "브이 스쿼트"
        ],
        "어깨 (Shoulders)": [
            "오버헤드 프레스", "덤벨 숄더 프레스", "사이드 레터럴 레이즈", "벤트오버 레터럴 레이즈", 
            "프론트 레이즈", "아놀드 프레스", "페이스 풀", "업라이트 로우", 
            "머신 숄더 프레스", "케이블 레터럴 레이즈", "리버스 펙덱 플라이", "슈러그"
        ],
        "팔 (Arms)": [
            "바벨 컬", "덤벨 컬", "해머 컬", "이지바 컬", "케이블 컬", "프리처 컬", 
            "트라이셉스 푸쉬다운", "오버헤드 익스텐션", "라잉 트라이셉스 익스텐션", "킥백"
        ]
    }
    
    with col1:
        # Date removed (Default to yesterday for history context, or let user pick? User said remove menu)
        # We will set date silently to Yesterday or Today. 
        # Actually user said "Move Major Group to Date menu position".
        major_group = st.selectbox("주요 부위 (Major Group)", list(EXERCISE_CATALOG.keys()))
        
        # Sub Group removed per request (Simplify)
        target_muscle = major_group # Fallback for database consistency
            
    with col2:
        exercise_col, weight_col = st.columns(2)
        # Selectbox instead of Text Input
        available_exercises = EXERCISE_CATALOG[major_group] + ["✨ 기타 (직접 입력)"]
        exercise_name_select = exercise_col.selectbox("운동 종목 (Exercise)", available_exercises)
        
        if exercise_name_select == "✨ 기타 (직접 입력)":
            exercise_name = exercise_col.text_input("운동 이름 입력", placeholder="예: 해머 스트렝스 로우")
        else:
            exercise_name = exercise_name_select
        
        lift_weight = weight_col.number_input("무게 (kg)", step=2.5, value=60.0)
            
        reps_col, sets_col = st.columns(2)
        reps = reps_col.number_input("반복수 (Reps)", min_value=1, value=10)
        sets = sets_col.number_input("세트수 (Sets)", min_value=1, value=3)
        
    if st.button("➕ 기록 추가 (Add Record)", use_container_width=True):
        final_exercise_name = exercise_name if exercise_name else target_muscle # Fallback
        
        log_entry = {
            "Height": 0, "Weight": 0,
            "Major Group": major_group,
            "Target Muscle": target_muscle,
            "Exercise": final_exercise_name,
            "Lift Weight": lift_weight,
            "Reps": reps,
            "Sets": sets,
            "Date": datetime.date.today() - datetime.timedelta(days=1) # Default to 'History' meaning past
        }
        success, msg = database.save_workout_log(log_entry)

        if success:
            st.toast(f"Added: {target_muscle} ({lift_weight}kg)", icon="✅")
        
    st.divider()
    
    # Show current history (Restored per user request)
    # Only show if there IS data, otherwise keep it clean
    today = datetime.date.today()
    df = database.get_workout_history()
    
    if not df.empty:
        st.subheader("📊 입력된 기록 목록 (Submitted Records)")
        st.caption("잘못 입력된 기록은 수정(✏️)하거나 삭제(🗑️)할 수 있습니다.")
        
        # Sort by Date DESC
        df_sorted = df.sort_values(['date', 'log_id'], ascending=[False, False]).reset_index(drop=True)
        
        # Header
        h1, h2, h3, h4 = st.columns([2, 3, 3, 2])
        h1.markdown("**날짜**")
        h2.markdown("**부위 / 운동**")
        h3.markdown("**기록 (무게x횟수x세트)**")
        h4.markdown("**관리**")
        st.divider()
        
        for i, row in df_sorted.iterrows():
            with st.container():
                c1, c2, c3, c4 = st.columns([2, 3, 3, 2])
                
                # Date
                c1.text(str(row['date']))
                
                # Exercise
                c2.markdown(f"**{row['Exercise']}**\n<span style='color:grey; font-size:0.8em'>{row['Muscle Group']}</span>", unsafe_allow_html=True)
                
                # Stats
                c3.text(f"{row['max_weight']}kg x {row['reps']}회 x {row['sets']}세트")
                
                # Actions
                bc1, bc2 = c4.columns(2)
                if bc1.button("✏️", key=f"hist_edit_{i}_{row['log_id']}"):
                    edit_workout_log(
                        row['log_id'], 
                        row['max_weight'], 
                        row['reps'], 
                        row['sets'], 
                        0, # RPE placeholder
                        row['Exercise'], 
                        str(row['date'])
                    )
                
                # Delete with Callback
                bc2.button("🗑️", key=f"hist_del_{i}_{row['log_id']}", on_click=delete_log_callback, args=(row['log_id'],))
                
                st.divider()
    
    col_finish, col_skip = st.columns([1, 1])
    with col_finish:
        if st.button("✅ 끝났어! 내 프로그램 생성해 (Generate)", type="primary", use_container_width=True):
            # Validation: Check if all 5 major groups are entered
            entered_groups = set(df['Muscle Group'].unique()) if not df.empty else set()
            required_groups = set(EXERCISE_CATALOG.keys())
            missing = required_groups - entered_groups
            
            if missing:
                 st.error(f"🚨 아직 입력되지 않은 부위가 있습니다!\n정확한 분석을 위해 다음 부위를 모두 입력해주세요:\n👉 {', '.join(missing)}")
            else:
                 st.session_state['page_state'] = 'PROGRAM_SELECTION'
                 st.rerun()
                 
    with col_skip:
        # Optional: Allow skipping validation for advanced users or testing
        if st.button("⏩ 건너뛰기 (Skip Validation)", type="secondary", use_container_width=True):
            st.warning("⚠️ 정확도가 떨어질 수 있습니다.")
            time.sleep(1)
            st.session_state['page_state'] = 'MAIN_APP'
            st.rerun()

def program_selection_page():
    st.title("🧩 AI 맞춤 프로그램 추천")
    st.success("회원님의 기록 분석이 완료되었습니다. 가장 적합한 프로그램을 선택해주세요.")
    
    user_id = st.session_state['user_id']
    user_profile = database.get_user_profile(user_id)
    history_df = database.get_workout_history()
    
    recommendations = trainer.get_program_recommendations(user_profile, history_df)
    
    col_opt1, col_opt2 = st.columns(2, gap="medium")
    
    for i, opt in enumerate(recommendations):
        col = col_opt1 if i == 0 else col_opt2
        with col:
             st.info(f"### {opt['title']}")
             st.markdown(f"**{opt['desc']}**")
             
             with st.expander("📅 주간 일정 미리보기 (Weekly Schedule)"):
                 for day_plan in opt['schedule']:
                     st.write(day_plan)
                     
             if st.button(f"🚀 이 프로그램 시작하기 ({opt['freq']}일/주)", key=f"sel_prog_{i}", type="primary" if i==0 else "secondary", use_container_width=True):
                 # Update Frequency if changed
                 if opt['freq'] != user_profile.get('frequency'):
                     database.update_user_profile(user_id, {'frequency': opt['freq']})
                 
                 st.session_state['show_recommendation_toast'] = True
                 st.session_state['page_state'] = 'MAIN_APP'
                 st.rerun()

# (Dialog moved to top)

# --- Dialog Function ---
@st.dialog("🏋️‍♂️ 전체 루틴 커스터마이징")
def routine_editor_dialog(user_profile, initial_data):
    st.caption("탭을 눌러 요일별 운동, 세트, 무게를 수정하세요.")
    
    # Initialize Helper
    trainer = ai_engine.AIScientist()
    freq = user_profile.get('frequency', 3)
    gender = user_profile.get('gender', 'Male')
    relevant_keys = trainer.get_dashboard_routines(freq, gender)
    
    if not initial_data: initial_data = trainer._get_routines(gender)
    
    # Deep Copy
    edit_snapshot = copy.deepcopy(initial_data)
    
    if not relevant_keys:
        st.error("설정된 분할이 없습니다.")
        return

    # Simplified Tab Names
    tabs = st.tabs([k.split('(')[0].strip() for k in relevant_keys])
    
    final_structure = {}
    
    for i, key in enumerate(relevant_keys):
        with tabs[i]:
            current_exs = edit_snapshot.get(key, [])
            
            # Normalize Data
            rows = []
            for item in current_exs:
                if isinstance(item, str):
                     rows.append({"Exercise": item, "Sets": 3, "Reps": "10-12", "Weight": 0.0})
                elif isinstance(item, dict):
                     rows.append({
                         "Exercise": item.get("Exercise", ""),
                         "Sets": item.get("Sets", 3),
                         "Reps": item.get("Reps", "10-12"),
                         "Weight": float(item.get("Weight", item.get("Target Weight", 0.0)))
                     })
            
            df = pd.DataFrame(rows)
            
            edited_df = st.data_editor(
                df,
                column_config={
                    "Exercise": st.column_config.TextColumn("운동명", required=True, width="medium"),
                    "Sets": st.column_config.NumberColumn("세트", min_value=1, step=1, width="small"),
                    "Reps": st.column_config.TextColumn("반복", width="small"),
                    "Weight": st.column_config.NumberColumn("kg", min_value=0.0, step=2.5, width="small")
                },
                num_rows="dynamic",
                use_container_width=True,
                key=f"dialog_editor_{i}",
                hide_index=True
            )
            
            # Collect
            final_structure[key] = [r for r in edited_df.to_dict('records') if r["Exercise"]]
            
    st.divider()
    col_save, col_close = st.columns(2)
    if col_save.button("💾 저장 (Save)", type="primary", use_container_width=True):
        try:
            save_name = f"Custom {datetime.date.today().strftime('%m/%d')}"
            database.save_user_program(user_profile['user_id'], save_name, final_structure, is_active=True)
            st.success("저장 완료!")
            time.sleep(0.5)
            st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")

    if col_close.button("닫기", use_container_width=True):
        st.rerun()

def main_application():
    # Show toast if just onboarded
    if st.session_state.get('show_recommendation_toast'):
        st.toast("Profile Saved! AI Program Generated.", icon="🤖")
        st.session_state['show_recommendation_toast'] = False

    custom_routine_data = None # Initialize for Scope Safety
    trainer = ai_engine.AIScientist() # Initialize AI Engine early for Sidebar access

    # Fetch User Profile
    user_profile = database.get_user_profile(st.session_state['user_id'])
    
    # --- Sidebar: Profile & Program Selector ---
    with st.sidebar:
        # 1. Header: Program Manager
        st.subheader("📂 프로그램 관리 (Program Manager)")
        
        # 2. Profile Info
        if user_profile:
            st.markdown(f"### 👤 {user_profile.get('experience_level', 'User')}")
            st.caption(f"목표: {user_profile.get('goal', 'N/A')}")
        
        # 3. Reset Profile Button
        if st.button("⬅️ 프로필 재설정 (Reset Profile)"):
             st.session_state['page_state'] = 'ONBOARDING'
             st.rerun()

        st.divider()

        # 4. Program Selection
        # Fetch User's Programs
        try:
            user_programs = database.get_user_programs(user_profile['user_id'])
        except: user_programs = []
        
        program_options = {"default": "🤖 AI 표준 (Default)"}
        active_prog_id = "default"
        
        for p in user_programs:
            label = f"{p['program_name']} ({p['created_at'][5:10]})"
            if p['is_active']: 
                label += " ✅"
                active_prog_id = p['program_id']
            program_options[p['program_id']] = label
            
        opt_keys = list(program_options.keys())
        default_idx = opt_keys.index(active_prog_id) if active_prog_id in opt_keys else 0
        
        selected_prog_id = st.selectbox(
            "프로그램 선택 (Select/History)", 
            opt_keys, 
            index=default_idx,
            format_func=lambda x: program_options[x]
        )
        
        # Resolve Routine Data logic
        if selected_prog_id != "default":
             prog_row = next((p for p in user_programs if p['program_id'] == selected_prog_id), None)
             if prog_row and prog_row['routine']: # Changed 'routine_data' to 'routine' as per get_user_programs return dict
                 custom_routine_data = prog_row['routine']

        # 5. Routine Editor
        if st.button("🛠️ 전체 루틴 편집기 열기 (Open Editor)", use_container_width=True):
             if custom_routine_data:
                 init_data = custom_routine_data
             else:
                 init_data = trainer._get_routines(user_profile['gender'])
             routine_editor_dialog(user_profile, init_data)

        st.divider()

        # 6. AI Report
        if st.button("📅 월간 AI 리포트 (Monthly Analysis)", use_container_width=True):
            st.session_state['page_state'] = 'MONTHLY_REPORT'
            st.rerun()

        st.write("") # Spacer

        # 7. User ID
        st.caption(f"사용자 ID: {st.session_state['user_id']}")
        
        # 8. Exit
        if st.button("🚪 초기화 및 나가기 (Reset & Exit)"):
            st.session_state.clear()
            st.rerun()

    st.title("AI Scientist Trainer")
    
    # --- Section 1: AI Personalized Program ---
    # --- Section 1: AI Personalized Program ---
    
    # --- Single Page Layout ---
    
    # 1. AI Program Section
    st.header("1️⃣ 📋 오늘의 루틴 (Today's Plan)")
    
    # Initialize AI
    # trainer initialized at top
    history_df = database.get_workout_history(program_filter=None) 
    
    # Day Selection
    day_options = {
        "Today": 0,
        "Tomorrow": 1,
        "Day After Tomorrow": 2,
        "In 3 Days": 3,
        "In 4 Days": 4,
        "In 5 Days": 5,
        "In 6 Days": 6
    }
    # --- Title & Header ---
    st.markdown("## 🧠 AI 과학자 트레이너")
    
    # Grid Layout
    col_main_left, col_main_right = st.columns([1.8, 1.2], gap="large")
    
    # --- LEFT COLUMN: TODAY'S ROUTINE ---
    # --- LEFT COLUMN: TODAY'S ROUTINE ---
    # --- LEFT COLUMN: TODAY'S ROUTINE ---
    with col_main_left:
        st.subheader("📅 루틴 스케줄 (Routine Schedule)")
        
        # Date Selector (7 Days)
        today = datetime.date.today()
        day_options = {}
        kr_days = ["월", "화", "수", "목", "금", "토", "일"]
        
        for i in range(30):
            d = today + datetime.timedelta(days=i)
            # Format: "1/15 (수)"
            label = f"{d.month}/{d.day} ({kr_days[d.weekday()]})"
            if i == 0: label += " - 오늘 (Today)"
            elif i == 1: label += " - 내일 (Tomorrow)"
            day_options[label] = i
            
        selected_day_label = st.selectbox("날짜 선택 (Date)", list(day_options.keys()), index=0)
        day_offset = day_options[selected_day_label]
        target_date = today + datetime.timedelta(days=day_offset) # context date
        
        # Generate Plan
        daily_plan = trainer.generate_program(user_profile, history_df, day_offset=day_offset, custom_routine=custom_routine_data)
        current_routine_name = daily_plan.get('Routine', '휴식 (Rest)')
        
        st.caption(f"**현재 상태:** 90%+ (최적) | **목표:** {daily_plan.get('Focus', 'Recovery')}")
        
        if "Exercises" in daily_plan and daily_plan["Exercises"]:
            ex_df = pd.DataFrame(daily_plan["Exercises"])
            # Rename for display
            ex_df = ex_df.rename(columns={
                "Exercise": "운동 종목", 
                "Sets": "세트", 
                "Reps": "반복", 
                "Weight": "중량",
                "Rest": "휴식"
            })
            st.dataframe(
                ex_df[['운동 종목', '세트', '반복', '중량']], 
                use_container_width=True, 
                hide_index=True,
                height=300
            )
        else:
            st.info("오늘은 휴식일입니다.")
            
        # Layout for Input (Moved to Bottom of Left Col as per flow)
        st.divider()
        st.subheader("📝 운동 기록 중 (LOGGING)")
        
        if "Exercises" in daily_plan and daily_plan["Exercises"]:
            # Extract Exercise Names
            plan_exercises = [ex['Exercise'] for ex in daily_plan["Exercises"]]
            
            # Form UI
            col_in1, col_in2 = st.columns([1, 1.5])
            with col_in1:
                selected_ex = st.selectbox("운동 선택", plan_exercises)
                
                # Get recommended details
                rec_data = next((item for item in daily_plan['Exercises'] if item['Exercise'] == selected_ex), {})
                rec_weight_val = float(rec_data.get('Weight', '20.0 kg').replace(' kg',''))
                rec_reps_val = int(rec_data.get('Reps', 10) if isinstance(rec_data.get('Reps', 10), int) else 10) # Simple fallback
            
            with col_in2:
                w_col, r_col = st.columns(2)
                lift_weight = w_col.number_input("중량 (kg)", value=rec_weight_val, step=2.5)
                reps = r_col.number_input("반복수", value=rec_reps_val, min_value=1)
                
            # --- TIMER LOGIC (Embedded here) ---
            if 'timer_status' not in st.session_state: st.session_state['timer_status'] = 'IDLE'
            
            timer_box = st.container()
            
            # Render based on State
            if st.session_state['timer_status'] == 'RUNNING':
                with timer_box:
                    st.warning("🔥 휴식 중입니다...")
                    
                    # JS Live Timer
                    last_timestamp = st.session_state['timer_start_time'] * 1000
                    timer_html = f"""
                    <div style="text-align: center; padding: 10px; background-color: #f0f2f6; border-radius: 10px; margin-bottom: 10px;">
                        <span id="timer_display" style="font-size: 32px; font-weight: bold; color: #ff4b4b;">0분 0초</span>
                        <script>
                            const startTime = {last_timestamp};
                            function updateTimer() {{
                                const now = Date.now();
                                const diff = Math.floor((now - startTime) / 1000);
                                const min = Math.floor(diff / 60);
                                const sec = diff % 60;
                                document.getElementById("timer_display").innerText = min + "분 " + sec + "초";
                            }}
                            setInterval(updateTimer, 1000);
                            updateTimer();
                        </script>
                    </div>
                    """
                    components.html(timer_html, height=80) 
                    
                    if st.button("⏹️ 휴식 끝 (저장 완료)", type="primary"):
                        duration = int(time.time() - st.session_state['timer_start_time'])
                        if st.session_state.get('pending_log_id'):
                            database.update_workout_log(st.session_state['pending_log_id'], 'rest_seconds', duration)
                            st.toast(f"휴식 {duration}초 저장!", icon="💾")
                        st.session_state['timer_status'] = 'IDLE'
                        st.session_state['pending_log_id'] = None
                        st.rerun()
                        
            elif st.session_state['timer_status'] == 'READY':
                with timer_box:
                    # 🩺 AI Science Coach (Real-time)
                    coach_msg = st.session_state.get('coach_message')
                    if coach_msg:
                         st.info(coach_msg) 
                    else:
                        # Fallback to old simple rec if no specific advice
                        last_ex = st.session_state.get('last_exercise_name')
                        last_w = st.session_state.get('last_weight')
                        if last_ex:
                             st.caption(f"이전 기록: {last_ex} {last_w}kg")

                    col_start, col_skip = st.columns([2,1])
                    if col_start.button("🚀 휴식 타이머 시작", type="primary"):
                        st.session_state['timer_status'] = 'RUNNING'
                        st.session_state['timer_start_time'] = time.time()
                        st.rerun()
                    if col_skip.button("건너뛰기"):
                        st.session_state['timer_status'] = 'IDLE'
                        st.session_state['coach_message'] = None # Clear
                        st.rerun()
                        
            else: # IDLE
                if st.button("✅ 세트 기록 & 휴식", type="primary", use_container_width=True):
                    # Save Log
                    log_entry = {
                        "Major Group": "Planned", "Target Muscle": "Planned",
                        "Exercise": selected_ex, "Lift Weight": lift_weight,
                        "Reps": reps, "Sets": 1, 
                        "Date": target_date, 
                        "Program": current_routine_name
                    }
                    success, result = database.save_workout_log(log_entry)
                    if success:
                        st.session_state['pending_log_id'] = result
                        st.session_state['timer_status'] = 'READY'
                        st.session_state['last_exercise_name'] = selected_ex
                        st.session_state['last_weight'] = lift_weight
                        
                        # --- AI COACHING ANALYSIS ---
                        # Fetch updated history to analyze the set just logged
                        try:
                            hist_curr = database.get_workout_history()
                            advice = trainer.get_realtime_advice(selected_ex, hist_curr)
                            st.session_state['coach_message'] = advice
                        except:
                            st.session_state['coach_message'] = None
                            
                        st.rerun()
        else:
            st.info("운동 계획이 없습니다.")

        # --- Display Session Logs ---
        st.divider()
        st.subheader(f"📋 {target_date.month}/{target_date.day} 운동 세션 (Session Log)")
        
        # Fetch Logs for Selected Date
        if not history_df.empty:
            # Filter by Target Date
            today_logs = history_df[history_df['date'] == target_date].sort_values('created_at', ascending=True).reset_index(drop=True)
            
            if not today_logs.empty:
                 for i, log in today_logs.iterrows():
                     with st.container():
                         c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
                         c1.markdown(f"**{i+1}. {log['Exercise']}**")
                         c2.text(f"{log['max_weight']}kg x {log['reps']}회")
                         rest_time = log.get('rest_seconds', 0)
                         c3.caption(f"휴식: {rest_time//60}분 {rest_time%60}초")
                         
                         if c4.button("🗑️", key=f"del_{log['log_id']}"):
                             database.delete_workout_log(log['log_id'])
                             st.rerun()
            else:
                st.caption("아직 기록된 세트가 없습니다.")
        
    # --- RIGHT COLUMN: INSIGHT & CHART ---
    with col_main_right:
        # 1. AI Insight Card
        st.subheader("🤖 AI 인사이트 (AI INSIGHT)")
        # Real-time Analysis of Graph/Data
        insight_msg = trainer.analyze_progression(daily_plan, history_df)
        st.info(insight_msg)
        
        st.divider()
        
        # 2. Workout Log Chart
        # 2. Workout Log Chart
        st.subheader(f"📈 {current_routine_name} 수행 추이 (Performance)")
        
        # Chart: Multi-Line (One Line per Exercise)
        # Strategy: Filter history by Exericse Names present in the current plan.
        # This solves "Legacy Data" mapping (Bench matches Bench) AND "Multi Display" (See all exercises).
        if not history_df.empty and "Exercises" in daily_plan:
            target_exercises = [ex['Exercise'] for ex in daily_plan['Exercises']]
            
            # Filter
            rel_df = history_df[history_df['Exercise'].isin(target_exercises)].copy()
            
            if rel_df.empty:
                 st.info(f"✨ '{current_routine_name}'에 포함된 운동들의 과거 기록이 없습니다.")
            else:
                st.caption("루틴에 포함된 운동별 중량(Max Weight) 변화를 보여줍니다.")
                
                # Aggregate: Max Weight per Date per Exercise
                chart_data = rel_df.groupby(['date', 'Exercise'])['max_weight'].max().reset_index()
                
                # Chart
                chart = alt.Chart(chart_data).mark_line(point=True).encode(
                    x=alt.X('date', title='날짜', axis=alt.Axis(format='%m/%d', labelAngle=0)),
                    y=alt.Y('max_weight', title='중량 (kg)', scale=alt.Scale(zero=False)),
                    color=alt.Color('Exercise', title='종목', legend=alt.Legend(orient='bottom', columns=2)),
                    tooltip=[alt.Tooltip('date', title='날짜', format='%Y-%m-%d'), 'Exercise', 'max_weight']
                ).properties(height=400).interactive()
                
                st.altair_chart(chart, use_container_width=True)
            
            # Context Table
            if not rel_df.empty:
                st.caption("최근 상세 기록:")
                st.dataframe(
                    rel_df[['date', 'Exercise', 'max_weight', 'reps', 'sets']].sort_values('date', ascending=False).head(5),
                    hide_index=True,
                    use_container_width=True
                )
        else:
            if history_df.empty:
                st.caption("아직 기록이 없습니다.")
            else:
                st.caption("이 루틴에 포함된 운동들의 과거 기록이 없습니다.")
    
    # Re-connect Input Form Logic (Original lines 345+)
    # We need to render the input form inside the Left Column's second container.
    # And Chart inside Right Column.
    
    # Let's stop at layout definition and proceed to move logic in next steps to avoid massive block replacement.
    # I will comment out the old layout lines 343+ temporarily or let them render below?
    # Better to Replace cleanly.
    
    # I'll return the basic grid structure and variables `col_main_left`, `col_main_right` 
    # and `daily_plan` so I can use them in subsequent code blocks.
    
    # Actually, I should probably rewrite the whole block 305-650 in chunks or one go.
    # It's large. Let's do it in chunks.
    # First chunk: The Grid Setup and Left Column (Plan View).
    
    return # Dummy return to stop execution flow here for tool, I will just output code.
    
    # REAL REPLACEMENT CONTENT BELOW


    # --- 2. Workout Logger Section ---
    st.header("2️⃣ 📝 운동 기록 (Log Workout)")
    
    if "Exercises" in daily_plan and daily_plan["Exercises"]:
        # Extract Exercise Names
        plan_exercises = [ex['Exercise'] for ex in daily_plan["Exercises"]]
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            date = st.date_input("날짜 (Date)")
            selected_ex = st.selectbox("운동 선택 (Select Exercise)", plan_exercises)
            
            # Get recommended details for selected exercise
            rec_data = next((item for item in daily_plan['Exercises'] if item['Exercise'] == selected_ex), {})
            rec_weight_val = float(rec_data.get('Weight', '20.0 kg').replace(' kg',''))
            rec_sets_val = int(rec_data.get('Sets', 4))
            
            # Try to parse Reps "8-12" -> 10
            try:
                rec_reps_str = str(rec_data.get('Reps', '10'))
                if '-' in rec_reps_str:
                    rec_reps_val = int(rec_reps_str.split('-')[1]) # Take upper bound? or avg
                else:
                    rec_reps_val = int(rec_reps_str)
            except:
                rec_reps_val = 10

        with col2:
            # Inputs pre-filled with recommendation
            weight_col, reps_col = st.columns(2)
            
            lift_weight = weight_col.number_input("중량 (kg)", value=rec_weight_val, step=2.5)
            # Default reps to recommended
            reps = reps_col.number_input("반복수 (Reps)", value=rec_reps_val, min_value=1)
            
            # Hidden fields for compatibility
            major_group = "Planned" 
            target_muscle = "Planned"
            exercise_name = selected_ex
            
    else:
        st.info("오늘은 계획된 운동이 없습니다. (휴식일)")
        exercise_name = None
        

    if exercise_name:
        # State Management
        if 'timer_status' not in st.session_state:
            st.session_state['timer_status'] = 'IDLE' # IDLE, READY, RUNNING
        if 'pending_log_id' not in st.session_state:
            st.session_state['pending_log_id'] = None
        if 'timer_start_time' not in st.session_state:
            st.session_state['timer_start_time'] = None

        timer_container = st.container()
        
        # --- STATE: RUNNING (Timer is ticking) ---
        if st.session_state['timer_status'] == 'RUNNING':
            last_timestamp = st.session_state['timer_start_time'] * 1000
            
            # JS Timer Display
            with timer_container:
                timer_html = f"""
                <div style="text-align: center; padding: 20px; background-color: #ffecec; border-radius: 10px; margin-bottom: 10px; border: 2px solid #ff4b4b;">
                    <span style="font-size: 18px; color: #555;">🔥 휴식 중...</span><br>
                    <span id="timer_display" style="font-size: 32px; font-weight: bold; color: #ff4b4b;">0분 0초</span>
                    <script>
                        const startTime = {last_timestamp};
                        function updateTimer() {{
                            const now = Date.now();
                            const diff = Math.floor((now - startTime) / 1000);
                            const min = Math.floor(diff / 60);
                            const sec = diff % 60;
                            document.getElementById("timer_display").innerText = min + "분 " + sec + "초";
                        }}
                        setInterval(updateTimer, 1000);
                        updateTimer();
                    </script>
                </div>
                """
                components.html(timer_html, height=120)
                
                if st.button("⏹️ 휴식 끝! (Stop & Save)", type="primary", use_container_width=True):
                    # Save Rest Time
                    duration = int(time.time() - st.session_state['timer_start_time'])
                    if st.session_state['pending_log_id']:
                        database.update_workout_log(st.session_state['pending_log_id'], 'rest_seconds', duration)
                        st.toast(f"휴식 {duration}초 저장 완료!", icon="💾")
                    
                    # Reset State
                    st.session_state['timer_status'] = 'IDLE'
                    st.session_state['pending_log_id'] = None
                    st.session_state['timer_start_time'] = None
                    st.rerun()

        # --- STATE: READY (Log saved, waiting to start rest) ---
        elif st.session_state['timer_status'] == 'READY':
            with timer_container:
                # AI Smart Rec
                last_ex = st.session_state.get('last_exercise_name')
                last_w = st.session_state.get('last_weight')
                
               # Generate Plan
        daily_plan = trainer.generate_program(user_profile, history_df, day_offset=day_offset)
        current_routine_name = daily_plan.get('Routine', '휴식 (Rest)')

        if "Exercises" in daily_plan:
            st.markdown(f"### 🔥 **{current_routine_name}**")
            
            # Simple Table
            disp_df = pd.DataFrame(daily_plan["Exercises"])
            st.dataframe(disp_df, hide_index=True, use_container_width=True)
            
            st.divider()
            
            # --- LOGGER ---
            st.subheader("📝 운동 기록 중 (LOGGING)")
            
            # 1. Select Exercise (From Today's Plan)
            plan_ex_names = [ex['운동 종목'] for ex in daily_plan['Exercises']]
            # Add option for custom if needed? User didn't ask here, but good to have
            
            c_in1, c_in2 = st.columns([2, 3])
            
            with c_in1:
                selected_ex = st.selectbox("운동 선택", plan_ex_names)
            
            with c_in2:
                # Find target for this exercise
                target_weight = 20.0
                target_reps = 10
                for ex in daily_plan['Exercises']:
                    if ex['운동 종목'] == selected_ex:
                         # Parse "60kg" -> 60.0
                         try: w = float(str(ex['중량']).replace('kg',''))
                         except: w = 20.0
                         target_weight = w
                         
                         # Parse "10-12" -> 10
                         try: r = int(str(ex['반복']).split('-')[0])
                         except: r = 10
                         target_reps = r
                         break
                         
                c_w, c_r = st.columns(2)
                in_weight = c_w.number_input("중량 (kg)", value=target_weight, step=2.5)
                in_reps = c_r.number_input("반복수", value=target_reps, step=1)
            
            if st.button("✅ 세트 기록 & 휴식", type="primary", use_container_width=True):
                # Save
                log_entry = {
                    "Height": 0, "Weight": 0,
                    "Major Group": "Hybrid", 
                    "Target Muscle": "Hybrid",
                    "Exercise": selected_ex,
                    "Lift Weight": in_weight,
                    "Reps": in_reps,
                    "Sets": 1, 
                    "Rest": 0, # handled by timer logic if needed
                    "Date": today,
                    "Program": current_routine_name # NEW: Context Aware Saving
                }
                success, result = database.save_workout_log(log_entry)
                
                if success:
                    # result is log_id now
                     # Fetch recent history for adaptive logic
                     try:
                         hist = database.get_workout_history()
                         # Filter specific exercise and sort
                         past_logs = hist[hist['Exercise'] == last_ex].sort_values(['date', 'log_id']).to_dict('records')
                     except: 
                         past_logs = []

                     rec_sec, rec_msg = trainer.get_rest_recommendation(last_ex, last_w, past_logs)
                     st.info(f"💡 **AI 휴식 가이드**: {rec_msg}")

                st.success("✅ 세트가 기록되었습니다! 휴식을 시작하시겠습니까?")
                
                col_start, col_skip = st.columns([2, 1])
                with col_start:
                    if st.button("🚀 휴식 타이머 시작 (Start Timer)", type="primary", use_container_width=True):
                        st.session_state['timer_status'] = 'RUNNING'
                        st.session_state['timer_start_time'] = time.time()
                        st.rerun()
                with col_skip:
                    if st.button("건너뛰기 (Skip)", use_container_width=True):
                        st.session_state['timer_status'] = 'IDLE'
                        st.session_state['pending_log_id'] = None
                        st.rerun()

        # --- STATE: IDLE (Input Form) ---
        else:
            # 1. Add Set Button
            if st.button("💾 세트 기록 (Record Set)", type="secondary", use_container_width=True):
                current_h = user_profile.get('height', 175) if user_profile else 175
                current_w = user_profile.get('weight', 75) if user_profile else 75
                
                log_entry = {
                    "Height": current_h, 
                    "Weight": current_w, 
                    "Major Group": major_group,
                    "Target Muscle": target_muscle,
                    "Exercise": exercise_name,
                    "Lift Weight": lift_weight,
                    "Reps": reps,
                    "Sets": 1, 
                    "Rest": 0, # Placeholder, updated later
                    "Date": date
                }
                success, result = database.save_workout_log(log_entry)
                
                if success:
                    # result is log_id now
                    st.session_state['pending_log_id'] = result
                    st.session_state['timer_status'] = 'READY'
                    st.session_state['last_exercise_name'] = exercise_name # Store for recommendation
                    st.session_state['last_weight'] = lift_weight
                    st.rerun()
                else:
                    st.error(f"저장 실패: {result}")


    # 2. Display Today's Session Log (Grouped)
    st.divider()
    st.subheader("📋 오늘의 운동 세션 (Today's Session)")
    
    # Fetch logs for selected date
    history_df = database.get_workout_history()
    
    if not history_df.empty:
        today_logs = history_df[history_df['date'] == date].copy() 
        
        if not today_logs.empty:
            # Explicitly sort by ID (Creation Order): Set 1 (Low ID) -> Set 2 (High ID)
            today_logs = today_logs.sort_values('log_id', ascending=True).reset_index(drop=True)
            
            seen_ex = []
            grouped_logs = {}
            
            for _, row in today_logs.iterrows():
                ex = row['Exercise']
                if ex not in seen_ex:
                    seen_ex.append(ex)
                    grouped_logs[ex] = []
                grouped_logs[ex].append(row)
            
            for ex in seen_ex:
                st.markdown(f"#### {ex}")
                logs = grouped_logs[ex]
                
                total_rest = 0
                count_rest = 0
                
                # Render interactive rows
                for i, log in enumerate(logs):
                    log_id = log['log_id']
                    
                    # Calculate Rest String
                    try:
                        r_sec = int(log.get('rest_seconds', 0))
                    except: r_sec = 0
                    
                    if r_sec > 0:
                        r_str = f"{r_sec // 60}분 {r_sec % 60}초"
                        total_rest += r_sec
                        count_rest += 1
                    else:
                        r_str = "-"

                    # Row Layout
                    c_info, c_edit, c_del = st.columns([0.7, 0.15, 0.15])
                    
                    with c_info:
                        st.markdown(f"**{i+1}세트**: {log['max_weight']}kg x {log['reps']}회 <span style='color:grey; font-size:0.9em'>(휴식: {r_str})</span>", unsafe_allow_html=True)
                    
                    with c_edit:
                        # Edit Popover
                        with st.popover("✏️", use_container_width=True):
                            st.markdown(f"**{i+1}세트 수정**")
                            new_w = st.number_input("중량 (kg)", value=float(log['max_weight']), step=2.5, key=f"w_{log_id}")
                            new_r = st.number_input("반복수", value=int(log['reps']), step=1, key=f"r_{log_id}")
                            new_rest = st.number_input("휴식 (초)", value=int(r_sec), step=10, key=f"rest_{log_id}")
                            
                            if st.button("수정 완료", key=f"save_{log_id}", type="primary"):
                                database.update_workout_log_entry(log_id, {
                                    "weight": new_w,
                                    "reps": new_r,
                                    "rest_seconds": new_rest
                                })
                                st.rerun()
                    
                    with c_del:
                        if st.button("🗑️", key=f"del_{log_id}", use_container_width=True):
                            database.delete_workout_log(log_id)
                            st.rerun()

                # Show Average Rest for this exercise
                if count_rest > 0:
                    avg_rest = total_rest // count_rest
                    st.caption(f"⏱️ 평균 휴식 시간: {avg_rest // 60}분 {avg_rest % 60}초")
                
                # st.dataframe(pd.DataFrame(set_data), hide_index=True, use_container_width=True) # Removed static table
                
        else:
            st.caption("오늘 기록된 세트가 없습니다.")
    else:
        st.caption("기록이 없습니다.")

    # Data Manager as Expander
    st.divider()

    st.divider()

    # --- Section 3: Dashboard (Interactive) ---
    st.header(f"3️⃣ 📊 Monthly Progress Analysis ({selected_program})")
    st.info("💡 **Tip:** Click on any point in the graph to edit or delete that record!")
    
    # Filter by selected program
    df = database.get_workout_history(program_filter=selected_program)
    
    if df.empty:
        st.info(f"No workout data found for {selected_program}. Log above to see your charts!")
    else:
        # Filter by Muscle Group -> CHANGED to Routine/Split Filter
        user_gender = user_profile.get('gender', 'Male')
        user_freq = user_profile.get('frequency', 4)
        
        # 1. Fetch relevant routines for this user (Filtered by Frequency)
        routine_names = trainer.get_dashboard_routines(user_freq, user_gender)
        selected_routine_name = st.selectbox("📊 루틴별 보기 (Select Routine to View):", routine_names, index=0)
        
        if selected_routine_name:
            # Look up exercises
            all_routines_map = trainer._get_routines(user_gender)
            target_exercises = all_routines_map.get(selected_routine_name, [])
            
            # Filter DF to include ONLY exercises in this routine
            chart_df = df[df['Exercise'].isin(target_exercises)].reset_index(drop=True)
            
            if chart_df.empty:
                st.warning(f"'{selected_routine_name}'에 포함된 운동 기록이 아직 없습니다. 운동을 기록해보세요!")
            else:
                # Proceed with charting
                # Linear Progression View: Limit to last 10 sessions per Exercise
                chart_df = chart_df.sort_values('date')
                chart_df = chart_df.groupby('Exercise').tail(10).reset_index(drop=True)
                
                # Count Session per Exercise
                chart_df['Session'] = chart_df.groupby('Exercise').cumcount() + 1
            
            # CRITICAL: Fix for Altair Type Inference Error (ValueError: "rpe" ...)
            if 'rpe' not in chart_df.columns:
                chart_df['rpe'] = 0.0
            chart_df['rpe'] = pd.to_numeric(chart_df['rpe'], errors='coerce').fillna(0).astype(float)
            chart_df = chart_df.fillna(0)
            
            # Interactive Chart
            # 1. Selection param
            select_point = alt.selection_point(name="select_point", on='click', fields=['log_id'], empty=False) 
            
            chart = alt.Chart(chart_df).mark_line(point=True).encode(
                x=alt.X('Session:O', title='Session Number (Recent 10)', axis=alt.Axis(labelAngle=0)), 
                y=alt.Y('max_weight:Q', title='Weight (kg)'),
                color='Exercise:N', 
                tooltip=[
                    alt.Tooltip('Session:O'),
                    alt.Tooltip('date:T'),
                    alt.Tooltip('Muscle Group:N'),
                    alt.Tooltip('Exercise:N'),
                    alt.Tooltip('max_weight:Q', title='Weight (kg)'),
                    alt.Tooltip('reps:Q'),
                    alt.Tooltip('sets:Q'),
                    alt.Tooltip('rpe:Q', title='RPE')
                ],
                opacity=alt.condition(select_point, alt.value(1), alt.value(0.5))
            ).add_params(
                select_point
            ).interactive()
            
            # 2. Capture Selection
            event = st.altair_chart(chart, use_container_width=True, on_select="rerun")
        else:
             st.info("루틴을 선택해주세요.")
             event = type('obj', (object,), {'selection': {}})()
             chart_df = pd.DataFrame()
        
        # 3. Handle Selection & Key Persistence
        # Check if new selection was made
        if len(event.selection.get("select_point", [])) > 0:
            # Update session state with new selection
            try:
                # Extracts [{'log_id': '...'}]
                new_id = event.selection["select_point"][0]["log_id"]
                st.session_state['selected_log_id'] = new_id
            except: pass
        
        # Check if we have a selected ID in state to show edit form
        start_edit_form = False
        selected_record = None
        
        if st.session_state.get('selected_log_id'):
            # Find record in current dataframe
            record_match = chart_df[chart_df['log_id'] == st.session_state['selected_log_id']]
            if not record_match.empty:
                selected_record = record_match.iloc[0]
                start_edit_form = True
            else:
                # ID might belong to a filtered out record or deleted record
                pass
        
        if start_edit_form and selected_record is not None:
             edit_workout_log(
                 selected_record['log_id'],
                 selected_record['max_weight'],
                 selected_record['reps'],
                 selected_record['sets'],
                 selected_record.get('rpe', 8.0), # Pass RPE
                 selected_record['Exercise'],
                 str(selected_record['date'])
             )

        st.divider()
        # Removed Total Metrics as requested

# --- Routing Logic ---

def monthly_report_page():
    st.title("📅 월간 AI 리포트 (Monthly Analysis)")
    
    if 'user_id' not in st.session_state:
        st.error("로그인이 필요합니다.")
        return

    user_id = st.session_state['user_id']
    history_df = database.get_workout_history()
    
    # 1. AI Analysis
    trainer = ai_engine.AIScientist()
    scenario_id, title, description, action = trainer.analyze_mesocycle(user_id, history_df)
    
    # Color Coding
    status_color = "#28a745" # Green
    if scenario_id in [3, 4, 5]: status_color = "#ffc107" # Orange (Plateau)
    if scenario_id in [6, 7]: status_color = "#dc3545" # Red (Fatigue)
    if scenario_id in [8, 9]: status_color = "#17a2b8" # Blue (Structure)
    
    # --- UI Layout ---
    st.markdown(f"""
    <div style="padding: 20px; border-radius: 15px; border: 2px solid {status_color}; background-color: rgba(0,0,0,0.02); margin-bottom: 20px;">
        <h2 style="color:{status_color}; margin:0;">Condition: {title}</h2>
        <p style="font-size: 1.1em; margin-top: 10px; line-height: 1.6;">{description}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 2. Charts
    st.subheader("📊 성장 추이 (Volume Load Trend)")
    
    if not history_df.empty:
        # Prepare Data
        df = history_df.copy() # Local copy
        df['volume_load'] = df['max_weight'] * df['reps'] * df['sets']
        df['week'] = pd.to_datetime(df['date']).dt.isocalendar().week
        
        # Aggregate
        weekly_total = df.groupby('week')['volume_load'].sum().reset_index()
        
        chart_vol = alt.Chart(weekly_total).mark_line(point=True, color=status_color).encode(
            x=alt.X('week', title='주차 (Week)'),
            y=alt.Y('volume_load', title='총 볼륨 (Total Volume)'),
            tooltip=['week', 'volume_load']
        ).properties(height=300)
        
        st.altair_chart(chart_vol, use_container_width=True)
    else:
        st.info("데이터가 부족합니다.")
        
    st.divider()
    
    # 3. Action Buttons
    col1, col2 = st.columns(2)
    if col1.button("⬅️ 메인으로 돌아가기 (Back)", use_container_width=True):
        st.session_state['page_state'] = 'MAIN_APP'
        st.rerun()
        
    if action == "DELOAD_NOW":
        if col2.button("🚑 디로딩 모드 시작 (Start Deload)", type="primary", use_container_width=True):
            st.toast("디로딩 루틴이 적용되었습니다! (Coming Soon)")
    elif action == "PHASE_SWITCH":
        if col2.button("💪 스트렝스 주기 시작 (Switch Phase)", type="primary", use_container_width=True):
            st.toast("스트렝스 루틴 생성 중... (Coming Soon)")
    else:
        pass

# --- Routing Logic ---
if st.session_state['page_state'] == 'LOGIN':
    login_page()
elif st.session_state['page_state'] == 'ONBOARDING':
    onboarding_page()
elif st.session_state['page_state'] == 'HISTORY_ENTRY':
    history_entry_page()
elif st.session_state['page_state'] == 'PROGRAM_SELECTION':
    program_selection_page()
elif st.session_state['page_state'] == 'MAIN_APP':
    main_application()
elif st.session_state['page_state'] == 'MONTHLY_REPORT':
    monthly_report_page()
