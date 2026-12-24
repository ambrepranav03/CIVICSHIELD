@echo off
cd /d "%~dp0"
title CivicShield Intelligence Platform
where python >nul 2>nul
if errorlevel 1 (echo Python 3.10+ is required. Install from https://www.python.org/downloads/ & pause & exit /b 1)
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (echo Dependency installation failed. Check internet connection. & pause & exit /b 1)
start "CivicShield Browser" http://127.0.0.1:8000
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
