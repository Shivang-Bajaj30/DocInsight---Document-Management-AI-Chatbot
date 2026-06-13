@echo off
cd /d "%~dp0..\backend"
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt -q
if not exist .env copy .env.example .env
echo Starting Flask backend on http://localhost:8000
python run.py
