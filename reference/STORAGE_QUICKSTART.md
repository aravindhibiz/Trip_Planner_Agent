# Quick Reference: Storing Conversations

## 🚀 Quick Start (Database Storage)

**1. Install dependency:**
```bash
pip install aiosqlite
```

**2. Add to .env file:**
```env
STORAGE_TYPE=database
DB_URL=sqlite+aiosqlite:///./trip_planner_sessions.db
```

**3. Run your agent:**
```bash
python main.py
```

✅ All conversations are now saved to `trip_planner_sessions.db`!

---

## 📝 Three Ways to Store Conversations

### Option 1: InMemory (Testing Only)
```env
STORAGE_TYPE=inmemory
```
⚠️ Data lost on restart

### Option 2: Database (Recommended)
```env
STORAGE_TYPE=database
DB_URL=sqlite+aiosqlite:///./trip_planner_sessions.db
```
✅ Data persists locally

### Option 3: Google Cloud (Advanced)
```env
STORAGE_TYPE=vertexai
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
AGENT_ENGINE_ID=your-agent-engine-id
```
✅ Cloud storage + AI-powered memory

---

## 💻 Code Examples

### Basic Usage
```python
from storage_config import get_session_service, get_memory_service
from google.adk.runners import Runner

# Initialize storage
session_service = get_session_service("database")
memory_service = get_memory_service("database")

# Create runner
runner = Runner(
    agent=root_agent,
    app_name="Trip Planner",
    session_service=session_service,
    memory_service=memory_service,
)
```

### Create and Save a Session
```python
# Create session
session = await session_service.create_session(
    app_name="Trip Planner",
    user_id="user_123",
    state={"trip": "Mumbai"}
)

# Use the agent...
async for event in runner.run_async(
    user_id="user_123",
    session_id=session.id,
    new_message=content
):
    if event.is_final_response():
        print(event.content.parts[0].text)

# Save to memory
await memory_service.add_session_to_memory(session)
```

### Resume a Previous Conversation
```python
# Get existing session by ID
session = await session_service.get_session(
    app_name="Trip Planner",
    user_id="user_123",
    session_id="previous-session-id"
)

# Continue where you left off
async for event in runner.run_async(
    user_id="user_123",
    session_id=session.id,
    new_message=new_content
):
    # Process...
```

### List All User's Conversations
```python
sessions = await session_service.list_sessions(
    app_name="Trip Planner",
    user_id="user_123"
)

for session in sessions:
    print(f"Session {session.id}: {len(session.events)} messages")
```

### Search Across All Conversations
```python
results = await memory_service.search_memory(
    app_name="Trip Planner",
    user_id="user_123",
    query="Mumbai hotels under ₹5000"
)

for memory in results.memories:
    print(memory.content.parts[0].text)
```

---

## 🔧 Database Connection Strings

### SQLite (File-based)
```env
DB_URL=sqlite+aiosqlite:///./trip_planner_sessions.db
```

---

## 🎯 What Gets Stored?

### Session Storage:
- ✅ All messages (user + agent)
- ✅ Tool calls and results
- ✅ Session state variables
- ✅ Timestamps
- ✅ User ID and session ID

### Memory Storage:
- ✅ Key information from conversations
- ✅ Searchable across all sessions
- ✅ Can recall past preferences, decisions

---

## 🧪 Test It

Run the demo:
```bash
python demo_storage.py
```

This will:
1. Create multiple conversations
2. Save them to database
3. Resume a previous conversation
4. Search across all conversations
5. Show what's stored in the database

---

## 📊 Check Your Data

### SQLite Browser (GUI)
Download: https://sqlitebrowser.org/

Open: `trip_planner_sessions.db`

### Command Line
```bash
sqlite3 trip_planner_sessions.db
.tables
SELECT * FROM sessions;
```

### Python
```python
import sqlite3
conn = sqlite3.connect("trip_planner_sessions.db")
cursor = conn.cursor()
cursor.execute("SELECT * FROM sessions")
print(cursor.fetchall())
```

---

## ⚡ Tips

1. **Use SQLite** - Simple, reliable, and persistent
2. **Add memory service** - Enable recall from past conversations
3. **Save after important conversations** - Not every message
4. **Clean up old sessions** - To save space

---

## 📚 Full Documentation

See [STORAGE_GUIDE.md](STORAGE_GUIDE.md) for complete details.
