@echo off
echo ===================================================
echo  AI Bidirectional Flowchart - Setup and Launch
echo  New Horizon College of Engineering, CSE
echo ===================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Download from: https://www.python.org/downloads/
    echo         Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

REM Check Graphviz dot command
dot -V >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Graphviz 'dot' command not found in PATH.
    echo           Code-to-Flowchart rendering will fail.
    echo           Download from: https://graphviz.org/download/
    echo           Install and add to PATH, then re-run this script.
    echo.
)

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo [1/3] Creating virtual environment...
    python -m venv venv
)

REM Activate
call venv\Scripts\activate.bat

REM Install / update dependencies
echo [2/3] Installing dependencies...
pip install -r requirements.txt --quiet

REM Launch Flask
echo [3/3] Starting Flask server...
echo.
echo  Open your browser at:  http://127.0.0.1:5000
echo  Press Ctrl+C to stop the server.
echo.
python app.py

pause
