from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from langchain.tools import BaseTool
from langchain_openai import ChatOpenAI
from core.config import settings

class BaseAgent(ABC):
    """Base class for all specialized agents"""
    
    def __init__(self, name: str, description: str, temperature: float = 0.7):
        self.name = name
        self.description = description
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=temperature,
            api_key=settings.openai_api_key
        )
        self._tools: List[BaseTool] = []
    
    @abstractmethod
    async def get_tools(self) -> List[BaseTool]:
        """Return the tools available to this agent"""
        pass
    
    async def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Execute agent with query and context"""
        if not self._tools:
            self._tools = await self.get_tools()
        
        # Implement agent execution logic
        # This will be overridden in orchestrator
        return f"{self.name} processing: {query}"
    
    def get_system_prompt(self) -> str:
        """Return the system prompt for this agent"""
        return f"""You are {self.name}, a specialized AI assistant.
{self.description}

Your role is to help with specific tasks related to your expertise.
Always be helpful, accurate, and professional."""