@echo off
echo ==========================================
echo 🧬 AI Scientist Trainer 실행 중...
echo ==========================================
echo.

echo 1. 필수 라이브러리 확인 중... (처음엔 시간이 좀 걸릴 수 있습니다)
pip install -r requirements.txt > nul 2>&1

echo.
echo 2. AI 트레이너 실행! 🚀
echo (브라우저가 자동으로 열립니다. 창을 닫지 마세요.)
echo.

streamlit run main.py
pause
