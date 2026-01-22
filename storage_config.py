"""
Storage Configuration for Trip Planner Agent

This module provides different storage configurations for persisting conversations:
1. InMemory (default, for testing - data lost on restart)
2. Database (SQLite - persistent, local)
3. Vertex AI (Cloud-based - persistent, scalable)

Usage:
    from storage_config import get_session_service, get_memory_service
    
    session_service = get_session_service("database")  # or "inmemory" or "vertexai"
    memory_service = get_memory_service("database")
"""

import os
import logging
from typing import Literal

logger = logging.getLogger(__name__)

StorageType = Literal["inmemory", "database", "vertexai"]


def get_session_service(storage_type: StorageType = "inmemory"):
    """
    Get a SessionService based on storage type.

    Args:
        storage_type: Type of storage - "inmemory", "database", or "vertexai"

    Returns:
        SessionService instance
    """
    if storage_type == "inmemory":
        from google.adk.sessions import InMemorySessionService
        logger.info(
            "Using InMemorySessionService (data will be lost on restart)")
        return InMemorySessionService()

    elif storage_type == "database":
        from google.adk.sessions import DatabaseSessionService

        # Get database URL from environment or use default SQLite
        db_url = os.getenv(
            "DB_URL", "sqlite+aiosqlite:///./trip_planner_sessions.db")

        logger.info(
            f"Using DatabaseSessionService with URL: {db_url.split('://')[0]}://...")
        logger.info("All conversations will be persisted to database")

        return DatabaseSessionService(db_url=db_url)

    elif storage_type == "vertexai":
        from google.adk.sessions import VertexAiSessionService

        project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
        location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

        if not project_id:
            raise ValueError(
                "GOOGLE_CLOUD_PROJECT environment variable must be set for Vertex AI storage"
            )

        logger.info(
            f"Using VertexAiSessionService (project: {project_id}, location: {location})")
        logger.info(
            "All conversations will be persisted to Google Cloud Vertex AI")

        return VertexAiSessionService(project=project_id, location=location)

    else:
        raise ValueError(
            f"Unknown storage type: {storage_type}. Use 'inmemory', 'database', or 'vertexai'")


def get_memory_service(storage_type: StorageType = "inmemory"):
    """
    Get a MemoryService for long-term knowledge storage across sessions.

    Args:
        storage_type: Type of storage - "inmemory", "database", or "vertexai"

    Returns:
        MemoryService instance

    Memory Storage Options:
    ----------------------
    1. InMemory (default):
       - Fast keyword-based search
       - ⚠️ Data lost on restart
       - Best for: Development, testing

    2. Database:
       - Persistent memory across restarts
       - Currently uses InMemory as DatabaseMemoryService is not available
       - For production, use Vertex AI Memory Bank instead

    3. Vertex AI Memory Bank:
       - Intelligent memory extraction and consolidation
       - Advanced semantic search
       - Persistent and scalable
       - Best for: Production with long-term memory needs
       - Configuration:
         * Set GOOGLE_CLOUD_PROJECT environment variable
         * Set GOOGLE_CLOUD_LOCATION environment variable
         * Set AGENT_ENGINE_ID environment variable
         * Run: gcloud auth application-default login
    """
    if storage_type == "inmemory" or storage_type == "database":
        from google.adk.memory import InMemoryMemoryService

        if storage_type == "database":
            logger.warning(
                "DatabaseMemoryService not available, using InMemoryMemoryService")
            logger.warning(
                "For persistent memory, use 'vertexai' storage type")

        logger.info("Using InMemoryMemoryService for long-term knowledge")
        return InMemoryMemoryService()

    elif storage_type == "vertexai":
        from google.adk.memory import VertexAiMemoryBankService

        project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
        location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
        agent_engine_id = os.getenv("AGENT_ENGINE_ID")

        if not project_id or not agent_engine_id:
            raise ValueError(
                "GOOGLE_CLOUD_PROJECT and AGENT_ENGINE_ID environment variables "
                "must be set for Vertex AI Memory Bank"
            )

        logger.info(
            f"Using VertexAiMemoryBankService (agent_engine_id: {agent_engine_id})")
        logger.info(
            "Long-term memory will be persisted to Google Cloud Vertex AI Memory Bank")

        return VertexAiMemoryBankService(
            project=project_id,
            location=location,
            agent_engine_id=agent_engine_id
        )

    else:
        raise ValueError(f"Unknown storage type: {storage_type}")


def save_session_to_memory(session_service, memory_service, app_name: str, user_id: str, session_id: str):
    """
    Helper function to save a completed session to long-term memory.

    Args:
        session_service: The SessionService instance
        memory_service: The MemoryService instance
        app_name: Application name
        user_id: User ID
        session_id: Session ID to save

    Example:
        await save_session_to_memory(
            session_service, memory_service, 
            "Trip Planner", "user_1", "session_123"
        )
    """
    async def _save():
        # Get the completed session
        session = await session_service.get_session(
            app_name=app_name,
            user_id=user_id,
            session_id=session_id
        )

        # Add to memory
        await memory_service.add_session_to_memory(session)
        logger.info(f"Session {session_id} saved to long-term memory")

    return _save()


# Example configuration in .env file:
"""
# For Database Storage (SQLite - local file):
STORAGE_TYPE=database
DB_URL=sqlite+aiosqlite:///./trip_planner_sessions.db

# For Vertex AI Storage (Google Cloud):
STORAGE_TYPE=vertexai
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
REASONING_ENGINE_ID=your-reasoning-engine-id
AGENT_ENGINE_ID=your-agent-engine-id
"""
