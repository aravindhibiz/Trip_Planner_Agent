# Storing All Conversations - Implementation Guide

This guide explains how to store all conversations with the Trip Planner Agent using different storage backends.

## Overview

ADK provides two types of storage:

1. **Session Storage** - Stores individual conversation threads
2. **Memory Storage** - Stores long-term knowledge across multiple sessions

## Storage Options

### 1. InMemory Storage (Default)

**Use for:** Development, testing, quick prototyping

**Characteristics:**
- ⚠️ **Data is lost on application restart**
- Fast, no configuration needed
- Good for testing

```python
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService

session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()
```

### 2. Database Storage (Recommended for Production)

**Use for:** Production deployments with persistent storage

**Characteristics:**
- ✅ **Data persists across restarts**
- Local SQLite database file
- Full control over your data
- No cloud dependencies

#### Setup - SQLite

1. **Install dependencies:**
```bash
pip install aiosqlite
```

2. **Configure in .env:**
```env
STORAGE_TYPE=database
DB_URL=sqlite+aiosqlite:///./trip_planner_sessions.db
```

3. **Use in code:**
```python
from storage_config import get_session_service, get_memory_service

session_service = get_session_service("database")
memory_service = get_memory_service("database")  # Currently uses InMemory
```

### 3. Vertex AI Storage (Cloud-based)

**Use for:** Scalable production on Google Cloud with advanced features

**Characteristics:**
- ✅ **Data persists in Google Cloud**
- Scalable and managed by Google
- Advanced semantic search with Memory Bank
- Intelligent memory extraction and consolidation
- Requires Google Cloud Project

#### Setup

1. **Install dependencies:**
```bash
pip install google-adk[vertexai]
```

2. **Authenticate with Google Cloud:**
```bash
gcloud auth application-default login
```

3. **Create Agent Engine** (follow [this guide](https://google.github.io/adk-docs/deploy/agent-engine/))

4. **Configure in .env:**
```env
STORAGE_TYPE=vertexai
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
REASONING_ENGINE_ID=your-reasoning-engine-id
AGENT_ENGINE_ID=your-agent-engine-id
```

5. **Use in code:**
```python
from storage_config import get_session_service, get_memory_service

session_service = get_session_service("vertexai")
memory_service = get_memory_service("vertexai")
```

## Implementation Examples

### Basic Usage

```python
from google.adk.runners import Runner
from storage_config import get_session_service, get_memory_service
from trip_planner_agent import root_agent

# Initialize storage
session_service = get_session_service("database")  # or "inmemory" or "vertexai"
memory_service = get_memory_service("database")

# Create runner with both services
runner = Runner(
    agent=root_agent,
    app_name="Trip Planner",
    session_service=session_service,
    memory_service=memory_service,
)

# Create a session
session = await session_service.create_session(
    app_name="Trip Planner",
    user_id="user_123",
    state={"initial": "data"}
)

# Use the agent
async for event in runner.run_async(
    user_id="user_123",
    session_id=session.id,
    new_message=content
):
    if event.is_final_response():
        print(event.content.parts[0].text)

# Save to long-term memory
await memory_service.add_session_to_memory(session)
```

### Resume a Previous Conversation

```python
# Get existing session
session = await session_service.get_session(
    app_name="Trip Planner",
    user_id="user_123",
    session_id="previous-session-id"
)

# Continue conversation
async for event in runner.run_async(
    user_id="user_123",
    session_id=session.id,
    new_message=new_content
):
    # Process events...
```

### Search Past Conversations

```python
# Search across all stored conversations
results = await memory_service.search_memory(
    app_name="Trip Planner",
    user_id="user_123",
    query="Mumbai budget"
)

for memory in results.memories:
    print(memory.content.parts[0].text)
```

### List All Sessions for a User

```python
sessions = await session_service.list_sessions(
    app_name="Trip Planner",
    user_id="user_123"
)

for session in sessions:
    print(f"Session {session.id}: {len(session.events)} events")
```

### Automatic Memory Saving

```python
from google.adk.agents import Agent

async def auto_save_callback(callback_context):
    """Automatically save session to memory after agent completes."""
    await callback_context._invocation_context.memory_service.add_session_to_memory(
        callback_context._invocation_context.session
    )

# Add callback to agent
agent = Agent(
    model="gemini-2.0-flash",
    name="Trip Planner",
    instruction="...",
    after_agent_callback=auto_save_callback,
)
```

## Running the Demos

### Demo 1: Persistent Storage

```bash
python demo_storage.py
```

This demonstrates:
- Creating multiple sessions
- Resuming previous conversations
- Saving to long-term memory
- Searching across conversations
- Inspecting database contents

### Demo 2: Using the CLI with Storage

```bash
# Start with database storage
export STORAGE_TYPE=database
export DB_URL=sqlite+aiosqlite:///./trip_planner_sessions.db

# Run ADK web interface
adk web . --session_service_uri="database:///./trip_planner_sessions.db"
```

## Comparison Table

| Feature | InMemory | SQLite | Vertex AI |
|---------|----------|--------|-----------|
| **Persistence** | ❌ None | ✅ File | ✅ Cloud |
| **Concurrent Users** | ⚠️ 1 | ⚠️ 1-5 | ✅ 1000s+ |
| **Setup Complexity** | None | Very Low | Medium |
| **Performance** | Fastest | Fast | Fast |
| **Cost** | Free | Free | Pay per use |
| **Scalability** | Limited | Limited | Excellent |
| **Production Ready** | ❌ No | ⚠️ Small apps | ✅ Yes |
| **Best For** | Testing | Dev/Small apps | Cloud production |

## Best Practices

1. **Choose the Right Storage:**
   - Development: `inmemory`
   - Production (local): `database` with SQLite
   - Production (cloud): `vertexai`

2. **Save to Memory Strategically:**
   - After important conversations
   - Before session ends
   - Use callbacks for automatic saving

3. **Manage Sessions:**
   - Delete old sessions to save space
   - Use meaningful session IDs
   - Track session metadata in state

4. **Security:**
   - Use environment variables for credentials
   - Don't commit database files to git
   - Keep SQLite database files secure

5. **Backup:**
   - Regularly backup your database
   - Test restore procedures
   - Consider using Google Cloud for automatic backups

## Environment Variables

Create a `.env` file:

```env
# Storage Configuration
STORAGE_TYPE=database

# Database Storage (SQLite)
DB_URL=sqlite+aiosqlite:///./trip_planner_sessions.db

# Vertex AI Storage
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
REASONING_ENGINE_ID=your-reasoning-engine-id
AGENT_ENGINE_ID=your-agent-engine-id

# API Keys
SERPAPI_API_KEY=your-serpapi-key
```

## Troubleshooting

### "No module named 'aiosqlite'"
```bash
pip install aiosqlite
```

### "Database locked" (SQLite)
- SQLite has limited concurrency
- For high traffic, consider cloud storage with Vertex AI

### Vertex AI Authentication Error
```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

## Additional Resources

- [ADK Sessions Documentation](https://google.github.io/adk-docs/sessions/)
- [ADK Memory Documentation](https://google.github.io/adk-docs/sessions/memory/)
- [Vertex AI Agent Engine](https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/memory-bank/overview)
