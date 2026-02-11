from typing import List, Optional
from langchain.tools import tool, BaseTool
from agents.base_agent import BaseAgent
from core.config import settings
import httpx

class TicketAgent(BaseAgent):
    """Comprehensive Zendesk Ticket Operations Agent
    
    Handles all ticket-related operations including:
    - Searching and retrieving tickets
    - Adding internal notes
    - Analyzing ticket metrics and patterns
    - Generating insights and recommendations
    """
    
    def __init__(self):
        super().__init__(
            name="Ticket Agent",
            description="""Zendesk ticket specialist handling search, retrieval, analysis, 
            and internal documentation. Provides insights on ticket patterns, 
            response times, and customer issues."""
        )
    
    async def get_tools(self) -> List[BaseTool]:
        """Return comprehensive ticket tools"""
        
        @tool
        def get_ticket(ticket_id: str) -> str:
            """Retrieve a Zendesk ticket by ID with full details including status, 
            subject, description, priority, and assignee information."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/tickets/{ticket_id}.json",
                    auth=settings.zendesk_auth,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    ticket = response.json()["ticket"]
                    result = f"**Ticket #{ticket['id']}:** {ticket['subject']}\n\n"
                    result += f"**Status:** {ticket['status']}\n\n"
                    result += f"**Priority:** {ticket.get('priority', 'N/A')}\n\n"
                    result += f"**Type:** {ticket.get('type', 'N/A')}\n\n"
                    result += f"**Created:** {ticket.get('created_at', 'N/A')}\n\n"
                    result += f"**Updated:** {ticket.get('updated_at', 'N/A')}\n\n"
                    result += f"**Description:**\n\n{ticket['description']}"
                    return result
                else:
                    return f"Could not find ticket {ticket_id}"
            except Exception as e:
                return f"Error retrieving ticket: {str(e)}"
        
        @tool
        def ticket_comments(ticket_id: str) -> str:
            """Get all comments for a specific ticket, including public and internal notes.
            Useful for understanding the full conversation history."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/tickets/{ticket_id}/comments.json",
                    auth=settings.zendesk_auth,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    comments = response.json()["comments"]
                    if not comments:
                        return f"No comments found for ticket {ticket_id}"
                    
                    result = f"**Comments for Ticket #{ticket_id}:**\n\n"
                    for comment in comments:
                        comment_type = "Internal" if not comment.get("public", True) else "Public"
                        author_id = comment.get("author_id", "Unknown")
                        created = comment.get("created_at", "Unknown time")
                        body = comment.get("body", "")
                        result += f"**[{comment_type}]** Author ID {author_id}\n\n**Created:** {created}\n\n{body}\n\n---\n\n"
                    return result
                else:
                    return f"Could not retrieve comments for ticket {ticket_id}"
            except Exception as e:
                return f"Error retrieving comments: {str(e)}"
        
        @tool
        def add_internal_comment(ticket_id: str, comment: str) -> str:
            """Add an internal note to a Zendesk ticket. Always start comments with 
            '- Comment van ZAS <3 -' to identify AI-generated notes."""
            try:
                formatted_comment = f"- Comment van ZAS <3 -\n\n{comment}"
                
                payload = {
                    "ticket": {
                        "comment": {
                            "body": formatted_comment,
                            "public": False
                        }
                    }
                }
                
                response = httpx.put(
                    f"{settings.zendesk_base_url}/tickets/{ticket_id}.json",
                    auth=settings.zendesk_auth,
                    json=payload,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return f"Internal comment added to ticket #{ticket_id}"
                else:
                    return f"Error adding comment: {response.status_code}"
            except Exception as e:
                return f"Error: {str(e)}"
        
        @tool
        def search_tickets(query: str) -> str:
            """Search for Zendesk tickets. Query can be 'open', 'closed', or a specific 
            status:open/closed search. Supports Zendesk search syntax like 
            'status:open created>2025-01-01' or 'priority:high'."""
            try:
                # Build the search query
                if query.lower() == "open":
                    search_query = "status:open"
                elif query.lower() == "closed":
                    search_query = "status:closed"
                elif query.lower() in ["recent", "latest", "all"]:
                    search_query = "status:open"
                else:
                    search_query = f"type:ticket {query}"
                
                response = httpx.get(
                    f"{settings.zendesk_base_url}/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": search_query},
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("results", [])
                    
                    if not results:
                        return "No tickets found matching that search."
                    
                    # Format results nicely with spacing
                    ticket_list = []
                    for ticket in results[:10]:  # Limit to first 10
                        ticket_id = ticket.get('id', 'N/A')
                        subject = ticket.get('subject', 'N/A')
                        status = ticket.get('status', 'N/A')
                        priority = ticket.get('priority', 'N/A')
                        ticket_list.append(
                            f"**Ticket #{ticket_id}:** {subject}\n\n"
                            f"  **Status:** {status} | **Priority:** {priority}"
                        )
                    
                    return "\n\n".join(ticket_list)
                else:
                    return f"Error searching tickets: {response.status_code}"
            except Exception as e:
                return f"Error during search: {str(e)}"
        
        @tool
        def analyze_ticket_patterns(query: str = "status:solved created>2025-01-01", limit: int = 50) -> str:
            """Analyze ticket patterns to identify common issues, trends, and areas for improvement.
            Returns insights about ticket volume, common subjects, and potential knowledge gaps."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": f"type:ticket {query}"},
                    timeout=15.0
                )
                
                if response.status_code == 200:
                    tickets = response.json().get("results", [])[:limit]
                    
                    if not tickets:
                        return "No tickets found for analysis."
                    
                    # Basic pattern analysis
                    statuses = {}
                    priorities = {}
                    common_words = {}
                    
                    for ticket in tickets:
                        status = ticket.get('status', 'unknown')
                        statuses[status] = statuses.get(status, 0) + 1
                        
                        priority = ticket.get('priority', 'unknown')
                        priorities[priority] = priorities.get(priority, 0) + 1
                        
                        subject = ticket.get('subject', '').lower()
                        words = subject.split()
                        for word in words:
                            if len(word) > 4:  # Only count meaningful words
                                common_words[word] = common_words.get(word, 0) + 1
                    
                    # Format results
                    result = f"Ticket Pattern Analysis ({len(tickets)} tickets):\n\n"
                    result += "Status Distribution:\n"
                    for status, count in sorted(statuses.items(), key=lambda x: x[1], reverse=True):
                        result += f"  {status}: {count}\n"
                    
                    result += "\nPriority Distribution:\n"
                    for priority, count in sorted(priorities.items(), key=lambda x: x[1], reverse=True):
                        result += f"  {priority}: {count}\n"
                    
                    result += "\nTop Keywords in Subjects:\n"
                    top_words = sorted(common_words.items(), key=lambda x: x[1], reverse=True)[:10]
                    for word, count in top_words:
                        result += f"  {word}: {count} occurrences\n"
                    
                    return result
                else:
                    return f"Error analyzing tickets: {response.status_code}"
            except Exception as e:
                return f"Error during analysis: {str(e)}"
        
        @tool
        def find_similar_solved_tickets(ticket_id_or_keywords: str) -> str:
            """Find similar solved tickets that might have solutions for the current problem.
            
            Input can be:
            - A ticket ID (e.g., '127813') to find tickets with similar problems
            - Keywords describing the problem (e.g., 'goedkeurder', 'print', 'login issue')
            
            Returns solved tickets with their solutions from comments, helpful for finding 
            past resolutions to similar issues."""
            try:
                # Check if input is a ticket ID
                search_keywords = ""
                if ticket_id_or_keywords.isdigit():
                    # Get the ticket to extract keywords
                    ticket_response = httpx.get(
                        f"{settings.zendesk_base_url}/tickets/{ticket_id_or_keywords}.json",
                        auth=settings.zendesk_auth,
                        timeout=10.0
                    )
                    
                    if ticket_response.status_code == 200:
                        ticket = ticket_response.json()["ticket"]
                        subject = ticket.get('subject', '')
                        description = ticket.get('description', '')
                        
                        # Extract meaningful keywords from subject
                        words = subject.lower().split()
                        keywords = [w for w in words if len(w) > 3 and w not in ['the', 'een', 'het', 'van', 'voor']]
                        search_keywords = ' '.join(keywords[:3])  # Use top 3 keywords
                    else:
                        return f"Could not find ticket {ticket_id_or_keywords}"
                else:
                    search_keywords = ticket_id_or_keywords
                
                if not search_keywords:
                    return "No valid keywords found to search for similar tickets."
                
                # Search for solved tickets with similar keywords
                search_query = f"status:solved {search_keywords}"
                
                response = httpx.get(
                    f"{settings.zendesk_base_url}/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": search_query},
                    timeout=15.0
                )
                
                if response.status_code == 200:
                    tickets = response.json().get("results", [])
                    
                    if not tickets:
                        return f"No similar solved tickets found for keywords: '{search_keywords}'"
                    
                    # Get details for top 5 similar tickets
                    result = f"Similar Solved Tickets (keywords: '{search_keywords}'):\n\n"
                    
                    for idx, ticket in enumerate(tickets[:5], 1):
                        ticket_id = ticket.get('id')
                        subject = ticket.get('subject', 'No subject')
                        created = ticket.get('created_at', 'Unknown')
                        
                        result += f"**{idx}. Ticket #{ticket_id}:** {subject}\n\n"
                        result += f"   **Created:** {created}\n\n"
                        
                        # Try to get the solution from comments
                        try:
                            comments_response = httpx.get(
                                f"{settings.zendesk_base_url}/tickets/{ticket_id}/comments.json",
                                auth=settings.zendesk_auth,
                                timeout=10.0
                            )
                            
                            if comments_response.status_code == 200:
                                comments = comments_response.json().get("comments", [])
                                # Get last few comments which likely contain the solution
                                if comments:
                                    last_comment = comments[-1] if comments else None
                                    if last_comment:
                                        solution = last_comment.get('body', '')[:200]  # First 200 chars
                                        result += f"   **Solution preview:** {solution}...\n\n"
                        except:
                            pass
                        
                        result += "\n"
                    
                    result += f"\nTip: Use get_ticket() and ticket_comments() to see full details and solutions."
                    return result
                else:
                    return f"Error searching for similar tickets: {response.status_code}"
                    
            except Exception as e:
                return f"Error finding similar tickets: {str(e)}"
        
        return [get_ticket, ticket_comments, add_internal_comment, search_tickets, analyze_ticket_patterns, find_similar_solved_tickets]