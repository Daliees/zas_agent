# ZAS Agent - Quick Start Guide

This document explains how to start the ZAS Agent with all necessary components.

## Components

The ZAS Agent consists of:
1. **FastAPI Backend Server** - Handles API requests and orchestrates agents
2. **Frontend UI** - Web-based chat interface (served by the backend)
3. **Session Manager** - Manages chat sessions (in-memory)
4. **Run Manager** - Manages agent execution streams

All components run within a single Python application started by `main.py`.

## Prerequisites

- Python 3.10 or higher
- Virtual environment (created automatically if missing)
- Dependencies installed (see `requirements.txt`)

## Starting the Agent

### Option 1: Windows Batch Script (Recommended for Windows)

**Double-click** `start.bat` or run:
```cmd
start.bat
```

This script will:
- Create a virtual environment if it doesn't exist
- Install dependencies if needed
- Check if port 8000 is available
- Start the API server

### Option 2: PowerShell Script

Run in PowerShell:
```powershell
.\start.ps1
```

**Note:** If you get an execution policy error, run:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Option 3: Bash Script (Linux/Mac)

Make the script executable:
```bash
chmod +x start.sh
```

Then run:
```bash
./start.sh
```

### Option 4: Manual Start

```cmd
# Activate virtual environment
.venv\Scripts\activate

# Start the server
python main.py
```

## Accessing the Application

Once the server is running, open your browser and navigate to:

**http://localhost:8000**

You should see the ZAS Agent chat interface.

## Stopping the Application

Press `Ctrl+C` in the terminal where the server is running.

## Configuration

Before starting, ensure your `.env` file contains:
- `ZENDESK_SUBDOMAIN` - Your Zendesk instance subdomain
- `ZENDESK_EMAIL` - Your Zendesk login email
- `ZENDESK_API_TOKEN` - Your Zendesk API token
- `OPENAI_API_KEY` - Your OpenAI API key
- `ZAS_AGENT_API_KEY` - API key for frontend authentication

## Troubleshooting

### Port 8000 Already in Use

If you get "port already in use" error:

**Windows (PowerShell):**
```powershell
Get-Process | Where-Object {$_.MainWindowTitle -like "*Uvicorn*"} | Stop-Process -Force
```

**Windows (Command Prompt):**
```cmd
netstat -ano | findstr :8000
taskkill /F /PID <PID>
```

**Linux/Mac:**
```bash
lsof -i :8000
kill -9 <PID>
```

### Python Not Found

Ensure Python is installed and in your PATH:
```cmd
python --version
```

### Virtual Environment Issues

Delete the `.venv` directory and let the startup script recreate it:
```cmd
rmdir /s .venv
start.bat
```

## Architecture

```
┌─────────────┐
│   Browser   │─────http://localhost:8000────────┐
└─────────────┘                                    │
                                                   ▼
                        ┌──────────────────────────────┐
                        │   FastAPI Server (main.py)   │
                        ├──────────────────────────────┤
                        │ • Frontend (HTML, JS, CSS)   │
                        │ • API Endpoints              │
                        │ • Session Management         │
                        │ • Run Management             │
                        │ • Orchestrator Agent         │
                        └──────────────────────────────┘
```

## Environment Variables

All configuration is loaded from the `.env` file at startup. Required variables:

| Variable | Description |
|----------|-------------|
| `ZAS_AGENT_API_KEY` | API key for authentication |
| `OPENAI_API_KEY` | OpenAI API key for LLM |
| `ZENDESK_SUBDOMAIN` | Your Zendesk subdomain |
| `ZENDESK_EMAIL` | Zendesk email address |
| `ZENDESK_API_TOKEN` | Zendesk API token |
| `HOST` | Server host (default: 0.0.0.0) |
| `PORT` | Server port (default: 8000) |

## Support

For issues or questions, check the logs in the terminal window where the server is running.
