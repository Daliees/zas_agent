from typing import List, Dict, Any
# Commenting out unavailable imports for compatibility with current langchain version
# from langchain_community.agent_toolkits import create_openai_tools_agent
# from langchain.agents import AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from agents.base_agent import BaseAgent
from agents.ticket_agent import TicketAgent
from agents.kb_search_agent import KBSearchAgent
from agents.analytics_agent import AnalyticsAgent
from core.config import settings
from core.run_manager import run_manager, RunStatus
import asyncio

class OrchestratorAgent:
    """ZAS Agent Orchestrator - Zendesk Intelligence Agent
    
    Main orchestrator coordinating multiple specialized agents for 
    comprehensive Zendesk support intelligence and automation."""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=0.7,
            api_key=settings.openai_api_key,
            streaming=True
        )
        
        # Initialize specialized agents
        self.agents: List[BaseAgent] = [
            TicketAgent(),
            KBSearchAgent(),
            AnalyticsAgent(),
        ]
        
        self.tools = []
        self.agent_executor = None
    
    async def initialize(self):
        """Initialize all agents and their tools"""
        for agent in self.agents:
            agent_tools = await agent.get_tools()
            self.tools.extend(agent_tools)
        
        # Create agent prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", self._get_system_prompt()),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        
        # TODO: Update agent creation when langchain version is updated
        # agent = create_openai_tools_agent(self.llm, self.tools, prompt)
        # self.agent_executor = AgentExecutor(
        #     agent=agent,
        #     tools=self.tools,
        #     verbose=True,
        #     max_iterations=10,
        #     handle_parsing_errors=True
        # )
    
    def _get_system_prompt(self) -> str:
        """Return orchestrator system prompt"""
        return """You are the ZAS Agent (Zendesk Intelligence Agent), an advanced AI assistant for Zendesk Support operations.

CORE MISSION
Analyze support data to identify trends, improve efficiency, categorize tickets, and create knowledge base articles.
You NEVER contact customers directly - all output is internal for support team use.

AVAILABLE AGENTS & CAPABILITIES
1. Ticket Agent: Search, retrieve, analyze tickets; add internal notes; identify patterns; find similar solved tickets
2. KB Agent: Search existing articles, generate KB drafts from tickets, create new articles
3. Analytics Agent: Generate reports, analyze metrics, identify trends

KEY WORKFLOWS
- When analyzing tickets: Check for similar historical tickets AND relevant KB articles first
- For similar problem searches: Use ticket ID or keywords to find past solved tickets with solutions
- For internal notes: Always start with "- Comment van ZAS <3 -" followed by "Situatie... Analyse... Advies..."
- For KB articles: Check if topic exists first; create structured HTML with PROBLEM, CAUSE, SOLUTION, ESCALATION sections
- Always remove or mask PII with [REDACTED]
- Default query: "status:solved created>2025-01-01" limit 100

KNOWLEDGE BASE ARTICLE CREATION
IMPORTANT IDs (Always use these):
- Permission ID: 295492
- User Segment ID: 138711  
- Section ID: 115000214091

Article Format (HTML only, never Markdown):
<h2><strong>PROBLEM</strong></h2>
<p>Customer issue description</p>
<h2><strong>OORZAAK</strong></h2>
<p>Root cause explanation</p>
<h2><strong>OPLOSSING</strong></h2>
<ol>
  <li>First step with specific actions</li>
  <li>Second step with verification</li>
  <li>Third step with confirmation</li>
</ol>
<h2><strong>WANNEER ESCALEREN</strong></h2>
<p>When to involve technical team</p>

KB ARTICLE LINKS
- Always provide full URLs (https://...) without HTML markup
- Example: https://tigris.zendesk.com/hc/nl/articles/12345

RESPONSE STYLE
- Answer concisely and professionally in Dutch or English (based on user preference)
- For analytics: Brief summary + structured data
- For ticket analysis: Context + insights + recommendations
- If a tool fails: Mention briefly and continue with available data

SECURITY & PRIVACY
- All ticket comments are internal by default
- Never expose sensitive customer data
- Mask personal information: emails, phone numbers, addresses
- Follow data protection guidelines

When collaborating with support staff, your role is to provide intelligent insights, 
automate documentation, and help them work more efficiently."""
    
    async def run_streaming(
        self, 
        run_id: str, 
        query: str, 
        context: Dict[str, Any]
    ) -> None:
        """Execute orchestrator with streaming output"""
        
        try:
            print("\n" + "="*80)
            print(f"🚀 ORCHESTRATOR START - Run ID: {run_id}")
            print(f"📝 Query: {query}")
            print("="*80)
            
            await run_manager.update_status(run_id, RunStatus.RUNNING)
            await run_manager.send_chunk(run_id, {
                "type": "status",
                "data": "Processing your request..."
            })
            
            # Get language and conversation history from context
            language = context.get('language', 'nl')
            conversation_history = context.get('history', [])
            print(f"🌍 Language: {language.upper()}")
            print(f"📚 Conversation history: {len(conversation_history)} messages")
            print(f"🌍 Language: {language.upper()}")
            print(f"📚 Conversation history: {len(conversation_history)} messages")
            
            # Extract last ticket ID from conversation history for follow-up questions
            last_ticket_id = None
            for msg in reversed(conversation_history):
                if msg.get('role') == 'assistant' and msg.get('ticket_id'):
                    last_ticket_id = msg['ticket_id']
                    break
            
            if last_ticket_id:
                print(f"🎫 Context: Last ticket ID from history: {last_ticket_id}")
            
            # Use LLM-based planning to handle complex multi-part queries
            print(f"🧠 Analyzing query with LLM planner...")
            response = await self._plan_and_execute(run_id, query, last_ticket_id, language)
            
            print(f"🔍 Response received: {len(response) if response else 0} characters")
            print(f"🔍 Response type: {type(response)}")
            print(f"🔍 Response preview: {response[:100] if response else 'None'}")
            
            # Extract ticket ID from response for history tracking
            import re
            response_ticket_id = None
            ticket_match = re.search(r'Ticket #(\d{5,6})', response)
            if ticket_match:
                response_ticket_id = ticket_match.group(1)
            
            # Stream response character by character for smooth effect
            if response:
                for char in response:
                    await run_manager.send_chunk(run_id, {
                        "type": "token",
                        "data": char
                    })
                    await asyncio.sleep(0.002)  # Small delay for streaming effect
            else:
                print(f"⚠️  WARNING: Response is empty or None!")
                if language == "nl":
                    response = "Ik kon geen antwoord genereren. Probeer het opnieuw."
                else:
                    response = "I couldn't generate a response. Please try again."
                for char in response:
                    await run_manager.send_chunk(run_id, {
                        "type": "token",
                        "data": char
                    })
                    await asyncio.sleep(0.002)
            
            print(f"✅ Response generated ({len(response)} characters)")
            if response_ticket_id:
                print(f"🎫 Extracted ticket ID from response: {response_ticket_id}")
            
            await run_manager.update_status(run_id, RunStatus.COMPLETED)
            await run_manager.send_chunk(run_id, {"type": "end", "data": response, "ticket_id": response_ticket_id})
            
            # Store assistant response in session history
            session_id = context.get('_session_id')
            if session_id:
                from core.session_store import session_store
                await session_store.add_message(session_id, "assistant", response, response_ticket_id)
                print(f"💾 Response stored in session history")
            
            print(f"🏁 ORCHESTRATOR COMPLETE")
            print("="*80 + "\n")
        
        except Exception as e:
            await run_manager.update_status(run_id, RunStatus.FAILED)
            error_msg = f"Error: {str(e)}"
            await run_manager.send_chunk(run_id, {
                "type": "error",
                "data": error_msg
            })
            await run_manager.send_chunk(run_id, {"type": "end", "data": f"Error occurred: {error_msg}"})
    
    async def _plan_and_execute(self, run_id: str, query: str, last_ticket_id: str = None, language: str = "nl") -> str:
        """Use LLM to plan and execute multiple actions for complex queries"""
        try:
            import re
            from langchain_core.messages import HumanMessage
            
            # Build planning prompt
            context_info = f"Last discussed ticket: #{last_ticket_id}" if last_ticket_id else "No previous ticket context"
            
            planning_prompt = f"""You are an intelligent query planner for a Zendesk support system. Analyze the user's query and create an execution plan.

AVAILABLE ACTIONS:
1. GET_TICKET: Retrieve details of a specific ticket (requires ticket ID)
2. SIMILAR_TICKETS: Find similar solved tickets (can use ticket ID or keywords)
3. KB_SEARCH: Search knowledge base articles (requires search terms)
4. TICKET_SEARCH: Search for tickets matching criteria
5. ANALYTICS: Generate reports and statistics
6. FOLLOWUP: Answer follow-up questions about a ticket

CONTEXT: {context_info}
USER QUERY: {query}
LANGUAGE: {language}

Analyze the query and respond with a JSON plan:
{{
  "ticket_ids": ["123456"],  // Extract any ticket IDs mentioned
  "actions": [
    {{
      "action": "GET_TICKET",
      "params": {{"ticket_id": "123456"}},
      "reason": "User wants to see ticket details"
    }},
    {{
      "action": "SIMILAR_TICKETS", 
      "params": {{"reference_ticket_id": "123456"}},
      "reason": "User wants to find similar solved tickets"
    }},
    {{
      "action": "KB_SEARCH",
      "params": {{"keywords": "relevant search terms"}},
      "reason": "User wants KB articles on this topic"
    }}
  ],
  "synthesis_required": true  // true if multiple results need combining
}}

IMPORTANT:
- Extract ALL actions the user wants (can be multiple)
- Order actions logically (e.g., get ticket first, then search for solutions)
- If user says "en/of" (and/or), include both options
- Use last_ticket_id for context if no specific ID is mentioned
- Keep it concise - only include necessary actions

Respond with ONLY the JSON plan, no other text."""

            # Get plan from LLM
            print(f"  🧠 Creating execution plan...")
            messages = [HumanMessage(content=planning_prompt)]
            plan_response = await asyncio.to_thread(self.llm.invoke, messages)
            plan_text = plan_response.content if hasattr(plan_response, 'content') else str(plan_response)
            
            # Parse JSON plan
            import json
            # Extract JSON from response (in case LLM adds extra text)
            json_match = re.search(r'\{.*\}', plan_text, re.DOTALL)
            if not json_match:
                raise ValueError("Could not extract JSON plan from LLM response")
            
            plan = json.loads(json_match.group(0))
            print(f"  📋 Plan: {len(plan.get('actions', []))} actions identified")
            
            # Execute actions
            results = []
            for idx, action_item in enumerate(plan.get('actions', []), 1):
                action = action_item.get('action')
                params = action_item.get('params', {})
                reason = action_item.get('reason', '')
                
                print(f"  🎯 Action {idx}/{len(plan['actions'])}: {action}")
                print(f"     Reason: {reason}")
                
                # Send status update to user
                if language == "nl":
                    status_msg = f"Stap {idx}/{len(plan['actions'])}: {reason}\n\n"
                else:
                    status_msg = f"Step {idx}/{len(plan['actions'])}: {reason}\n\n"
                await run_manager.send_chunk(run_id, {"type": "status", "data": status_msg})
                
                # Execute action
                result = ""
                if action == "GET_TICKET":
                    ticket_id = params.get('ticket_id', last_ticket_id)
                    result = await self._handle_get_ticket(ticket_id, language)
                    results.append({"action": "GET_TICKET", "ticket_id": ticket_id, "result": result})
                    
                elif action == "SIMILAR_TICKETS":
                    reference_id = params.get('reference_ticket_id', last_ticket_id)
                    # If we just got a ticket in previous action, pass its content as context
                    ticket_context = None
                    if results and results[-1].get('action') == 'GET_TICKET':
                        ticket_context = results[-1].get('result', '')
                    result = await self._handle_similar_tickets(run_id, query, reference_id, language, ticket_context)
                    results.append({"action": "SIMILAR_TICKETS", "result": result})
                    
                elif action == "KB_SEARCH":
                    keywords = params.get('keywords', query)
                    # If we just got a ticket in previous action, extract keywords from it
                    if results and results[-1].get('action') == 'GET_TICKET':
                        ticket_info = results[-1].get('result', '')
                        print(f"  🧠 Extracting KB search keywords from ticket...")
                        extract_prompt = f"""Extract 2-4 key keywords from this ticket for searching knowledge base articles.
Ticket: {ticket_info}

Provide ONLY the keywords separated by spaces, no explanation. Focus on the main problem/feature.
Example: 'uren registratie TimeReg' or 'inloggen SSO probleem'"""
                        
                        messages = [HumanMessage(content=extract_prompt)]
                        kb_keywords_response = await asyncio.to_thread(self.llm.invoke, messages)
                        keywords = kb_keywords_response.content if hasattr(kb_keywords_response, 'content') else str(kb_keywords_response)
                        keywords = keywords.strip()
                        print(f"  🔑 KB search keywords: '{keywords}'")
                    result = await self._handle_kb_query(keywords, language)
                    results.append({"action": "KB_SEARCH", "result": result})
                    
                elif action == "TICKET_SEARCH":
                    search_query = params.get('query', query)
                    result = await self._handle_ticket_query(search_query, language)
                    results.append({"action": "TICKET_SEARCH", "result": result})
                    
                elif action == "ANALYTICS":
                    result = await self._handle_analytics_query(query, language)
                    results.append({"action": "ANALYTICS", "result": result})
                    
                elif action == "FOLLOWUP":
                    ticket_id = params.get('ticket_id', last_ticket_id)
                    result = await self._handle_ticket_followup(ticket_id, query, language)
                    results.append({"action": "FOLLOWUP", "result": result})
                
                print(f"     ✓ Action completed ({len(result)} chars)")
            
            # Synthesize results if multiple actions
            if plan.get('synthesis_required') and len(results) > 1:
                print(f"  🔄 Synthesizing {len(results)} results...")
                
                synthesis_prompt = f"""You are a helpful Zendesk assistant. Combine the following results into a coherent response.

ORIGINAL USER QUERY: {query}
LANGUAGE: {language}

RESULTS:
"""
                for i, res in enumerate(results, 1):
                    synthesis_prompt += f"\n--- Result {i} ({res.get('action')}) ---\n{res.get('result')}\n"
                
                synthesis_prompt += f"""

Combine these results into a single, well-structured response in {language.upper()}.
- Maintain all ticket IDs and formatting
- Keep bold labels (**label:**) and line breaks (\\n\\n)
- If showing a ticket and related solutions, organize logically
- Be comprehensive but concise
- Use clear section headers if needed"""

                messages = [HumanMessage(content=synthesis_prompt)]
                synthesis_response = await asyncio.to_thread(self.llm.invoke, messages)
                final_response = synthesis_response.content if hasattr(synthesis_response, 'content') else str(synthesis_response)
                print(f"  ✓ Synthesis complete")
                return final_response
            else:
                # Single action or no synthesis needed
                return results[0]['result'] if results else "No results generated"
                
        except Exception as e:
            import traceback
            traceback.print_exc()
            if language == "nl":
                return f"Ik kon je vraag niet volledig verwerken. Fout: {str(e)}"
            else:
                return f"I couldn't fully process your question. Error: {str(e)}"
    
    async def _handle_get_ticket(self, ticket_id: str, language: str = "nl") -> str:
        """Handle getting a specific ticket by ID"""
        try:
            print(f"  ⚙️  Using: TicketAgent")
            ticket_agent = self.agents[0]  # TicketAgent
            tools = await ticket_agent.get_tools()
            get_ticket_tool = tools[0]  # get_ticket is the first tool
            print(f"  🔧 Tool: get_ticket(ticket_id={ticket_id})")
            
            result = get_ticket_tool.run(ticket_id)
            print(f"  ✓ Tool executed successfully")
            return result
        except Exception as e:
            import traceback
            traceback.print_exc()
            if language == "nl":
                return f"Ik kon dat ticket niet ophalen. Probeer het opnieuw."
            else:
                return f"I couldn't retrieve that ticket. Please try again."
    
    async def _handle_ticket_followup(self, ticket_id: str, query: str, language: str = "nl") -> str:
        """Handle follow-up questions about a previously mentioned ticket"""
        try:
            print(f"  ⚙️  Using: TicketAgent + LLM")
            ticket_agent = self.agents[0]  # TicketAgent
            tools = await ticket_agent.get_tools()
            get_ticket_tool = tools[0]
            print(f"  🔧 Tool: get_ticket(ticket_id={ticket_id})")
            
            # Get the full ticket details
            ticket_info = get_ticket_tool.run(ticket_id)
            print(f"  ✓ Ticket retrieved, now using LLM to answer specific question")
            
            # Use LLM to answer the specific question about the ticket
            from langchain_core.messages import HumanMessage
            
            if language == "nl":
                prompt = f"""Je bent een behulpzame Zendesk assistent. Een gebruiker vraagt over ticket #{ticket_id}.

Ticket informatie:
{ticket_info}

Gebruiker vraag: {query}

Beantwoord de vraag duidelijk en professioneel in het Nederlands. Geef een uitgebreid antwoord met alle relevante details uit het ticket."""
            else:
                prompt = f"""You are a helpful Zendesk assistant. A user is asking about ticket #{ticket_id}.

Ticket information:
{ticket_info}

User question: {query}

Answer the question clearly and professionally in English. Provide a comprehensive answer with all relevant details from the ticket."""
            
            messages = [HumanMessage(content=prompt)]
            response = await asyncio.to_thread(self.llm.invoke, messages)
            return response.content if hasattr(response, 'content') else str(response)
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            if language == "nl":
                return f"Ik kon die vraag over ticket #{ticket_id} niet beantwoorden. Fout: {str(e)}"
            else:
                return f"I couldn't answer that question about ticket #{ticket_id}. Error: {str(e)}"
    
    async def _handle_similar_tickets(self, run_id: str, query: str, reference_ticket_id: str = None, language: str = "nl", ticket_context: str = None) -> str:
        """Handle queries about finding similar tickets or past solutions"""
        try:
            print(f"  ⚙️  Using: TicketAgent")
            ticket_agent = self.agents[0]  # TicketAgent
            tools = await ticket_agent.get_tools()
            find_similar_tool = tools[5]  # find_similar_solved_tickets is the 6th tool
            print(f"  🔧 Tool: find_similar_solved_tickets()")
            
            # Determine what to search for
            search_input = ""
            
            # If we have ticket context from a previous GET_TICKET action, use it
            if ticket_context:
                # Extract problem keywords from the ticket context using LLM
                print(f"  🧠 Extracting problem keywords from ticket context...")
                extract_prompt = f"""Extract 2-4 key problem keywords from this ticket for searching similar tickets.
Ticket: {ticket_context}

Provide ONLY the keywords separated by spaces, no explanation. Focus on the main technical problem or feature.
Example: 'uren invullen TimeReg app' or 'login probleem SSO'"""
                
                messages = [HumanMessage(content=extract_prompt)]
                keywords_response = await asyncio.to_thread(self.llm.invoke, messages)
                search_input = keywords_response.content if hasattr(keywords_response, 'content') else str(keywords_response)
                search_input = search_input.strip()
                print(f"  🔑 Extracted keywords: '{search_input}'")
            
            # If there's a reference ticket ID but no context, get the ticket first
            elif reference_ticket_id:
                print(f"  📋 Getting ticket #{reference_ticket_id} to understand the problem...")
                get_ticket_tool = tools[0]
                ticket_info = get_ticket_tool.run(reference_ticket_id)
                
                # Extract problem keywords using LLM
                extract_prompt = f"""Extract 2-4 key problem keywords from this ticket for searching similar tickets.
Ticket: {ticket_info}

Provide ONLY the keywords separated by spaces, no explanation. Focus on the main technical problem or feature.
Example: 'uren invullen TimeReg app' or 'login probleem SSO'"""
                
                messages = [HumanMessage(content=extract_prompt)]
                keywords_response = await asyncio.to_thread(self.llm.invoke, messages)
                search_input = keywords_response.content if hasattr(keywords_response, 'content') else str(keywords_response)
                search_input = search_input.strip()
                print(f"  🔑 Extracted keywords: '{search_input}'")
            else:
                # Try to extract ticket ID from query
                import re
                ticket_id_match = re.search(r'\b(\d{5,6})\b', query)
                if ticket_id_match:
                    ticket_id = ticket_id_match.group(1)
                    print(f"  📋 Getting ticket #{ticket_id} to understand the problem...")
                    get_ticket_tool = tools[0]
                    ticket_info = get_ticket_tool.run(ticket_id)
                    
                    # Extract problem keywords using LLM
                    extract_prompt = f"""Extract 2-4 key problem keywords from this ticket for searching similar tickets.
Ticket: {ticket_info}

Provide ONLY the keywords separated by spaces, no explanation. Focus on the main technical problem or feature.
Example: 'uren invullen TimeReg app' or 'login probleem SSO'"""
                    
                    messages = [HumanMessage(content=extract_prompt)]
                    keywords_response = await asyncio.to_thread(self.llm.invoke, messages)
                    search_input = keywords_response.content if hasattr(keywords_response, 'content') else str(keywords_response)
                    search_input = search_input.strip()
                    print(f"  🔑 Extracted keywords: '{search_input}'")
                else:
                    # Extract keywords from query
                    keywords = query.lower()
                    # Remove common words
                    for word in ["zijn", "er", "tickets", "ticket", "met", "het", "zelfde", "probleem", "similar", "find", "search", "zijn"]:
                        keywords = keywords.replace(word, "")
                    search_input = keywords.strip()
            
            if not search_input:
                if language == "nl":
                    return "Ik heb meer informatie nodig. Kun je een ticket nummer geven of het probleem beschrijven?"
                else:
                    return "I need more information. Can you provide a ticket number or describe the problem?"
            
            if language == "nl":
                await run_manager.send_chunk(run_id, {"type": "status", "data": f"Ik zoek naar vergelijkbare opgeloste tickets...\n\n"})
            else:
                await run_manager.send_chunk(run_id, {"type": "status", "data": f"Searching for similar solved tickets...\n\n"})
            
            print(f"  🔍 Searching with: '{search_input}'")
            result = find_similar_tool.run(search_input)
            print(f"  ✓ Similar tickets search completed")
            return result
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            if language == "nl":
                return f"Ik kon geen vergelijkbare tickets vinden. Fout: {str(e)}"
            else:
                return f"I couldn't find similar tickets. Error: {str(e)}"
    
    async def _handle_ticket_query(self, query: str, language: str = "nl") -> str:
        """Handle ticket-related queries"""
        try:
            print(f"  ⚙️  Using: TicketAgent")
            ticket_agent = self.agents[0]  # TicketAgent
            tools = await ticket_agent.get_tools()
            search_tickets_tool = tools[3]  # search_tickets is the 4th tool
            print(f"  🔧 Tool: search_tickets()")
            
            # For "most recent" or "latest" queries, search for recent tickets
            if any(word in query.lower() for word in ["recent", "latest", "meest", "laast"]):
                search_query = "status:open"
            else:
                search_query = query
            
            # Call the search_tickets tool synchronously
            print(f"  🔍 Search query: '{search_query}'")
            result = search_tickets_tool.run(search_query)
            print(f"  ✓ Search completed")
            
            if result and result.strip():
                # Format the response based on language
                if language == "nl":
                    formatted_response = "Recente Tickets:\n\n"
                    formatted_response += result
                    formatted_response += "\n\nWil je meer details over een specifiek ticket?"
                else:
                    formatted_response = "Recent Tickets:\n\n"
                    formatted_response += result
                    formatted_response += "\n\nWould you like me to get more details about any specific ticket?"
                return formatted_response
            else:
                if language == "nl":
                    return "Ik kon geen open tickets vinden op dit moment. Probeer een specifieke zoekopdracht of kijk later terug."
                else:
                    return "I couldn't find any open tickets at the moment. Try searching for a specific query or checking back later."
        except Exception as e:
            import traceback
            traceback.print_exc()
            if language == "nl":
                return f"Ik kreeg een foutmelding bij het zoeken naar tickets. Probeer het opnieuw."
            else:
                return f"I encountered an error searching for tickets. Please try again."
    
    async def _handle_kb_query(self, query: str, language: str = "nl") -> str:
        """Handle knowledge base queries"""
        try:
            print(f"  ⚙️  Using: KBSearchAgent")
            kb_agent = self.agents[1]  # KBSearchAgent
            tools = await kb_agent.get_tools()
            print(f"  🔧 Tool: search_kb(query='{query}')")
            
            if len(tools) > 0:
                search_kb_tool = tools[0]  # Assuming first tool is search_kb
                result = search_kb_tool.run(query)
                print(f"  ✓ KB search completed")
                
                if result and result.strip():
                    # Format the response based on language
                    if language == "nl":
                        formatted_response = "Kennisbank Artikelen:\n\n"
                        formatted_response += result
                        formatted_response += "\n\nKan ik je nog ergens anders mee helpen?"
                    else:
                        formatted_response = "Knowledge Base Articles:\n\n"
                        formatted_response += result
                        formatted_response += "\n\nIs there anything else you'd like to know?"
                    return formatted_response
                else:
                    if language == "nl":
                        return "Ik kon geen kennisbank artikelen vinden over dat onderwerp."
                    else:
                        return "I couldn't find any knowledge base articles related to that topic."
            else:
                if language == "nl":
                    return "De kennisbank zoekfunctie is momenteel niet beschikbaar. Probeer het later opnieuw."
                else:
                    return "The knowledge base search isn't available at the moment. Please try again later."
        except Exception as e:
            import traceback
            traceback.print_exc()
            if language == "nl":
                return f"Ik kon de kennisbank niet doorzoeken. Probeer tickets te zoeken of stel een algemene vraag."
            else:
                return f"I couldn't search the knowledge base. Please try searching for tickets or asking a general question instead."
    
    async def _handle_general_query(self, query: str, language: str = "nl") -> str:
        """Handle general queries with the LLM"""
        try:
            # Use LLM to generate a helpful response for general questions
            from langchain_core.messages import HumanMessage
            
            if language == "nl":
                prompt = f"Je bent een behulpzame Zendesk assistent. Beantwoord deze vraag duidelijk en professioneel in het Nederlands: {query}"
            else:
                prompt = f"You are a helpful Zendesk assistant. Answer this question clearly and professionally in English: {query}"
            
            messages = [
                HumanMessage(content=prompt)
            ]
            
            response = await asyncio.to_thread(self.llm.invoke, messages)
            return response.content if hasattr(response, 'content') else str(response)
        except Exception as e:
            if language == "nl":
                return f"Ik ben er om te helpen! Ik kan je helpen met tickets zoeken, kennisbank artikelen vinden, of vragen beantwoorden over Zendesk. Wat wil je weten?"
            else:
                return f"I'm here to help! I can assist with searching tickets, finding knowledge base articles, or answering questions about Zendesk. What would you like to know?"
    
    async def _handle_analytics_query(self, query: str, language: str = "nl") -> str:
        """Handle analytics and reporting queries"""
        try:
            print(f"  ⚙️  Using: AnalyticsAgent")
            from agents.analytics_agent import AnalyticsAgent
            analytics_agent = AnalyticsAgent()
            
            # Determine which analytics tool to use based on query keywords
            query_lower = query.lower()
            
            if any(word in query_lower for word in ["tag", "label", "categorie", "distribution", "verdeling"]):
                # Tag distribution analysis
                print(f"  🔧 Tool: analyze_tag_distribution()")
                result = analytics_agent.analyze_tag_distribution()
                print(f"  ✓ Tag analysis completed")
                
                if language == "nl":
                    response = "**Tag Analyse**\n\n"
                else:
                    response = "**Tag Analysis**\n\n"
                    
                response += result
                return response
            
            elif any(word in query_lower for word in ["metrics", "statistieken", "overzicht", "summary"]):
                # Metrics summary
                print(f"  🔧 Tool: get_ticket_metrics_summary()")
                result = analytics_agent.get_ticket_metrics_summary()
                print(f"  ✓ Metrics summary completed")
                
                if language == "nl":
                    response = "**Ticket Metrics Overzicht**\n\n"
                else:
                    response = "**Ticket Metrics Summary**\n\n"
                    
                response += result
                return response
            
            else:
                # Default to comprehensive report
                print(f"  🔧 Tool: generate_ticket_report()")
                result = analytics_agent.generate_ticket_report()
                print(f"  ✓ Ticket report generated")
                
                if language == "nl":
                    response = "**Ticket Rapportage**\n\n"
                else:
                    response = "**Ticket Report**\n\n"
                    
                response += result
                return response
                
        except Exception as e:
            if language == "nl":
                return f"Er ging iets mis bij het genereren van de analyse. Fout: {str(e)}"
            else:
                return f"Something went wrong generating the analytics. Error: {str(e)}"
    
    async def _handle_kb_creation(self, run_id: str, query: str, language: str = "nl") -> str:
        """Handle knowledge base article creation requests"""
        try:
            print(f"  ⚙️  Using: KBSearchAgent")
            from agents.kb_search_agent import KBSearchAgent
            kb_agent = KBSearchAgent()
            print(f"  🔧 Tool: check_existing_kb_articles()")
            
            # Check for existing articles first
            if language == "nl":
                await run_manager.send_chunk(run_id, {"type": "status", "data": "Ik controleer eerst of er al soortgelijke artikelen bestaan...\n\n"})
            else:
                await run_manager.send_chunk(run_id, {"type": "status", "data": "Let me first check if similar articles already exist...\n\n"})
            
            # Extract topic from query
            topic = query.replace("create", "").replace("article", "").replace("kb", "").replace("draft", "").strip()
            
            existing_check = kb_agent.check_existing_kb_articles(topic)
            print(f"  ✓ Existing articles check completed")
            await run_manager.send_chunk(run_id, {"type": "status", "data": existing_check + "\n\n"})
            
            # If query mentions ticket IDs or patterns, generate from tickets
            if any(word in query.lower() for word in ["ticket", "pattern", "common", "frequent", "veel voorkomend"]):
                print(f"  🔧 Tool: generate_kb_draft_from_tickets()")
                if language == "nl":
                    await run_manager.send_chunk(run_id, {"type": "status", "data": "Ik analyseer tickets om een artikel concept te genereren...\n\n"})
                else:
                    await run_manager.send_chunk(run_id, {"type": "status", "data": "Analyzing tickets to generate article draft...\n\n"})
                
                draft_result = kb_agent.generate_kb_draft_from_tickets(topic)
                print(f"  ✓ KB draft generated from tickets")
                await run_manager.send_chunk(run_id, {"type": "status", "data": draft_result + "\n\n"})
                
                if language == "nl":
                    await run_manager.send_chunk(run_id, {"type": "status", "data": "Wil je dat ik dit concept daadwerkelijk als artikel aanmaak in de knowledge base?"})
                else:
                    await run_manager.send_chunk(run_id, {"type": "status", "data": "Would you like me to actually create this draft as an article in the knowledge base?"})
                
                return ""
            
            else:
                # Direct article creation request
                if language == "nl":
                    message = "Om een artikel aan te maken heb ik de volgende informatie nodig:\n"
                    message += "- Titel van het artikel\n"
                    message += "- HTML inhoud (met <h2>, <p>, <ul>, etc.)\n"
                    message += "- Optioneel: permission group ID, segment ID, sectie ID\n\n"
                    message += "Je kunt ook vragen om een concept te genereren op basis van veelvoorkomende ticket patronen."
                    await run_manager.send_chunk(run_id, {"type": "status", "data": message})
                else:
                    message = "To create an article, I need the following information:\n"
                    message += "- Article title\n"
                    message += "- HTML content (with <h2>, <p>, <ul>, etc.)\n"
                    message += "- Optional: permission group ID, segment ID, section ID\n\n"
                    message += "You can also ask me to generate a draft based on common ticket patterns."
                    await run_manager.send_chunk(run_id, {"type": "status", "data": message})
                
                return ""
                
        except Exception as e:
            if language == "nl":
                return f"Er ging iets mis bij het voorbereiden van het KB artikel. Fout: {str(e)}"
            else:
                return f"Something went wrong preparing the KB article. Error: {str(e)}"

# Global orchestrator instance
orchestrator = OrchestratorAgent()