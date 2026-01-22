"""
Example: Trip Planner with Persistent Storage and Memory

This example demonstrates how to use persistent storage to save all conversations
and enable long-term memory across sessions.

Features:
1. Persistent session storage (conversations saved to database)
2. Long-term memory (recall information from past conversations)
3. Automatic memory saving after each conversation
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
from storage_config import get_session_service, get_memory_service, save_session_to_memory

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('trip_planner_memory.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


async def demo_persistent_storage():
    """
    Demonstrates persistent storage with multiple sessions.
    Shows how conversations are saved and can be resumed.
    """
    logger.info("=" * 80)
    logger.info("DEMO: Persistent Storage with Memory")
    logger.info("=" * 80)

    APP_NAME = "Trip Planner"
    USER_ID = "user_demo"

    # Get storage type from environment or use database by default
    storage_type = os.getenv("STORAGE_TYPE", "database")
    logger.info(f"Using storage type: {storage_type}")

    # Initialize services
    session_service = get_session_service(storage_type)
    memory_service = get_memory_service(storage_type)

    # Create runner with both services
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
        memory_service=memory_service,  # Enable long-term memory
    )

    # ===== SESSION 1: First Trip Planning =====
    print("\n" + "=" * 80)
    print("SESSION 1: Planning a trip to Mumbai")
    print("=" * 80)

    session1 = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state={"trip_number": 1}
    )
    session1_id = session1.id
    logger.info(f"Created Session 1: {session1_id}")

    query1 = """
    I want to plan a weekend trip from Chennai to Mumbai when the temperature 
    is below 30°C. My budget for flights is ₹5000. Also suggest some hotels.
    """

    await call_agent(query1, runner, USER_ID, session1_id)

    # Save session to long-term memory
    await save_session_to_memory(session_service, memory_service, APP_NAME, USER_ID, session1_id)
    print("\n✅ Session 1 saved to memory")

    # ===== SESSION 2: Ask about previous trip =====
    print("\n" + "=" * 80)
    print("SESSION 2: Asking about the previous trip (tests memory recall)")
    print("=" * 80)

    session2 = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state={"trip_number": 2}
    )
    session2_id = session2.id
    logger.info(f"Created Session 2: {session2_id}")

    # Enable memory tool for this agent
    from google.adk.tools import load_memory
    root_agent.tools = root_agent.tools + \
        [load_memory] if root_agent.tools else [load_memory]

    query2 = "What was my budget for the Mumbai trip we discussed earlier?"

    await call_agent(query2, runner, USER_ID, session2_id)

    # Save session to memory
    await save_session_to_memory(session_service, memory_service, APP_NAME, USER_ID, session2_id)
    print("\n✅ Session 2 saved to memory")

    # ===== Demonstrate Resuming a Session =====
    print("\n" + "=" * 80)
    print("SESSION 1 RESUME: Continuing the first conversation")
    print("=" * 80)

    query3 = "Can you also check weather for Delhi instead?"
    await call_agent(query3, runner, USER_ID, session1_id)

    # Update memory with new information
    await save_session_to_memory(session_service, memory_service, APP_NAME, USER_ID, session1_id)
    print("\n✅ Session 1 updated in memory")

    # ===== List All Sessions =====
    print("\n" + "=" * 80)
    print("ALL STORED SESSIONS")
    print("=" * 80)

    all_sessions = await session_service.list_sessions(app_name=APP_NAME, user_id=USER_ID)
    print(f"\nTotal sessions for {USER_ID}: {len(all_sessions)}")
    for idx, sess in enumerate(all_sessions, 1):
        print(f"\n{idx}. Session ID: {sess.id}")
        print(f"   State: {sess.state}")
        print(f"   Events: {len(sess.events)}")
        print(f"   Last Updated: {sess.last_update_time}")

    logger.info("Demo completed successfully")


async def call_agent(query: str, runner: Runner, user_id: str, session_id: str):
    """Helper function to call the agent and display response."""
    print(f"\n>>> User: {query}")

    content = types.Content(role='user', parts=[types.Part(text=query)])

    try:
        async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
            if event.is_final_response():
                if event.content and event.content.parts:
                    response = event.content.parts[0].text
                    print(f"\n<<< Agent:\n{response}")
                break
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        print(f"\n<<< Error: {str(e)}")


async def demo_memory_search():
    """
    Demonstrates searching across all stored conversations using memory.
    """
    print("\n" + "=" * 80)
    print("DEMO: Memory Search Across All Conversations")
    print("=" * 80)

    storage_type = os.getenv("STORAGE_TYPE", "database")
    memory_service = get_memory_service(storage_type)

    # Search for information
    queries = [
        "Mumbai budget",
        "temperature constraints",
        "hotel recommendations"
    ]

    for query in queries:
        print(f"\n🔍 Searching for: '{query}'")
        results = await memory_service.search_memory(
            app_name="Trip Planner",
            user_id="user_demo",
            query=query
        )

        print(f"   Found {len(results.memories)} relevant memories")
        for idx, memory in enumerate(results.memories[:3], 1):  # Show top 3
            if memory.content:
                text = memory.content.parts[0].text if memory.content.parts else ""
                print(f"   {idx}. {text[:100]}...")


async def demo_database_inspection():
    """
    Demonstrates inspecting the database to see stored conversations.
    Only works with database storage.
    """
    storage_type = os.getenv("STORAGE_TYPE", "database")

    if storage_type != "database":
        print("This demo requires database storage. Set STORAGE_TYPE=database")
        return

    print("\n" + "=" * 80)
    print("DEMO: Inspecting Database Contents")
    print("=" * 80)

    db_url = os.getenv(
        "DB_URL", "sqlite+aiosqlite:///./trip_planner_sessions.db")

    if "sqlite" in db_url:
        # For SQLite, we can use sqlite3 to inspect
        import sqlite3
        import re

        # Extract file path from URL
        db_file = re.search(r'///(.+)', db_url).group(1)

        if os.path.exists(db_file):
            print(f"\n📁 Database file: {db_file}")
            print(f"📊 Size: {os.path.getsize(db_file) / 1024:.2f} KB")

            # Connect and inspect
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()

            # List tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            print(f"\n📋 Tables in database:")
            for table in tables:
                print(f"   - {table[0]}")

                # Count rows
                cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
                count = cursor.fetchone()[0]
                print(f"     Rows: {count}")

            conn.close()
        else:
            print(f"Database file not found: {db_file}")
    else:
        print(
            f"Database inspection for {db_url.split('://')[0]} not implemented in this demo")


async def main():
    """Main entry point with menu."""
    print("\n" + "=" * 80)
    print("TRIP PLANNER - PERSISTENT STORAGE DEMO")
    print("=" * 80)

    print("\nThis demo shows how to:")
    print("1. Store all conversations persistently")
    print("2. Resume previous conversations")
    print("3. Search across all past conversations (memory)")
    print("4. Inspect stored data")

    print("\nCurrent Configuration:")
    print(f"  Storage Type: {os.getenv('STORAGE_TYPE', 'database')}")
    print(
        f"  Database: {os.getenv('DB_URL', 'sqlite+aiosqlite:///./trip_planner_sessions.db')}")

    print("\n" + "-" * 80)

    # Run demos
    await demo_persistent_storage()
    await demo_memory_search()
    await demo_database_inspection()

    print("\n" + "=" * 80)
    print("DEMO COMPLETED")
    print("=" * 80)
    print("\nAll conversations have been saved!")
    print("You can restart the application and resume any session by its ID.")


if __name__ == "__main__":
    asyncio.run(main())
