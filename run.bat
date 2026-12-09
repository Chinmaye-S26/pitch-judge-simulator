@echo off
cd /d "%~dp0"
if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv
)
call .venv\Scripts\activate
pip install -q -r requirements.txt
echo Starting Pitch Judge Simulator... (open http://localhost:8501 if the browser does not open)
streamlit run app.py
pause
