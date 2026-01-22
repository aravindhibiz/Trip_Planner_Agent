"""
Trip Planner Agent - Main Entry Point

Run this script to interact with the trip planner agent.

Example usage:
    python main.py

The agent will help you find suitable weekends for a Chennai to Mumbai round trip
with weather constraints (max 30°C) and budget limits (₹5,000 for flights).
"""

import asyncio
import logging
import sys
import os
from datetime import datetime
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.genai import types
from trip_planner_agent import root_agent
from storage_config import get_session_service, get_memory_service

# Load environment variables from .env file
load_dotenv()


# Configure logging
def setup_logging():
    """Configure structured logging for the application."""
    # Create formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # File handler - logs all to file
    file_handler = logging.FileHandler('trip_planner.log', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Set log levels for third-party libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('google').setLevel(logging.INFO)

    return logging.getLogger(__name__)


# Initialize logging
logger = setup_logging()


async def call_agent_async(query: str, runner: Runner, user_id: str, session_id: str):
    """Sends a query to the agent and prints responses."""
    logger.info(f"User query received from {user_id}: {query[:100]}...")
    print(f"\n>>> User Query: {query}")

    # Prepare the user's message in ADK format
    content = types.Content(role='user', parts=[types.Part(text=query)])

    final_response_text = "Agent did not produce a final response."

    try:
        # Run the agent and process events
        logger.debug(f"Starting agent execution for session {session_id}")
        async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
            # Check if this is the final response
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response_text = event.content.parts[0].text
                    logger.info(
                        f"Agent produced final response (length: {len(final_response_text)} chars)")
                elif event.actions and event.actions.escalate:
                    final_response_text = f"Agent escalated: {event.error_message or 'No specific message.'}"
                    logger.warning(f"Agent escalated: {event.error_message}")
                break
    except Exception as e:
        logger.error(f"Error during agent execution: {e}", exc_info=True)
        final_response_text = f"Error occurred: {str(e)}"

    print(f"\n<<< Agent Response:\n{final_response_text}")
    return final_response_text


async def main_async():
    """Run the trip planner agent with a sample query."""
    logger.info("="*80)
    logger.info("Trip Planner Agent Starting")
    logger.info("="*80)

    # Setup constants
    APP_NAME = "Trip Planner"
    USER_ID = "user_1"

    # Initialize session and memory services
    # Storage type can be: "inmemory", "database", or "vertexai"
    storage_type = os.getenv("STORAGE_TYPE", "inmemory")
    logger.info(f"Initializing storage with type: {storage_type}")

    session_service = get_session_service(storage_type)
    memory_service = get_memory_service(storage_type)

    # Create initial state
    initial_state = {
        "origin_city": "Chennai",
        "destination_city": "Mumbai",
        "max_temperature": 30,
        "flight_budget": 5000,
        "trip_type": "weekend_round_trip"
    }

    logger.info(f"Creating session with initial state: {initial_state}")

    # Create session
    new_session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state=initial_state,
    )
    SESSION_ID = new_session.id
    logger.info(f"Session created with ID: {SESSION_ID}")

    # Create runner with session and memory services
    logger.info("Creating ADK Runner")
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
        memory_service=memory_service,  # Enable long-term memory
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
        logger.info("Starting agent execution")
        start_time = datetime.now()

        response = await call_agent_async(
            query=user_query,
            runner=runner,
            user_id=USER_ID,
            session_id=SESSION_ID
        )

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        logger.info(f"Agent execution completed in {duration:.2f} seconds")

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
            logger.debug("Final session state:")
            for key, value in final_session.state.items():
                if not key.startswith("_"):
                    logger.debug(f"  {key}: {str(value)[:100]}")

        # Save session to long-term memory (if using memory service)
        if memory_service and final_session:
            logger.info("Saving session to long-term memory")
            await memory_service.add_session_to_memory(final_session)
            logger.info("✅ Session saved to memory for future recall")

        logger.info("="*80)

    except KeyboardInterrupt:
        logger.info("Agent execution interrupted by user")
        print("\n\nAgent execution interrupted by user.")
    except Exception as e:
        logger.error(f"Unexpected error in main: {e}", exc_info=True)
        print(f"\n\n❌ Error running agent: {e}")
        import traceback
        traceback.print_exc()
        raise


def main():
    """Entry point for the application."""
    try:
        logger.info("Starting Trip Planner Agent application")
        asyncio.run(main_async())
        logger.info("Trip Planner Agent application completed successfully")
    except Exception as e:
        logger.error(f"Fatal error in application: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
