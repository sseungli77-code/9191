-- Enable the UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Users Meta Table (User Information)
-- This table stores detailed user information for AI analysis.
CREATE TABLE IF NOT EXISTS public.users_meta (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(), -- In a real app, this should link to auth.users.id
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    age INTEGER,
    gender TEXT, -- 'Male', 'Female', 'Other'
    height FLOAT, -- cm
    weight FLOAT, -- kg
    mbti_workout TEXT, -- e.g., 'ENTJ'
    job_type TEXT, -- e.g., 'Sedentary', 'Active'
    sleep_hours_avg FLOAT,
    experience_years FLOAT
);

-- 2. Exercises Master Table (Standardized Exercise List)
CREATE TABLE IF NOT EXISTS public.exercises_master (
    exercise_id TEXT PRIMARY KEY, -- e.g., 'SQT_01'
    name_kr TEXT NOT NULL,
    target_muscle TEXT -- e.g., 'Legs', 'Chest'
);

-- 3. Workout Logs Table (Core Data)
CREATE TABLE IF NOT EXISTS public.workout_logs (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES public.users_meta(user_id),
    exercise_id TEXT REFERENCES public.exercises_master(exercise_id),
    date DATE DEFAULT CURRENT_DATE,
    weight FLOAT, -- kg
    reps INTEGER,
    sets INTEGER,
    rpe INTEGER CHECK (rpe >= 1 AND rpe <= 10), -- 1-10 Scale
    recovery_score INTEGER CHECK (recovery_score >= 1 AND recovery_score <= 5), -- 1-5 Scale
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- Insert some default exercises for testing
INSERT INTO public.exercises_master (exercise_id, name_kr, target_muscle) VALUES
('SQT_01', '스쿼트', 'Legs'),
('BNP_01', '벤치프레스', 'Chest'),
('DWT_01', '데드리프트', 'Back'),
('OHP_01', '오버헤드 프레스', 'Shoulders'),
('PLU_01', '풀업', 'Back'),
('LPD_01', '랫 풀 다운', 'Back')
ON CONFLICT (exercise_id) DO NOTHING;

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_workout_logs_user_id ON public.workout_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_workout_logs_date ON public.workout_logs(date);
