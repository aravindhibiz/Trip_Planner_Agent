"""
Simple test script to interact with the trip planner agent.
Use this as an alternative to adk api_server when you encounter issues.

Usage:
    python test_agent.py
"""

import asyncio
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from trip_planner_agent import root_agent

# Load environment variables
load_dotenv()


async def test_agent(query: str):
    """Test the agent with a single query."""
    
    # Setup
    APP_NAME = "trip_planner_test"
    USER_ID = "test_user"
    
    session_service = InMemorySessionService()
    
    # Create session
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
    )
    SESSION_ID = session.id
    
    # Create runner
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )
    
    print(f"\n{'='*80}")
    print(f"Testing Trip Planner Agent")
    print(f"{'='*80}")
    print(f"Query: {query}")
    print(f"{'='*80}\n")
    
    # Send query
    content = types.Content(role='user', parts=[types.Part(text=query)])
    
    print("Agent Response:\n")
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=SESSION_ID,
        new_message=content
    ):
        # Print all text responses
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(part.text)
        
        # Check if final response
        if event.is_final_response():
            print(f"\n{'='*80}")
            print("✓ Agent completed successfully")
            print(f"{'='*80}\n")
            break


async def main():
    """Run multiple test queries."""
    
    # Test 1: Simple weather query
    await test_agent("What's the weather in Chennai on January 23, 2026?")
    
    # Test 2: Find suitable weekend
    await test_agent(
        "Find me a weekend to travel from Chennai to Mumbai when "
        "the temperature in Mumbai is below 30°C"
    )
    
    # Test 3: Complex trip planning
    await test_agent(
        "I want to do a weekend trip from Chennai to Mumbai. "
        "Find a suitable weekend with good weather (max 30°C), "
        "search for flights under ₹5000, and recommend some hotels."
    )


if __name__ == "__main__":
    asyncio.run(main())
