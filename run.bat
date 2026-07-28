@echo off
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo Python not found. Install Python 3.10+ from https://python.org
        pause
        exit /b 1
    )
    echo Installing dependencies...
    venv\Scripts\pip install -r requirements.txt
)

venv\Scripts\python.exe main.py
