from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import asyncio
from uuid import uuid4

class SessionStore:
    """In-memory session store with TTL support"""
    
    def __init__(self, ttl_minutes: int = 60):
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._ttl = timedelta(minutes=ttl_minutes)
        self._lock = asyncio.Lock()
    
    async def create_session(self, ticket_id: Optional[str] = None, user_id: Optional[str] = None) -> str:
        """Create a new session and return session_id"""
        session_id = str(uuid4())
        
        async with self._lock:
            self._sessions[session_id] = {
                "session_id": session_id,
                "ticket_id": ticket_id,
                "user_id": user_id,
                "history": [],
                "context": {},
                "created_at": datetime.now(),
                "last_accessed": datetime.now()
            }
        
        return session_id
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data by session_id"""
        async with self._lock:
            session = self._sessions.get(session_id)
            
            if session:
                # Check TTL
                if datetime.now() - session["last_accessed"] > self._ttl:
                    del self._sessions[session_id]
                    return None
                
                session["last_accessed"] = datetime.now()
            
            return session
    
    async def update_session(self, session_id: str, **kwargs):
        """Update session data"""
        async with self._lock:
            if session_id in self._sessions:
                self._sessions[session_id].update(kwargs)
                self._sessions[session_id]["last_accessed"] = datetime.now()
    
    async def add_message(self, session_id: str, role: str, content: str, ticket_id: str = None):
        """Add a message to session history"""
        async with self._lock:
            if session_id in self._sessions:
                message = {
                    "role": role,
                    "content": content,
                    "timestamp": datetime.now().isoformat()
                }
                if ticket_id:
                    message["ticket_id"] = ticket_id
                self._sessions[session_id]["history"].append(message)
    
    async def delete_session(self, session_id: str):
        """Delete a session"""
        async with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]

# Global session store instance
session_store = SessionStore()