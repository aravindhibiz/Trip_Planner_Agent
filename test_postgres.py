"""
PostgreSQL Database Connection Test

This script tests the PostgreSQL connection and verifies that the
database storage is working correctly for the Trip Planner Agent.

Usage:
    python test_postgres.py
"""

import asyncio
import os
import sys
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_postgres_connection():
    """Test PostgreSQL connection and basic operations."""

    print("=" * 80)
    print("TESTING POSTGRESQL CONNECTION")
    print("=" * 80)

    # Check environment
    db_url = os.getenv("DB_URL")
    if not db_url:
        print("\n❌ ERROR: DB_URL not set in .env file")
        print("\nPlease create a .env file with:")
        print(
            "DB_URL=postgresql+asyncpg://postgres:password@localhost:5432/trip_planner_db")
        return False

    print(f"\n✓ DB_URL found: {db_url.split('@')[0]}@***")

    # Import after checking env
    from storage_config import get_session_service, get_memory_service

    try:
        print("\n1. Creating DatabaseSessionService...")
        session_service = get_session_service("database")
        print("   ✅ Service created successfully")

        # Test session creation
        print("\n2. Creating test session...")
        test_session = await session_service.create_session(
            app_name="TestApp",
            user_id="test_user",
            state={"test_key": "test_value",
                   "timestamp": datetime.now().isoformat()}
        )
        print(f"   ✅ Session created: {test_session.id}")

        # Test session retrieval
        print("\n3. Retrieving session...")
        retrieved_session = await session_service.get_session(
            app_name="TestApp",
            user_id="test_user",
            session_id=test_session.id
        )
        if retrieved_session:
            print(f"   ✅ Session retrieved successfully")
            print(f"   - State: {retrieved_session.state}")
        else:
            print("   ❌ Failed to retrieve session")
            return False

        # Test session listing
        print("\n4. Listing sessions...")
        sessions = await session_service.list_sessions(
            app_name="TestApp",
            user_id="test_user"
        )
        print(f"   ✅ Found {len(sessions)} session(s)")

        # Test adding events
        print("\n5. Testing event storage...")
        from google.genai import types

        test_event_content = types.Content(
            role='user',
            parts=[types.Part(text="Test message for PostgreSQL storage")]
        )

        # Create an event (simplified)
        from google.adk.common import Event
        test_event = Event(
            content=test_event_content,
            source="test"
        )

        await session_service.append_event(test_session, test_event)
        print("   ✅ Event added to session")

        # Retrieve session again to verify event
        updated_session = await session_service.get_session(
            app_name="TestApp",
            user_id="test_user",
            session_id=test_session.id
        )
        print(f"   ✅ Session has {len(updated_session.events)} event(s)")

        # Test cleanup
        print("\n6. Cleaning up test session...")
        await session_service.delete_session(
            app_name="TestApp",
            user_id="test_user",
            session_id=test_session.id
        )
        print("   ✅ Test session deleted")

        # Final verification
        deleted_check = await session_service.get_session(
            app_name="TestApp",
            user_id="test_user",
            session_id=test_session.id
        )
        if deleted_check is None:
            print("   ✅ Verified session was deleted")

        print("\n" + "=" * 80)
        print("✅ ALL TESTS PASSED!")
        print("=" * 80)
        print("\nYour PostgreSQL database is configured correctly.")
        print("You can now run your Trip Planner Agent with persistent storage!")
        print("\nNext steps:")
        print("1. Update your .env file with STORAGE_TYPE=database")
        print("2. Run: python main.py")
        print("3. Or use: adk web")
        print("=" * 80)

        return True

    except Exception as e:
        print("\n" + "=" * 80)
        print("❌ TEST FAILED")
        print("=" * 80)
        print(f"\nError: {e}")
        print("\nTroubleshooting steps:")
        print("1. Ensure PostgreSQL is running:")
        print("   - Docker: docker ps (should show trip-planner-postgres)")
        print("   - Local: Get-Service postgresql*")
        print("\n2. Verify database exists:")
        print("   - psql -U postgres -l")
        print("\n3. Check connection string in .env:")
        print("   - Format: postgresql+asyncpg://user:pass@host:port/dbname")
        print("\n4. Test connection manually:")
        print("   - psql -U postgres -d trip_planner_db")
        print("=" * 80)

        import traceback
        traceback.print_exc()
        return False


async def show_database_info():
    """Display information about stored sessions."""
    from storage_config import get_session_service

    print("\n" + "=" * 80)
    print("DATABASE CONTENTS")
    print("=" * 80)

    try:
        session_service = get_session_service("database")

        # This would require direct database access
        # For now, we'll just show Trip Planner sessions
        sessions = await session_service.list_sessions(
            app_name="Trip Planner",
            user_id="user_1"
        )

        if sessions:
            print(f"\n✓ Found {len(sessions)} Trip Planner session(s):")
            for i, session in enumerate(sessions, 1):
                print(f"\n  Session {i}:")
                print(f"    ID: {session.id}")
                print(
                    f"    Last Update: {datetime.fromtimestamp(session.last_update_time)}")
                print(f"    Events: {len(session.events)}")
                if session.state:
                    print(f"    State keys: {', '.join(session.state.keys())}")
        else:
            print("\n✓ No sessions found yet. Run main.py to create conversations.")

    except Exception as e:
        print(f"\n✗ Could not query database: {e}")


async def main():
    """Run all tests."""
    success = await test_postgres_connection()

    if success:
        await show_database_info()

    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
