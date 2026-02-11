from typing import List
from langchain.tools import tool, BaseTool
from agents.base_agent import BaseAgent
from core.config import settings
import httpx
import json
from datetime import datetime

class AnalyticsAgent(BaseAgent):
    """Analytics and Reporting Agent
    
    Provides ticket analytics, metrics, and data export capabilities:
    - Generate ticket reports and statistics
    - Export ticket data for further analysis
    - Identify trends and patterns
    - Measure response times and resolution rates
    """
    
    def __init__(self):
        super().__init__(
            name="Analytics Agent",
            description="""Data analysis specialist for Zendesk tickets. 
            Generates reports, identifies trends, and exports data for analysis."""
        )
    
    async def get_tools(self) -> List[BaseTool]:
        """Return analytics and reporting tools"""
        
        @tool
        def generate_ticket_report(
            query: str = "status:solved created>2025-01-01", 
            limit: int = 100
        ) -> str:
            """Generate a comprehensive ticket report with statistics on volume, 
            resolution times, priorities, and trends. Default query looks at 
            solved tickets from 2025."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": f"type:ticket {query}"},
                    timeout=20.0
                )
                
                if response.status_code != 200:
                    return f"Error fetching tickets: {response.status_code}"
                
                tickets = response.json().get("results", [])[:limit]
                
                if not tickets:
                    return "No tickets found for report generation."
                
                # Calculate statistics
                total_tickets = len(tickets)
                status_counts = {}
                priority_counts = {}
                type_counts = {}
                
                for ticket in tickets:
                    status = ticket.get('status', 'unknown')
                    status_counts[status] = status_counts.get(status, 0) + 1
                    
                    priority = ticket.get('priority', 'unknown')
                    priority_counts[priority] = priority_counts.get(priority, 0) + 1
                    
                    ticket_type = ticket.get('type', 'unknown')
                    type_counts[ticket_type] = type_counts.get(ticket_type, 0) + 1
                
                # Build report
                report = f"=== TICKET REPORT ===\n"
                report += f"Query: {query}\n"
                report += f"Total Tickets: {total_tickets}\n"
                report += f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
                
                report += "Status Breakdown:\n"
                for status, count in sorted(status_counts.items(), key=lambda x: x[1], reverse=True):
                    percentage = (count / total_tickets * 100)
                    report += f"  {status}: {count} ({percentage:.1f}%)\n"
                
                report += "\nPriority Breakdown:\n"
                for priority, count in sorted(priority_counts.items(), key=lambda x: x[1], reverse=True):
                    percentage = (count / total_tickets * 100)
                    report += f"  {priority}: {count} ({percentage:.1f}%)\n"
                
                report += "\nType Breakdown:\n"
                for ttype, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
                    percentage = (count / total_tickets * 100)
                    report += f"  {ttype}: {count} ({percentage:.1f}%)\n"
                
                return report
            except Exception as e:
                return f"Error generating report: {str(e)}"
        
        @tool
        def get_ticket_metrics_summary(ticket_id: str) -> str:
            """Get metrics and metadata for a specific ticket including 
            creation time, update time, and current status."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/tickets/{ticket_id}.json",
                    auth=settings.zendesk_auth,
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    return f"Could not retrieve ticket metrics: {response.status_code}"
                
                ticket = response.json()["ticket"]
                
                metrics = f"Ticket #{ticket['id']} Metrics:\n\n"
                metrics += f"Subject: {ticket.get('subject', 'N/A')}\n"
                metrics += f"Status: {ticket.get('status', 'N/A')}\n"
                metrics += f"Priority: {ticket.get('priority', 'N/A')}\n"
                metrics += f"Type: {ticket.get('type', 'N/A')}\n"
                metrics += f"Created: {ticket.get('created_at', 'N/A')}\n"
                metrics += f"Updated: {ticket.get('updated_at', 'N/A')}\n"
                metrics += f"Assignee ID: {ticket.get('assignee_id', 'Unassigned')}\n"
                metrics += f"Requester ID: {ticket.get('requester_id', 'N/A')}\n"
                metrics += f"Tags: {', '.join(ticket.get('tags', [])) or 'None'}\n"
                
                return metrics
            except Exception as e:
                return f"Error retrieving metrics: {str(e)}"
        
        @tool
        def analyze_tag_distribution(query: str = "status:open", limit: int = 200) -> str:
            """Analyze tag distribution across tickets to identify common 
            categorizations and themes."""
            try:
                response = httpx.get(
                    f"{settings.zendesk_base_url}/search.json",
                    auth=settings.zendesk_auth,
                    params={"query": f"type:ticket {query}"},
                    timeout=15.0
                )
                
                if response.status_code != 200:
                    return f"Error fetching tickets: {response.status_code}"
                
                tickets = response.json().get("results", [])[:limit]
                
                if not tickets:
                    return "No tickets found for tag analysis."
                
                # Count tags
                tag_counts = {}
                tickets_without_tags = 0
                
                for ticket in tickets:
                    tags = ticket.get('tags', [])
                    if not tags:
                        tickets_without_tags += 1
                    for tag in tags:
                        tag_counts[tag] = tag_counts.get(tag, 0) + 1
                
                # Format results
                result = f"Tag Distribution Analysis ({len(tickets)} tickets):\n\n"
                result += f"Tickets without tags: {tickets_without_tags}\n\n"
                result += "Top Tags:\n"
                
                top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:15]
                for tag, count in top_tags:
                    percentage = (count / len(tickets) * 100)
                    result += f"  {tag}: {count} ({percentage:.1f}%)\n"
                
                return result
            except Exception as e:
                return f"Error analyzing tags: {str(e)}"
        
        return [generate_ticket_report, get_ticket_metrics_summary, analyze_tag_distribution]
