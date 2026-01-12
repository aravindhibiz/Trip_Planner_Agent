"""
REST API Client for the Trip Planner Agent.

This simulates how you would interact with a deployed agent via HTTP API.
Currently uses the programmatic Runner, but shows the pattern for HTTP calls.

For actual deployment, replace the Runner calls with HTTP requests to:
    POST https://your-deployed-url.com/run
"""

import asyncio
import json
from typing import Dict, Any, List
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from trip_planner_agent import root_agent

load_dotenv()


class TripPlannerClient:
    """Client for interacting with the Trip Planner Agent."""
    
    def __init__(self):
        self.app_name = "trip_planner_api"
        self.session_service = InMemorySessionService()
        self.runner = Runner(
            agent=root_agent,
            app_name=self.app_name,
            session_service=self.session_service,
        )
        self.user_id = "api_user"
        self.current_session_id = None
    
    async def create_session(self, initial_state: Dict[str, Any] = None) -> str:
        """
        Create a new session.
        
        In deployment, this would be:
            POST /apps/{app_name}/users/{user_id}/sessions/{session_id}
        """
        session = await self.session_service.create_session(
            app_name=self.app_name,
            user_id=self.user_id,
            state=initial_state or {}
        )
        self.current_session_id = session.id
        print(f"✓ Session created: {session.id}")
        return session.id
    
    async def send_message(self, message: str) -> List[Dict[str, Any]]:
        """
        Send a message to the agent and get all events.
        
        In deployment, this would be:
            POST /run
            {
                "appName": "trip_planner_agent",
                "userId": "user_123",
                "sessionId": "session_123",
                "newMessage": {
                    "role": "user",
                    "parts": [{"text": "your message"}]
                }
            }
        """
        if not self.current_session_id:
            await self.create_session()
        
        content = types.Content(role='user', parts=[types.Part(text=message)])
        
        events = []
        async for event in self.runner.run_async(
            user_id=self.user_id,
            session_id=self.current_session_id,
            new_message=content
        ):
            event_data = {
                "author": event.author,
                "timestamp": str(event.timestamp) if hasattr(event, 'timestamp') else None,
                "is_final": event.is_final_response()
            }
            
            if event.content and event.content.parts:
                event_data["content"] = []
                for part in event.content.parts:
                    if part.text:
                        event_data["content"].append({"type": "text", "text": part.text})
                    elif part.function_call:
                        event_data["content"].append({
                            "type": "function_call",
                            "name": part.function_call.name,
                            "id": part.function_call.id
                        })
            
            events.append(event_data)
        
        return events
    
    async def get_final_response(self, message: str) -> str:
        """Get just the final text response from the agent."""
        events = await self.send_message(message)
        
        # Find the last event with text content
        for event in reversed(events):
            if event.get("is_final") and event.get("content"):
                for content in event["content"]:
                    if content.get("type") == "text":
                        return content.get("text", "")
        
        return "No response received"
    
    async def delete_session(self):
        """
        Delete the current session.
        
        In deployment, this would be:
            DELETE /apps/{app_name}/users/{user_id}/sessions/{session_id}
        """
        if self.current_session_id:
            # InMemorySessionService doesn't have delete, but deployed API would
            print(f"✓ Session {self.current_session_id} would be deleted")
            self.current_session_id = None


async def demo_api_usage():
    """Demonstrate how to use the API client."""
    
    client = TripPlannerClient()
    
    print("\n" + "="*80)
    print("TRIP PLANNER API CLIENT DEMO")
    print("="*80)
    
    # Example 1: Create session and send query
    print("\n📍 Example 1: Simple Weather Query")
    print("-" * 80)
    
    await client.create_session()
    response = await client.get_final_response(
        "What's the weather in Chennai today?"
    )
    print(f"Response: {response}")
    
    # Example 2: Complex multi-agent query (reusing session)
    print("\n📍 Example 2: Trip Planning Query (same session)")
    print("-" * 80)
    
    response = await client.get_final_response(
        "Find a suitable weekend to travel from Chennai to Mumbai "
        "when temperature is below 30°C, search for flights under ₹5000, "
        "and recommend hotels."
    )
    print(f"Response: {response[:500]}...")  # First 500 chars
    
    # Example 3: Get all events (for debugging)
    print("\n📍 Example 3: Get All Events")
    print("-" * 80)
    
    events = await client.send_message("Find hotels in Mumbai for this weekend")
    print(f"Received {len(events)} events from agent:")
    for i, event in enumerate(events, 1):
        print(f"  Event {i}: {event['author']} - {event.get('is_final')}")
    
    await client.delete_session()
    
    print("\n" + "="*80)
    print("✓ Demo completed")
    print("="*80)


async def interactive_mode():
    """Interactive chat mode."""
    
    client = TripPlannerClient()
    await client.create_session()
    
    print("\n" + "="*80)
    print("INTERACTIVE MODE - Type 'quit' to exit")
    print("="*80 + "\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye!")
                break
            
            if not user_input:
                continue
            
            print("\nAgent: ", end="", flush=True)
            response = await client.get_final_response(user_input)
            print(response + "\n")
        
        except KeyboardInterrupt:
            print("\n\nInterrupted. Exiting...")
            break
        except Exception as e:
            print(f"\nError: {e}\n")
    
    await client.delete_session()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        asyncio.run(interactive_mode())
    else:
        asyncio.run(demo_api_usage())
