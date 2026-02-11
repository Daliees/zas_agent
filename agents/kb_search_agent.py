from typing import List, Optional
from langchain.tools import tool, BaseTool
from agents.base_agent import BaseAgent
from core.config import settings
import httpx

class KBSearchAgent(BaseAgent):
    """Comprehensive Knowledge Base Management Agent
    
    Handles all knowledge base operations including:
    - Searching and retrieving articles
    - Creating draft articles  
    - Generating KB content from solved tickets
    - Managing article metadata and structure
    """
    
    def __init__(self):
        super().__init__(
            name="KB Search Agent",
            description="""Knowledge Base specialist for searching, creating, and managing 
            Zendesk Guide articles. Generates HTML-formatted KB articles from ticket patterns 
            and ensures proper documentation of common issues."""
        )
    
    async def get_tools(self) -> List[BaseTool]:
        """Return comprehensive KB tools"""
        
        @tool
        def search_kb(query: str, limit: int = 5) -> str:
            """Search Zendesk Guide knowledge base for relevant articles. 
            Returns titles, URLs, and snippets. Always provide full URLs 
            (https://...) without HTML markup."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/help_center/articles/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": query, "per_page": limit},
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    results = response.json().get("results", [])[:limit]
                    
                    if not results:
                        return "No articles found"
                    
                    output = []
                    for article in results:
                        article_output = f"**Title:** {article['title']}\n\n"
                        article_output += f"**URL:** {article['html_url']}\n\n"
                        article_output += f"**Snippet:** {article.get('snippet', 'N/A')}"
                        output.append(article_output)
                    
                    return "\n\n---\n\n".join(output)
                
                return f"Error searching KB: {response.status_code}"
            except Exception as e:
                return f"Error searching KB: {str(e)}"
        
        @tool
        def get_article(article_id: str) -> str:
            """Retrieve full Zendesk Guide article content including body, 
            title, and metadata."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/help_center/articles/{article_id}.json",
                    auth=settings.zendesk_auth,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    article = response.json()["article"]
                    result = f"**Title:** {article['title']}\n\n"
                    result += f"**ID:** {article['id']}\n\n"
                    result += f"**Author ID:** {article.get('author_id', 'N/A')}\n\n"
                    result += f"**Created:** {article.get('created_at', 'N/A')}\n\n"
                    result += f"**URL:** {article.get('html_url', 'N/A')}\n\n"
                    result += f"**Body:**\n\n{article.get('body', 'No content')}"
                    return result
                
                return f"Error retrieving article: {response.status_code}"
            except Exception as e:
                return f"Error retrieving article: {str(e)}"
        
        @tool
        def generate_kb_draft_from_tickets(ticket_query: str = "status:solved", limit: int = 20) -> str:
            """Generate a knowledge base article draft by analyzing solved tickets.
            Identifies common problems and creates structured KB content with 
            PROBLEM, CAUSE, SOLUTION, and ESCALATION sections."""
            try:
                # Search for solved tickets
                response = httpx.get(
                    f"{settings.zendesk_base_url}/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": f"type:ticket {ticket_query}"},
                    timeout=15.0
                )
                
                if response.status_code != 200:
                    return f"Error searching tickets: {response.status_code}"
                
                tickets = response.json().get("results", [])[:limit]
                
                if not tickets:
                    return "No tickets found to generate draft from."
                
                # Analyze tickets for common patterns
                subjects = [t.get('subject', '') for t in tickets]
                descriptions = [t.get('description', '')[:200] for t in tickets]  # Limit length
                
                draft = f"Draft KB Article (based on {len(tickets)} tickets):\n\n"
                draft += "=== SUGGESTED STRUCTURE ===\n\n"
                draft += "<h2><strong>PROBLEM</strong></h2>\n"
                draft += "<p>[Describe the issue customers are experiencing]</p>\n\n"
                draft += "Common subjects found:\n"
                for i, subj in enumerate(subjects[:5], 1):
                    draft += f"{i}. {subj}\n"
                
                draft += "\n<h2><strong>CAUSE</strong></h2>\n"
                draft += "<p>[Explain why this problem occurs]</p>\n\n"
                
                draft += "<h2><strong>SOLUTION</strong></h2>\n"
                draft += "<ol>\n"
                draft += "  <li>Step 1: [First action]</li>\n"
                draft += "  <li>Step 2: [Second action]</li>\n"
                draft += "  <li>Step 3: [Verification]</li>\n"
                draft += "</ol>\n\n"
                
                draft += "<h2><strong>WHEN TO ESCALATE</strong></h2>\n"
                draft += "<p>[Conditions requiring technical team involvement]</p>\n"
                
                return draft
            except Exception as e:
                return f"Error generating draft: {str(e)}"
        
        @tool
        def create_draft_article(
            title: str, 
            body_html: str,
            section_id: int = 115000214091,
            locale: str = "nl"
        ) -> str:
            """Create a draft knowledge base article in Zendesk Guide.
            IMPORTANT: body_html must be valid HTML (not Markdown).
            Uses default section_id for ZAS concepts: 115000214091.
            
            Example HTML structure:
            <h2><strong>PROBLEM</strong></h2>
            <p>Description...</p>
            <h2><strong>SOLUTION</strong></h2>
            <ol><li>Step 1</li></ol>
            """
            try:
                payload = {
                    "article": {
                        "title": title,
                        "body": body_html,
                        "locale": locale,
                        "user_segment_id": 138711,  # Default segment
                        "permission_group_id": 295492,  # Default permission
                        "draft": True
                    }
                }
                
                response = httpx.post(
                    f"{settings.zendesk_base_url}/help_center/sections/{section_id}/articles.json",
                    auth=settings.zendesk_auth,
                    json=payload,
                    timeout=15.0
                )
                
                if response.status_code == 201:
                    article = response.json()["article"]
                    return f"Draft article created successfully!\nID: {article['id']}\nTitle: {article['title']}\nURL: {article.get('html_url', 'N/A')}"
                else:
                    return f"Error creating article: {response.status_code} - {response.text}"
            except Exception as e:
                return f"Error creating article: {str(e)}"
        
        @tool
        def check_existing_kb_articles(query: str) -> str:
            """Check if knowledge base articles already exist for a topic before creating new ones.
            Prevents duplicate content and identifies gaps."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/help_center/articles/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": query, "per_page": 10},
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    results = response.json().get("results", [])
                    
                    if not results:
                        return f"No existing articles found for '{query}'. Safe to create new article."
                    
                    output = f"Found {len(results)} existing articles for '{query}':\n\n"
                    for article in results:
                        output += f"- {article['title']}\n  URL: {article['html_url']}\n\n"
                    
                    output += "Consider updating existing articles instead of creating new ones."
                    return output
                
                return f"Error checking articles: {response.status_code}"
            except Exception as e:
                return f"Error: {str(e)}"
        
        return [search_kb, get_article, generate_kb_draft_from_tickets, create_draft_article, check_existing_kb_articles]