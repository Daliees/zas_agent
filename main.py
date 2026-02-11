import uvicorn
from api.server import app
from core.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "api.server:app",
        host=settings.host,
        port=settings.port,
        reload=False,  # Disable reload for stability
        log_level="info"
    )