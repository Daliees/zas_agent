from typing import Dict, Any, Optional, AsyncGenerator
from uuid import uuid4
import asyncio
from datetime import datetime
from enum import Enum

class RunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class RunManager:
    """Manage agent runs and their streaming outputs"""
    
    def __init__(self):
        self._runs: Dict[str, Dict[str, Any]] = {}
        self._queues: Dict[str, asyncio.Queue] = {}
        self._lock = asyncio.Lock()
    
    async def create_run(self, session_id: str, query: str) -> str:
        """Create a new run"""
        run_id = str(uuid4())
        
        async with self._lock:
            self._runs[run_id] = {
                "run_id": run_id,
                "session_id": session_id,
                "query": query,
                "status": RunStatus.PENDING,
                "created_at": datetime.now(),
                "output": []
            }
            self._queues[run_id] = asyncio.Queue()
        
        return run_id
    
    async def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Get run information"""
        return self._runs.get(run_id)
    
    async def update_status(self, run_id: str, status: RunStatus):
        """Update run status"""
        if run_id in self._runs:
            self._runs[run_id]["status"] = status
    
    async def send_chunk(self, run_id: str, chunk: Dict[str, Any]):
        """Send a chunk of data to the run's queue"""
        if run_id in self._queues:
            await self._queues[run_id].put(chunk)
    
    async def stream_run(self, run_id: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream run output"""
        if run_id not in self._queues:
            print(f"⚠️  WARNING: Queue not found for run_id: {run_id}")
            return
        
        queue = self._queues[run_id]
        print(f"🎬 Starting stream for run_id: {run_id}")
        
        while True:
            try:
                chunk = await asyncio.wait_for(queue.get(), timeout=30.0)
                
                # Always yield the chunk first, even if it's "end"
                yield chunk
                
                # Then check if we should stop
                if chunk.get("type") == "end":
                    print(f"🛑 Stream ended for run_id: {run_id}")
                    break
                
            except asyncio.TimeoutError:
                # Send keepalive
                print(f"💓 Sending keepalive for run_id: {run_id}")
                yield {"type": "keepalive"}
    
    async def cleanup_run(self, run_id: str):
        """Clean up run data"""
        async with self._lock:
            if run_id in self._queues:
                del self._queues[run_id]

# Global run manager instance
run_manager = RunManager()