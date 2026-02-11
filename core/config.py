import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    # Zendesk Configuration
    zendesk_subdomain: str = os.getenv("ZENDESK_SUBDOMAIN", "")
    zendesk_email: str = os.getenv("ZENDESK_EMAIL", "")
    zendesk_api_token: str = os.getenv("ZENDESK_API_TOKEN", "")
    
    # OpenAI Configuration
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    
    # ZAS Agent API Key
    zas_agent_api_key: str = os.getenv("ZAS_AGENT_API_KEY", "")
    
    # Redis (optional)
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Server Configuration
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8001"))
    
    @property
    def zendesk_base_url(self) -> str:
        return f"https://{self.zendesk_subdomain}.zendesk.com/api/v2"
    
    @property
    def zendesk_auth(self) -> tuple:
        return (f"{self.zendesk_email}/token", self.zendesk_api_token)
    
    class Config:
        env_file = ".env"

settings = Settings()