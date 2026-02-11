from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import asyncio
import os

from api.auth import verify_api_key
from core.session_store import session_store
from core.run_manager import run_manager
from orchestrator.orchestrator_agent import orchestrator

app = FastAPI(title="ZAS Agent API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get frontend path
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

class SessionRequest(BaseModel):
    ticket_id: Optional[str] = None
    user_id: Optional[str] = None

class QueryRequest(BaseModel):
    session_id: str
    query: str
    language: Optional[str] = "nl"  # Default to Dutch

class SessionResponse(BaseModel):
    session_id: str
    message: str

class RunResponse(BaseModel):
    run_id: str
    session_id: str
    status: str

@app.on_event("startup")
async def startup_event():
    """Initialize orchestrator on startup"""
    await orchestrator.initialize()

@app.get("/")
async def root():
    """Serve the frontend"""
    frontend_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "index.html")
    return FileResponse(frontend_file)

@app.get("/app.js")
async def serve_js():
    """Serve the app.js file"""
    js_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "app.js")
    return FileResponse(js_file, media_type="application/javascript")

@app.post("/session", response_model=SessionResponse, dependencies=[Depends(verify_api_key)])
async def create_session(request: SessionRequest):
    """Create a new chat session"""
    session_id = await session_store.create_session(
        ticket_id=request.ticket_id,
        user_id=request.user_id
    )
    
    return SessionResponse(
        session_id=session_id,
        message="Session created successfully"
    )

@app.post("/ask", response_model=RunResponse, dependencies=[Depends(verify_api_key)])
async def ask_question(request: QueryRequest):
    """Submit a query and get run_id for streaming"""
    
    # Verify session exists
    session = await session_store.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Create run
    run_id = await run_manager.create_run(request.session_id, request.query)
    
    # Add user message to history
    await session_store.add_message(request.session_id, "user", request.query)
    
    # Start async execution
    asyncio.create_task(execute_agent_run(run_id, request.session_id, request.query, request.language))
    
    return RunResponse(
        run_id=run_id,
        session_id=request.session_id,
        status="pending"
    )

async def execute_agent_run(run_id: str, session_id: str, query: str, language: str = "nl"):
    """Execute agent run in background"""
    session = await session_store.get_session(session_id)
    
    # Add language to session context
    session['language'] = language
    
    # Store session_id in a place where orchestrator can access after completion
    session['_session_id'] = session_id
    
    # Execute the orchestrator
    await orchestrator.run_streaming(run_id, query, session)

@app.get("/stream")
async def stream_response(run_id: str):
    """Stream agent response using Server-Sent Events"""
    
    run = await run_manager.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    async def event_generator():
        """Generate SSE events"""
        try:
            async for chunk in run_manager.stream_run(run_id):
                # Format as SSE
                event_type = chunk.get("type", "message")
                data = chunk.get("data", "")
                
                yield f"event: {event_type}\n"
                yield f"data: {data}\n\n"
                
                if event_type == "end":
                    break
        finally:
            await run_manager.cleanup_run(run_id)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

@app.get("/session/{session_id}")
async def get_session(session_id: str, api_key: str = Depends(verify_api_key)):
    """Get session information"""
    session = await session_store.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return session

@app.delete("/session/{session_id}")
async def delete_session(session_id: str, api_key: str = Depends(verify_api_key)):
    """Delete a session"""
    await session_store.delete_session(session_id)
    return {"message": "Session deleted"}