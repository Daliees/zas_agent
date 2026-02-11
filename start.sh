#!/bin/bash

# ZAS Agent Startup Script (Bash)
# This script starts all components needed to run the ZAS Agent

echo ""
echo "================================"
echo "  ZAS Agent - Startup Script"
echo "================================"
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found. Creating one..."
    python3 -m venv .venv
    echo "Virtual environment created. Installing dependencies..."
    ./.venv/bin/pip install -r requirements.txt
    echo "Dependencies installed."
fi

# Activate virtual environment
source .venv/bin/activate

# Check if port 8000 is already in use
echo "Checking if port 8000 is available..."
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null 2>&1 ; then
    echo "WARNING: Port 8000 is already in use."
    echo "Please stop the existing process or use a different port."
    read -p "Press Enter to exit"
    exit 1
fi

# Start the API server
echo ""
echo "Starting ZAS Agent API Server..."
echo "Open your browser to http://localhost:8000"
echo ""
python main.py

read -p "Press Enter to exit"
