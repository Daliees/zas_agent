@echo off
REM ZAS Agent Startup Script
REM This script starts all components needed to run the ZAS Agent

echo.
echo ================================
echo   ZAS Agent - Startup Script
echo ================================
echo.

REM Check if virtual environment exists
if not exist ".venv" (
    echo ERROR: Virtual environment not found. Creating one...
    python -m venv .venv
    echo Virtual environment created. Installing dependencies...
    call .venv\Scripts\pip install -r requirements.txt
    echo Dependencies installed.
)

REM Check if port 8000 is already in use
echo Checking if port 8000 is available...
netstat -ano | findstr :8000 > nul
if not errorlevel 1 (
    echo WARNING: Port 8000 is already in use.
    echo Please stop the existing process or use a different port.
    pause
    exit /b 1
)

REM Start the API server
echo.
echo Starting ZAS Agent API Server...
echo.
call .venv\Scripts\python main.py

pause
