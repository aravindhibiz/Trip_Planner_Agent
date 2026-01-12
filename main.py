"""
Trip Planner Agent - Main Entry Point

Run this script to interact with the trip planner agent.

Example usage:
    python main.py

The agent will help you find suitable weekends for a Chennai to Mumbai round trip
with weather constraints (max 30°C) and budget limits (₹5,000 for flights).
"""

import asyncio
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from trip_planner_agent import root_agent

# Load environment variables from .env file
load_dotenv()


async def call_agent_async(query: str, runner: Runner, user_id: str, session_id: str):
    """Sends a query to the agent and prints responses."""
    print(f"\n>>> User Query: {query}")

    # Prepare the user's message in ADK format
    content = types.Content(role='user', parts=[types.Part(text=query)])

    final_response_text = "Agent did not produce a final response."

    # Run the agent and process events
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        # Check if this is the final response
        if event.is_final_response():
            if event.content and event.content.parts:
                final_response_text = event.content.parts[0].text
            elif event.actions and event.actions.escalate:
                final_response_text = f"Agent escalated: {event.error_message or 'No specific message.'}"
            break

    print(f"\n<<< Agent Response:\n{final_response_text}")
    return final_response_text


async def main_async():
    """Run the trip planner agent with a sample query."""

    # Setup constants
    APP_NAME = "Trip Planner"
    USER_ID = "user_1"

    # Initialize session service for state management
    session_service = InMemorySessionService()

    # Create initial state
    initial_state = {
        "origin_city": "Chennai",
        "destination_city": "Mumbai",
        "max_temperature": 30,
        "flight_budget": 5000,
        "trip_type": "weekend_round_trip"
    }

    # Create session
    new_session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state=initial_state,
    )
    SESSION_ID = new_session.id

    # Create runner
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    # User query - now includes hotel request
    user_query = """
    I want to do a weekend round trip from Chennai to Mumbai when Mumbai's 
    daytime temperature is not above 30 degrees Celsius. 
    Suggest the best weekend to do this trip without costing me more than 
    5000 rupees for the flights, and also recommend some good hotels to stay in Mumbai.
    """

    print("=" * 80)
    print("TRIP PLANNER AGENT")
    print("=" * 80)
    print("\nQuery:")
    print(user_query)
    print("\n" + "=" * 80)
    print("PROCESSING...\n")

    # Run the agent
    try:
        response = await call_agent_async(
            query=user_query,
            runner=runner,
            user_id=USER_ID,
            session_id=SESSION_ID
        )

        print("\n" + "=" * 80)
        print("TRIP RECOMMENDATION")
        print("=" * 80)

        # Optionally print final state for debugging
        final_session = await session_service.get_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=SESSION_ID
        )
        if final_session:
            print("\nFinal State (Debug):")
            print("-" * 80)
            for key, value in final_session.state.items():
                if not key.startswith("_"):  # Skip internal state variables
                    print(f"{key}: {value}")

    except Exception as e:
        print(f"\n❌ Error running agent: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Synchronous wrapper for the async main function."""
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
