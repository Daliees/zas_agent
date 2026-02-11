# ZAS Agent Startup Script (PowerShell)
# This script starts all components needed to run the ZAS Agent

Write-Host ""
Write-Host "================================"
Write-Host "  ZAS Agent - Startup Script"
Write-Host "================================"
Write-Host ""

# Check if virtual environment exists
if (-not (Test-Path ".venv")) {
    Write-Host "Virtual environment not found. Creating one..."
    python -m venv .venv
    Write-Host "Virtual environment created. Installing dependencies..."
    & .\.venv\Scripts\pip install -r requirements.txt
    Write-Host "Dependencies installed."
}

# Check if port 8000 is already in use
Write-Host "Checking if port 8000 is available..."
$portInUse = netstat -ano | Select-String ":8000"
if ($portInUse) {
    Write-Host "WARNING: Port 8000 is already in use."
    Write-Host "Please stop the existing process or use a different port."
    Read-Host "Press Enter to exit"
    exit 1
}

# Start the API server
Write-Host ""
Write-Host "Starting ZAS Agent API Server..."
Write-Host "Open your browser to http://localhost:8000"
Write-Host ""
& .\.venv\Scripts\python main.py

Read-Host "Press Enter to exit"
