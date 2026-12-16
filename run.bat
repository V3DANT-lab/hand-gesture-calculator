@echo off
REM Launcher for Windows.
REM Creates the venv on first run, installs requirements, then starts the app.

cd /d "%~dp0"

if not exist venv (
    python -m venv venv
)

call venv\Scripts\activate.bat

pip install --upgrade pip -q
pip install -q -r requirements.txt
python main.py
