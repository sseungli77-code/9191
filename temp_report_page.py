def monthly_report_page():
    st.title("📅 월간 AI 리포트 (Monthly Analysis)")
    
    user_id = st.session_state['user_id']
    history_df = database.get_workout_history()
    
    # 1. AI Analysis
    trainer = ai_engine.AIScientist()
    scenario_id, title, description, action = trainer.analyze_mesocycle(user_id, history_df)
    
    # Color Coding
    status_color = "green"
    if scenario_id in [3, 4, 5]: status_color = "orange" # Plateau
    if scenario_id in [6, 7]: status_color = "red" # Fatigue
    if scenario_id in [8, 9]: status_color = "blue" # Structure
    
    # --- UI Layout ---
    st.markdown(f"""
    <div style="padding: 20px; border-radius: 15px; border: 2px solid {status_color}; background-color: rgba(0,0,0,0.05);">
        <h2 style="color:{status_color}; margin:0;">Condition: {title}</h2>
        <p style="font-size: 1.1em; margin-top: 10px;">{description}</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.divider()
    
    # 2. Charts (Visual Proof)
    st.subheader("📊 성장 추이 (Volume Load Trend)")
    
    if not history_df.empty:
        # Prepare Data
        history_df['volume_load'] = history_df['max_weight'] * history_df['reps'] * history_df['sets']
        history_df['week'] = pd.to_datetime(history_df['date']).dt.isocalendar().week
        
        # Aggregate
        weekly_data = history_df.groupby(['week', 'Exercise'])['volume_load'].sum().reset_index()
        weekly_total = history_df.groupby('week')['volume_load'].sum().reset_index()
        
        # Chart 1: Total Volume Load
        chart_vol = alt.Chart(weekly_total).mark_line(point=True, color=status_color).encode(
            x=alt.X('week', title='주차 (Week)'),
            y=alt.Y('volume_load', title='총 볼륨 (Total Volume)'),
            tooltip=['week', 'volume_load']
        ).properties(height=300)
        
        st.altair_chart(chart_vol, use_container_width=True)
    else:
        st.info("데이터가 부족합니다.")
        
    st.divider()
    
    # 3. Action Plan
    col1, col2 = st.columns(2)
    if col1.button("⬅️ 메인으로 돌아가기"):
        st.session_state['page_state'] = 'MAIN_APP'
        st.rerun()
        
    # Contextual Button
    if action == "DELOAD_NOW":
        if col2.button("🚑 디로딩 모드 시작 (Start Deload)"):
            st.toast("디로딩 루틴이 적용되었습니다! (Coming Soon)")
    elif action == "PHASE_SWITCH":
        if col2.button("💪 스트렝스 주기 시작 (Switch Phase)"):
            st.toast("스트렝스 루틴 생성 중... (Coming Soon)")
