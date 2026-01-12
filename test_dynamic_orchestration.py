"""
Test suite for dynamic orchestration trip planner agent.

This tests the new architecture where:
- Root agent intelligently delegates to sub-agents based on user query
- Single-domain queries (weather only, flight only, hotel only) work independently
- Complex multi-domain queries trigger multiple agents in coordination
"""

import asyncio
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from trip_planner_agent import root_agent
from google.genai import types


async def test_single_agent_queries():
    """Test that single-domain queries only trigger the relevant agent."""

    print("\n" + "="*80)
    print("TESTING SINGLE-AGENT QUERIES")
    print("="*80)

    # Setup
    session_service = InMemorySessionService()
    app_name = "trip_planner_test"
    user_id = "test_user"

    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id
    )
    session_id = session.id

    runner = Runner(
        agent=root_agent,
        app_name=app_name,
        session_service=session_service
    )

    # Test 1: Weather-only query
    print("\n" + "-"*80)
    print("TEST 1: Weather-only query")
    print("-"*80)
    query = "What's the weather like in Mumbai today?"
    print(f"Query: {query}")

    content = types.Content(role='user', parts=[types.Part(text=query)])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            print(f"Response: {event.content.parts[0].text}")
            break

    # Test 2: Flight-only query
    print("\n" + "-"*80)
    print("TEST 2: Flight-only query")
    print("-"*80)
    query = "Find me flights from Chennai to Mumbai on December 20, returning December 21"
    print(f"Query: {query}")

    content = types.Content(role='user', parts=[types.Part(text=query)])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            print(f"Response: {event.content.parts[0].text}")
            break

    # Test 3: Hotel-only query
    print("\n" + "-"*80)
    print("TEST 3: Hotel-only query")
    print("-"*80)
    query = "Recommend some good hotels in Mumbai"
    print(f"Query: {query}")

    content = types.Content(role='user', parts=[types.Part(text=query)])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            print(f"Response: {event.content.parts[0].text}")
            break


async def test_complex_multi_agent_query():
    """Test that complex queries trigger multiple agents in coordination."""

    print("\n" + "="*80)
    print("TESTING COMPLEX MULTI-AGENT QUERY")
    print("="*80)

    # Setup
    session_service = InMemorySessionService()
    app_name = "trip_planner_test"
    user_id = "test_user"

    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id
    )
    session_id = session.id

    runner = Runner(
        agent=root_agent,
        app_name=app_name,
        session_service=session_service
    )

    # Complex query requiring all three agents
    print("\n" + "-"*80)
    print("COMPLEX QUERY: Weather + Flights + Hotels")
    print("-"*80)
    query = """I want to do a weekend round trip from Chennai to Mumbai when Mumbai's 
    daytime temperature is not above 30 degrees Celsius. Suggest the best weekend 
    to do this trip without costing me more than 5000 rupees for the flights."""

    print(f"Query: {query}")
    print("\nExpected flow:")
    print("1. WeatherAgent finds suitable weekend (temp <= 30°C)")
    print("2. FlightAgent searches flights for that weekend (budget <= ₹5000)")
    print("3. HotelAgent recommends accommodations for those dates")
    print("\nAgent responses:")

    content = types.Content(role='user', parts=[types.Part(text=query)])

    # Track which agents get involved
    agents_used = set()

    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        # Log agent activity
        if hasattr(event, 'author') and event.author:
            agents_used.add(event.author)

        if event.is_final_response() and event.content and event.content.parts:
            print(f"\nFinal Response:\n{event.content.parts[0].text}")
            break

    print(f"\n✓ Agents involved: {agents_used}")


async def test_coordination_flow():
    """Test that agents properly coordinate by passing information."""

    print("\n" + "="*80)
    print("TESTING AGENT COORDINATION & INFORMATION FLOW")
    print("="*80)

    # Setup
    session_service = InMemorySessionService()
    app_name = "trip_planner_test"
    user_id = "test_user"

    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id
    )
    session_id = session.id

    runner = Runner(
        agent=root_agent,
        app_name=app_name,
        session_service=session_service
    )

    # Step 1: Get weather recommendation
    print("\n" + "-"*80)
    print("STEP 1: Get weather recommendation")
    print("-"*80)
    query = "Find a weekend in Mumbai when temperature is below 30°C"
    print(f"Query: {query}")

    content = types.Content(role='user', parts=[types.Part(text=query)])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            weather_response = event.content.parts[0].text
            print(f"Response: {weather_response}")
            break

    # Step 2: Use those dates for flight search
    print("\n" + "-"*80)
    print("STEP 2: Search flights for the recommended weekend")
    print("-"*80)
    query = "Now find me round-trip flights from Chennai to Mumbai for that weekend under ₹5000"
    print(f"Query: {query}")
    print("(Should use dates from previous weather response)")

    content = types.Content(role='user', parts=[types.Part(text=query)])
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            flight_response = event.content.parts[0].text
            print(f"Response: {flight_response}")
            break


async def main():
    """Run all tests."""

    print("\n" + "="*80)
    print("DYNAMIC ORCHESTRATION TEST SUITE")
    print("="*80)
    print("\nThis tests the new architecture where:")
    print("✓ Single queries only trigger relevant agents")
    print("✓ Complex queries trigger multiple coordinated agents")
    print("✓ Information flows between agents as needed")

    try:
        # Test 1: Single-agent queries
        await test_single_agent_queries()

        # Test 2: Complex multi-agent query
        await test_complex_multi_agent_query()

        # Test 3: Coordination flow
        await test_coordination_flow()

        print("\n" + "="*80)
        print("✓ ALL TESTS COMPLETED")
        print("="*80)

    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
