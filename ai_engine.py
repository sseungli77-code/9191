import pandas as pd
import datetime

class AIScientist:
    def __init__(self):
        # Research-based Guidelines (Frontiers 2022, BJSM 2023)
        self.rules = {
            "volume_optimal_min": 12, # Sets/week/muscle
            "volume_optimal_max": 20,
            "freq_optimal_min": 2     # Times/week/muscle
        }
        
    def _get_split_strategy(self, frequency):
        if frequency == 1: return "Full Body (Minimalist)" # Not recommended for hypertrophy but allowed
        elif frequency == 2: return "Upper / Lower (2 Day)" # Good for limited time, hits 2x freq
        elif frequency == 3: return "Full Body (3 Day)" # Superior for hitting freq 3x
        elif frequency == 4: return "Upper / Lower (4 Day)" # Optimal 2x freq, high volume
        elif frequency == 5: return "PPL + Upper/Lower (5 Day)" # Hybrid for 2x freq (vs Bro Split)
        else: return "Push / Pull / Legs (6 Day)"

    def _get_volume_target(self, exercise_name, frequency):
        """
        Determines Sets/Reps based on Exercise Type & Frequency.
        Goal: Hit ~12-20 sets/week per muscle group.
        """
        # Keyword based classification (Korean)
        low_rep_compounds = ["스쿼트", "데드리프트", "벤치프레스", "오버헤드 프레스", "바벨 로우", "Squat", "Deadlift", "Bench", "Press"]
        is_heavy_compound = any(c in exercise_name for c in low_rep_compounds)
        is_bodyweight = any(c in exercise_name for c in ["풀업", "딥스", "푸쉬업", "Pull Up", "Dips"])
        is_stretch_isolation = any(c in exercise_name for c in ["오버헤드 익스텐션", "체스트 플라이", "루마니안", "인클라인 덤벨 컬", "Overhead", "Fly", "Romanian"])
        
        if is_heavy_compound:
            reps = "5-8"
            rest = "2-3 min"
            sets = 4 # High quality sets
        elif is_bodyweight:
             reps = "8-12"
             rest = "90s"
             sets = 4
        elif is_stretch_isolation:
             # Stretch-mediated hypertrophy benefits from slightly higher reps/control
             reps = "10-15" 
             rest = "60-90s"
             sets = 3
        else:
            # General Isolation / Machines / Dumbbells
            reps = "12-15"
            rest = "60s"
            sets = 3 # Metabolic stress focus

        return sets, reps, rest

    def get_recommended_weight(self, exercise_name, current_weight, history_df):
        """
        Applies 'RPE-based Autoregulation':
        - RPE <= 8: Increase Weight (You had 2+ reps in reserve)
        - RPE 9: Maintain
        - RPE 10: Maintain or Deload if reps dropped
        """
        if history_df.empty or exercise_name not in history_df['Exercise'].values:
            return current_weight 
            
        # Filter for this exercise
        ex_history = history_df[history_df['Exercise'] == exercise_name].sort_values('date', ascending=False).head(1)
        
        if len(ex_history) == 0:
            return current_weight
            
        last_log = ex_history.iloc[0]
        last_rpe = last_log.get('rpe', 8.0) # Default to 8 if not recorded
        
        # Logic
        if last_rpe <= 8:
            return current_weight + 2.5 # Easy? Increase
        elif last_rpe >= 9.5:
            # Too hard? Maintain or slight deload check
            return current_weight
        else:
            return current_weight # Sweet spot (RPE 8.5-9)

    def check_program_status(self, start_date):
        """Checks if 3 months (90 days) have passed."""
        if not start_date: return False, "Day 1"
        days_passed = (datetime.date.today() - start_date).days
        if days_passed > 90:
            return True, "90+ Days (Periodization Recommended)"
        return False, f"Day {days_passed}"

    def analyze_progression(self, daily_plan, history_df):
        """
        Analyzes recent history for exercises in today's plan to provide specific insights.
        Returns a string message explaining the graph's trend.
        """
        if "Exercises" not in daily_plan or not daily_plan["Exercises"] or history_df.empty:
            return "아직 충분한 데이터가 없습니다. 꾸준히 기록하면 AI가 성장 추이를 분석해드립니다! 🚀"

        target_exercises = [ex['Exercise'] for ex in daily_plan['Exercises']]
        if not target_exercises: return "휴식일입니다. 푹 쉬고 내일 더 강하게 운동하세요!"

        # 1. Analyze Main Lift (Usually the first one, most important)
        main_lift = target_exercises[0]
        lift_df = history_df[history_df['Exercise'] == main_lift].sort_values('date')
        
        if len(lift_df) >= 2:
            last = lift_df.iloc[-1]
            prev = lift_df.iloc[-2]
            
            try:
                # Compare Max Weight
                w_curr = float(last['max_weight'])
                w_prev = float(prev['max_weight'])
                diff = w_curr - w_prev
                
                # Compare Volume (Sets * Reps) - simplistic proxy
                vol_curr = int(last['sets']) * int(last['reps'])
                vol_prev = int(prev['sets']) * int(prev['reps'])
                
                if diff > 0:
                    return f"🔥 **상승세입니다!** 핵심 운동인 **'{main_lift}'** 중량이 지난번보다 **+{diff}kg** 증가했습니다. 그래프의 우상향 추세가 훌륭합니다."
                elif diff < 0:
                    return f"📉 **컨디션 조절이 필요해요.** **'{main_lift}'** 중량이 지난번보다 **{diff}kg** 줄었습니다. 충분한 휴식 후 다시 도전해보세요."
                else: # Weight same
                    if vol_curr > vol_prev:
                        return f"💪 **근지구력 향상!** **'{main_lift}'** 중량은 같지만, 더 많은 횟수를 수행했습니다. 기초가 단단해지고 있습니다."
                    else:
                        return f"⚖️ **정체기 돌파가 필요해요.** **'{main_lift}'** 기록이 유지되었습니다. 오늘 세션에서는 2.5kg 증량하거나 1회를 더 수행해보세요!"
            except:
                return f"🔍 **'{main_lift}'** 성장 추이를 분석 중입니다."
        
        # If not enough history for main lift
        elif len(lift_df) == 1:
             return f"✨ **'{main_lift}'**의 첫 기록이 생성되었습니다! 데이터가 쌓이면 상세 분석이 제공됩니다."
             
        return "AI 트레이너가 회원의 수행 능력을 분석중입니다. 지난 세션 대비 점진적 과부하(Progressive Overload)를 목표로 하세요."

    def _adapt_routine_to_history(self, base_routine, history_df):
        """
        Dynamically swaps exercises in the base routine with user's preferred variations 
        from history, while maintaining the target muscle group/pattern.
        """
        if history_df.empty:
            return base_routine
            
        # 1. Define Equivalence Classes (Pattern -> [Variations])
        # Base exercise must be in the list.
        # Priority: If user has history of a variation in this list, use the one with most recent logs.
        EQUIVALENCE_MAP = {
            # Chest Press
            "벤치프레스": ["벤치프레스", "덤벨 프레스", "머신 체스트 프레스", "푸쉬업", "Bench Press", "Dumbbell Press"],
            "인클라인 덤벨 프레스": ["인클라인 덤벨 프레스", "인클라인 벤치프레스", "인클라인 머신 프레스", "Incline Dumpbell Press"],
            "체스트 플라이": ["체스트 플라이", "펙덱 플라이", "케이블 크로스오버", "Chest Fly", "Pec Deck"],
            
            # Back Pull
            "바벨 로우": ["바벨 로우", "덤벨 로우", "티바 로우", "머신 로우", "Barbell Row", "Dumbbell Row"],
            "래트 풀다운": ["래트 풀다운", "풀업", "친업", "Lat Pulldown", "Pull Up"],
            "시티드 케이블 로우": ["시티드 케이블 로우", "머신 로우", "케이블 로우"],
            
            # Shoulders
            "오버헤드 프레스": ["오버헤드 프레스", "덤벨 숄더 프레스", "머신 숄더 프레스", "아놀드 프레스", "OHP", "Overhead Press"],
            "사이드 레터럴 레이즈": ["사이드 레터럴 레이즈", "머신 레터럴 레이즈", "케이블 레터럴 레이즈", "Lateral Raise"],
            
            # Legs - Quad
            "스쿼트": ["스쿼트", "프론트 스쿼트", "핵 스쿼트", "레그 프레스", "브이 스쿼트", "파워 레그 프레스", "Squat", "Leg Press"],
            "레그 익스텐션": ["레그 익스텐션", "Leg Extension"], # Usually no sub, but keep format
            "런지": ["런지", "불가리안 스플릿 스쿼트", "워킹 런지", "Lunge"],
            
            # Legs - Hams/Glutes
            "데드리프트": ["데드리프트", "컨벤셔널 데드리프트", "스모 데드리프트", "Deadlift"],
            "루마니안 데드리프트": ["루마니안 데드리프트", "스티iff 레그 데드리프트", "덤벨 데드리프트", "RDL"],
            "레그 컬": ["레그 컬", "시티드 레그 컬", "라잉 레그 컬", "Leg Curl"],
            
            # Arms
            "바벨 컬": ["바벨 컬", "덤벨 컬", "해머 컬", "이지바 컬", "케이블 컬", "Bicep Curl"],
            "오버헤드 익스텐션": ["오버헤드 익스텐션", "케이블 푸쉬다운", "스컬 크러셔", "라잉 트라이셉스 익스텐션", "딥스", "Tricep Extension"]
        }
        
        # English to Korean Translation Map for Legacy Data
        ENG_TO_KR = {
            "Bench Press": "벤치프레스", "Dumbbell Press": "덤벨 프레스", 
            "Incline Dumpbell Press": "인클라인 덤벨 프레스", "Incline Dumbbell Press": "인클라인 덤벨 프레스",
            "Chest Fly": "체스트 플라이", "Pec Deck": "펙덱 플라이",
            "Barbell Row": "바벨 로우", "Dumbbell Row": "덤벨 로우",
            "Lat Pulldown": "래트 풀다운", "Pull Up": "풀업",
            "Overhead Press": "오버헤드 프레스", "OHP": "오버헤드 프레스",
            "Lateral Raise": "사이드 레터럴 레이즈",
            "Squat": "스쿼트", "Leg Press": "레그 프레스", "Leg Extension": "레그 익스텐션",
            "Lunge": "런지",
            "Deadlift": "데드리프트", "RDL": "루마니안 데드리프트", "Leg Curl": "레그 컬",
            "Bicep Curl": "바벨 컬", "Tricep Extension": "오버헤드 익스텐션",
            "Seated Cable Row": "시티드 케이블 로우",
            "Dumbbell Shoulder Press": "덤벨 숄더 프레스",
            "Face Pulls": "페이스 풀", "Hammer Curl": "해머 컬",
            "Preacher Curl": "프리처 컬", "Shrugs": "슈러그"
        }
        
        adapted_routine = []
        
        # Get user's frequent exercises
        # Count frequency of each exercise in history
        user_favs = history_df['Exercise'].value_counts().index.tolist()
        
        for base_ex in base_routine:
            # Check if this base exercise has variations
            target_class = None
            for key, variations in EQUIVALENCE_MAP.items():
                if base_ex in variations or base_ex == key:
                    target_class = variations
                    break
            
            if target_class:
                # Find the first match in user's history that belongs to this class
                class_history = history_df[history_df['Exercise'].isin(target_class)]
                
                if not class_history.empty:
                    # Get the most frequently logged one
                    best_fit = class_history['Exercise'].value_counts().idxmax()
                    # Translate to Korean if needed
                    best_fit = ENG_TO_KR.get(best_fit, best_fit)
                    adapted_routine.append(best_fit)
                else:
                    # No history, use default but TRANSLATE it
                    adapted_routine.append(ENG_TO_KR.get(base_ex, base_ex))
            else:
                # No mapping, use default but TRANSLATE it
                adapted_routine.append(ENG_TO_KR.get(base_ex, base_ex))
                
        return adapted_routine

    def _get_routines(self, gender):
        # --- Defined Routines (Detailed & Research-Backed) ---
        # Ref: Sports 2020 (Bodybuilder), JSS 2021 (Regional), Sports Med 2024 (Stretch)
        # Strategy: Tier 1 (Essential/Stretch) + Tier 2 (Complementary)
        # Volume: 12-20 sets/week. Frequency: 2x+.
        
        ROUTINES = {
            # 3 Day - Full Body (High Frequency)
            "Full Body A": ["스쿼트", "레그 익스텐션", "벤치프레스", "체스트 플라이", "바벨 로우", "오버헤드 익스텐션"], # Quad+Chest Focus
            "Full Body B": ["루마니안 데드리프트", "레그 컬", "오버헤드 프레스", "사이드 레터럴 레이즈", "래트 풀다운", "바벨 컬"], # Ham+Delt Focus
            "Full Body C": ["레그 프레스", "런지", "인클라인 덤벨 프레스", "시티드 케이블 로우", "딥스", "페이스 풀"], # Uni-lateral+Accessory

            # 4 Day - Upper / Lower (2x Freq) - Balanced Volume (7 Upper, 6 Lower)
            "Upper A (Heavy)": ["벤치프레스", "바벨 로우", "오버헤드 프레스", "풀업", "오버헤드 익스텐션", "바벨 컬", "페이스 풀"],
            "Lower A (Heavy)": ["스쿼트", "레그 익스텐션", "루마니안 데드리프트", "레그 컬", "스탠딩 카프 레이즈", "플랭크"],
            "Upper B (Volume)": ["인클라인 덤벨 프레스", "체스트 플라이", "시티드 케이블 로우", "래트 풀다운", "사이드 레터럴 레이즈", "해머 컬", "케이블 푸쉬다운"],
            "Lower B (Volume)": ["데드리프트", "불가리안 스플릿 스쿼트", "레그 익스텐션", "시티드 레그 컬", "시티드 카프 레이즈", "행잉 레그 레이즈"],

            # 5 Day - Hybrid PPL + Upper/Lower (2x Freq)
            "Upper (Heavy)": ["벤치프레스", "바벨 로우", "오버헤드 프레스", "풀업", "스컬 크러셔", "바벨 컬"],
            "Lower (Heavy)": ["스쿼트", "레그 익스텐션", "루마니안 데드리프트", "레그 컬", "스탠딩 카프 레이즈"],
            "Push Hyper": ["인클라인 덤벨 프레스", "딥스", "체스트 플라이", "사이드 레터럴 레이즈", "오버헤드 익스텐션", "케이블 푸쉬다운"],
            "Pull Hyper": ["래트 풀다운", "시티드 케이블 로우", "페이스 풀", "암 풀다운", "인클라인 덤벨 컬", "슈러그"],
            "Legs Hyper": ["핵 스쿼트", "런지", "레그 익스텐션", "시티드 레그 컬", "힙 쓰러스트", "카프 레이즈"]
        }
        
        # Gender Adjustments (Glute/Lower Body Bias for Female)
        if gender == 'Female':
            ROUTINES["Full Body A"] = ["고블렛 스쿼트", "힙 쓰러스트", "푸쉬업", "덤벨 로우", "플랭크"]
            ROUTINES["Lower A (Heavy)"] = ["스쿼트", "힙 쓰러스트", "글루트 브릿지", "런지", "케이블 킥백"]
            ROUTINES["Legs Hyper"] = ["힙 쓰러스트", "불가리안 스플릿 스쿼트", "케이블 킥백", "어브덕터 머신"]
            
        return ROUTINES

    def get_dashboard_routines(self, frequency, gender):
        """Returns list of routine names valid for the user's frequency/split."""
        all_routines = self._get_routines(gender)
        keys = list(all_routines.keys())
        
        if frequency <= 3:
            return [k for k in keys if "Full Body" in k]
        elif frequency == 4:
            return [k for k in keys if "Upper" in k or "Lower" in k]
        elif frequency == 5:
            # Hybrid: Upper/Lower Heavy + Push/Pull/Legs Hyper
            return [k for k in keys if k in ["Upper (Heavy)", "Lower (Heavy)", "Push Hyper", "Pull Hyper", "Legs Hyper"]]
        else:
            return keys # Fallback

    def get_program_recommendations(self, user_profile, history_df):
        """
        Generates 2 program options based on user profile.
        Option 1: Matches requested frequency (Optimization).
        Option 2: Alternative frequency (Growth or Recovery).
        """
        current_freq = user_profile.get('frequency', 3)
        gender = user_profile.get('gender', 'Male')
        
        # Option 1: Current Choice
        opt1 = {
            "id": 1,
            "freq": current_freq,
            "title": f"추천 1: {current_freq}분할 프로그램 (현재 설정)",
            "desc": "보디빌딩 관점의 근비대 최적화 루틴입니다.",
            "schedule": self._preview_schedule(current_freq)
        }
        
        # Option 2: Alternative
        if current_freq < 5:
            alt_freq = current_freq + 1
            desc = "더 높은 빈도로 근육 성장을 가속화합니다."
        else:
            alt_freq = current_freq - 1
            desc = "회복과 성장의 균형을 맞춘 프로그램입니다."
            
        opt2 = {
            "id": 2,
            "freq": alt_freq,
            "title": f"추천 2: {alt_freq}분할 프로그램 (도전/변화)",
            "desc": desc,
            "schedule": self._preview_schedule(alt_freq)
        }
        
        return [opt1, opt2]

    def get_rest_recommendation(self, exercise_name, weight, previous_logs=None):
        """
        Calculates optimal rest time based on exercise type and previous performance.
        Returns: (recommended_seconds, message)
        """
        # 1. Base Classification (Compound vs Isolation)
        is_compound = any(k in exercise_name for k in ["스쿼트", "데드리프트", "벤치", "로우", "프레스", "풀업", "Squat", "Dead", "Bench", "Press"])
        is_isolation = not is_compound
        
        target_sec = 180 if is_compound else 90
        type_label = "다중관절(Compound)" if is_compound else "단순관절(Isolation)"
        
        reason = f"[{type_label}] 연구 기반 권장 휴식 시간은 {target_sec//60}분~{target_sec//60+1}분 입니다."
        
        # 2. Adaptive Logic (If previous set data exists)
        if previous_logs and len(previous_logs) >= 2:
            # Check drop off between last two sets
            last_set = previous_logs[-1]
            prev_set = previous_logs[-2]
            
            # Simple Volume/Rep drop check
            try:
                rep_drop = prev_set['reps'] - last_set['reps']
                prev_rest = last_set.get('rest_seconds', 0)
                
                # If reps dropped significantly (>3) and rest was short
                if rep_drop >= 3 and prev_rest < target_sec:
                    target_sec += 30
                    reason = f"⚠️ 지난 세트 반복수가 급격히 감소했습니다(-{rep_drop}). 회복을 위해 휴식 시간을 30초 늘리세요."
                elif rep_drop <= 1 and prev_rest >= target_sec:
                    reason += " (현재 컨디션이 좋습니다. 이 휴식 시간을 유지하세요.)"
            except: pass
            
        return target_sec, reason

    def _preview_schedule(self, freq):
        """Returns a simplified weekly schedule list for preview."""
        if freq <= 3:
            return ["Day 1: 전신 A (Full Body)", "Day 2: 휴식", "Day 3: 전신 B (Full Body)", "Day 4: 휴식", "Day 5: 전신 C (Full Body)", "Day 6-7: 휴식"]
        elif freq == 4:
            return ["Day 1: 상체 A (중량)", "Day 2: 하체 A (중량)", "Day 3: 휴식", "Day 4: 상체 B (볼륨)", "Day 5: 하체 B (볼륨)", "Day 6-7: 휴식"]
        elif freq == 5:
            return ["Day 1: 상체 (중량)", "Day 2: 하체 (중량)", "Day 3: PUSH (미는 운동)", "Day 4: PULL (당기는 운동)", "Day 5: LEGS (하체)", "Day 6-7: 휴식"]
        else:
            return ["Day 1: Push", "Day 2: Pull", "Day 3: Legs", "Day 4: Push", "Day 5: Pull", "Day 6: Legs", "Day 7: 휴식"]

    def generate_program(self, user_profile, history_df, day_offset=0, custom_routine=None):
        freq = user_profile.get('frequency', 4) 
        gender = user_profile.get('gender', 'Male')
        strategy = self._get_split_strategy(freq) # This is used in the final output dict
        
        # Use shared routines (Korean Localized)
        ROUTINES = self._get_routines(gender) # _get_routines already applies gender adjustments
        
        # Logic to map Weekday -> Routine Key (Plan Focus)
        plan_focus = "Rest"
        
        # Determine Plan Focus based on Frequency & Date
        wd = (datetime.date.today() + datetime.timedelta(days=day_offset)).weekday()
        
        if freq == 1:
            # For 1-day frequency, we'll just assign a generic "Full Body (Minimalist)"
            # This is a placeholder as there's no predefined 1-day routine in ROUTINES
            plan_focus = "Full Body (Minimalist)" 
        elif freq == 2:
            if wd == 0: plan_focus = "Upper A (Heavy)"
            elif wd == 3: plan_focus = "Lower A (Heavy)"
        elif freq == 3:
            if wd == 0: plan_focus = "Full Body A"
            elif wd == 2: plan_focus = "Full Body B"
            elif wd == 4: plan_focus = "Full Body C"
        elif freq == 4:
            if wd == 0: plan_focus = "Upper A (Heavy)"
            elif wd == 1: plan_focus = "Lower A (Heavy)"
            elif wd == 3: plan_focus = "Upper B (Volume)"
            elif wd == 4: plan_focus = "Lower B (Volume)"
        elif freq == 5:
            map_5 = {0: "Upper (Heavy)", 1: "Lower (Heavy)", 2: "Push Hyper", 3: "Pull Hyper", 4: "Legs Hyper"}
            if wd in map_5: plan_focus = map_5[wd]

        # Resolve Routine Content
        routine_items = [] # This will hold the list of exercises for the day
        
        # 1. Check Custom Routine (Overrides default ROUTINES)
        # custom_routine is expected to be a dict: {"Routine Name": [{"Exercise": "...", ...}, ...]}
        if custom_routine and plan_focus in custom_routine:
            routine_items = custom_routine[plan_focus]
        # 2. If no custom routine or plan_focus not in custom, use Standard ROUTINES
        elif plan_focus in ROUTINES:
            routine_items = ROUTINES[plan_focus]
        # 3. Handle the special case for freq=1 if it wasn't covered by custom_routine
        elif freq == 1 and plan_focus == "Full Body (Minimalist)":
            # Provide a default minimalist routine if not overridden by custom
            routine_items = ["스쿼트", "벤치프레스", "데드리프트", "오버헤드 프레스", "바벨 로우"]

        # Handle Rest Day
        if plan_focus == "Rest" or not routine_items:
            return {"Day": (datetime.date.today() + datetime.timedelta(days=day_offset)).strftime("%Y-%m-%d"), "Focus": "Rest / Active Recovery", "Routine": "Rest", "Exercises": []}

        # --- Dynamic Customization: Adapt to User History ---
        # If using a standard routine (list of strings), adapt exercise names to user's preferred variations.
        # If using a custom routine (list of dicts), assume user explicitly chose exercises, so don't swap names.
        if not custom_routine and not history_df.empty:
            # _adapt_routine_to_history expects a list of strings (exercise names)
            routine_items = self._adapt_routine_to_history(routine_items, history_df)

        # Calculate Weights & Format Output
        full_plan = []
        for item in routine_items:
            ex_name = ""
            final_sets = 0
            final_reps = ""
            initial_weight_from_custom = 0.0 # Weight explicitly set in custom routine

            # Handle Item Types (String vs Dict)
            if isinstance(item, dict):
                # Item comes from custom_routine, which has detailed info
                ex_name = item.get('Exercise', "Unknown")
                final_sets = int(item.get('Sets', 3))
                final_reps = str(item.get('Reps', '10-12'))
                initial_weight_from_custom = float(item.get('Weight', 0))
            else:
                # Item comes from standard ROUTINES or adapted history, which are just names
                ex_name = item
                # Get AI Default Targets for Sets/Reps
                final_sets, final_reps, _ = self._get_volume_target(ex_name, freq)
            
            # Get AI Default Rest (always from AI logic)
            _, _, ai_rest = self._get_volume_target(ex_name, freq)

            # Determine Base Weight
            last_weight = 0.0
            if initial_weight_from_custom > 0:
                last_weight = initial_weight_from_custom
            else:
                # Apply gender-based initial weight if no custom weight is provided
                if gender == 'Female':
                    last_weight = 10.0
                    if "스쿼트" in ex_name or "데드리프트" in ex_name: last_weight = 20.0
                    if "프레스" in ex_name: last_weight = 5.0
                else:
                    last_weight = 20.0 
                    if "벤치프레스" in ex_name: last_weight=60.0
                    if "스쿼트" in ex_name: last_weight=80.0
                    if "데드리프트" in ex_name: last_weight=100.0

                # History Override for Weight (AI Logic)
                # Only apply if no custom weight was explicitly set AND history exists
                if not history_df.empty and ex_name in history_df['Exercise'].values:
                    last_rows = history_df[history_df['Exercise'] == ex_name].sort_values('date', ascending=False)
                    if not last_rows.empty:
                        last_weight = float(last_rows.iloc[0]['max_weight'])
            
            full_plan.append({
                "Exercise": ex_name,
                "Sets": final_sets,
                "Reps": final_reps,
                "Weight": f"{last_weight} kg",
                "Rest": ai_rest
            })
            
        return {
            "Day": (datetime.date.today() + datetime.timedelta(days=day_offset)).strftime("%Y-%m-%d (%A)"),
            "Focus": f"{plan_focus} - {strategy}",
            "Routine": plan_focus,
            "Strategy": strategy,
            "Main Lift": routine_items[0]['Exercise'] if routine_items and isinstance(routine_items[0], dict) else (routine_items[0] if routine_items else "-"),
            "Exercises": full_plan
        }
