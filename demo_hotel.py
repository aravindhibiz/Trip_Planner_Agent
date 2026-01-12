"""Simple hotel search test."""

import asyncio
import os
from dotenv import load_dotenv
from trip_planner_agent import root_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Load environment variables
load_dotenv()


async def test_direct_hotel_search():
    """Test direct hotel search."""

    # Setup
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        app_name="hotel_demo",
        session_service=session_service
    )

    # Create session
    await session_service.create_session(
        app_name="hotel_demo",
        user_id="demo_user",
        session_id="hotel_demo_001"
    )

    # Direct hotel query
    query = "Show me hotels in Mumbai for December 20-21, 2025 for 2 adults"

    print("=" * 80)
    print("HOTEL SEARCH TEST")
    print("=" * 80)
    print(f"\nQuery: {query}\n")

    content = types.Content(role='user', parts=[types.Part(text=query)])

    print("Processing...\n")
    print("-" * 80)

    async for event in runner.run_async(
        user_id="demo_user",
        session_id="hotel_demo_001",
        new_message=content
    ):
        if event.is_final_response():
            if event.content and event.content.parts:
                print(f"\n{event.content.parts[0].text}\n")
            break

    print("=" * 80)

if __name__ == "__main__":
    asyncio.run(test_direct_hotel_search())
