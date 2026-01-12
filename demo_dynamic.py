"""
Quick demo showing the difference between old sequential and new dynamic architecture.
"""

import asyncio
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from trip_planner_agent import root_agent
from google.genai import types


async def demo():
    print("="*80)
    print("DYNAMIC ORCHESTRATION DEMO")
    print("="*80)

    # Setup
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        app_name="trip_demo",
        session_service=session_service
    )

    user_id = "demo_user"

    session = await session_service.create_session(
        app_name="trip_demo",
        user_id=user_id
    )
    session_id = session.id

    # Example 1: Simple query (only weather agent should trigger)
    print("\n" + "="*80)
    print("EXAMPLE 1: Simple Weather Query")
    print("="*80)
    print("Query: 'What's the weather in Mumbai?'")
    print("Expected: Only WeatherAgent triggered\n")

    content = types.Content(
        role='user', parts=[types.Part(text="What's the weather in Mumbai?")])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            print(f"✓ Response: {event.content.parts[0].text}\n")
            break

    # Example 2: Complex query (all agents coordinated)
    print("\n" + "="*80)
    print("EXAMPLE 2: Complex Trip Planning Query")
    print("="*80)
    print("Query: 'Weekend trip Chennai to Mumbai, temp < 30°C, budget ₹5000'")
    print("Expected: WeatherAgent → FlightAgent → HotelAgent (coordinated)\n")

    query = """I want to do a weekend round trip from Chennai to Mumbai when Mumbai's 
    daytime temperature is not above 30 degrees Celsius. Suggest the best weekend 
    to do this trip without costing me more than 5000 rupees for the flights."""

    content = types.Content(role='user', parts=[types.Part(text=query)])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            print(f"✓ Response: {event.content.parts[0].text}\n")
            break

    # Example 3: Just flights
    print("\n" + "="*80)
    print("EXAMPLE 3: Flight Search Only")
    print("="*80)
    print("Query: 'Find flights Chennai to Mumbai on December 20-21'")
    print("Expected: Only FlightAgent triggered\n")

    content = types.Content(role='user', parts=[types.Part(
        text="Find flights Chennai to Mumbai on December 20-21")])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            print(f"✓ Response: {event.content.parts[0].text}\n")
            break

    print("="*80)
    print("DEMO COMPLETE!")
    print("="*80)
    print("\nKey Benefits:")
    print("✓ Simple queries only trigger relevant agents (faster, cheaper)")
    print("✓ Complex queries intelligently coordinate multiple agents")
    print("✓ More flexible and natural interaction")
    print("✓ Sub-agents can be used independently or together")


if __name__ == "__main__":
    print("\nStarting demo...")
    asyncio.run(demo())
