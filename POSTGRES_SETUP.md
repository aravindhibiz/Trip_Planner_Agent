# PostgreSQL Setup Guide for Trip Planner Agent

This guide explains how to configure your Trip Planner Agent to use PostgreSQL for persistent conversation storage.

## Why PostgreSQL?

- ✅ **Persistent Storage**: Conversations survive application restarts
- ✅ **Production-Ready**: Robust, scalable database solution
- ✅ **Advanced Features**: Support for complex queries, indexing, and analytics
- ✅ **Cloud Deployment**: Easy integration with cloud providers (AWS RDS, Google Cloud SQL, Azure Database)

## Prerequisites

1. **PostgreSQL Server** (Choose one option):
   - **Local PostgreSQL**: Install on your machine
   - **Docker**: Run PostgreSQL in a container (recommended for development)
   - **Cloud Database**: Use managed PostgreSQL (AWS RDS, Google Cloud SQL, Azure)

2. **Python Packages** (already installed):
   - `asyncpg` - Async PostgreSQL driver
   - `psycopg2-binary` - PostgreSQL adapter

## Setup Options

### Option 1: Docker PostgreSQL (Recommended for Development)

#### Step 1: Run PostgreSQL Container

```powershell
# Pull and run PostgreSQL container
docker run --name trip-planner-postgres `
  -e POSTGRES_PASSWORD=mypassword `
  -e POSTGRES_DB=trip_planner_db `
  -p 5432:5432 `
  -d postgres:15

# Verify container is running
docker ps
```

#### Step 2: Configure Environment

Create a `.env` file in your project root:

```env
STORAGE_TYPE=database
DB_URL=postgresql+asyncpg://postgres:mypassword@localhost:5432/trip_planner_db
GOOGLE_API_KEY=your_google_api_key_here
```

#### Step 3: Run Your Agent

```powershell
python main.py
```

The database tables will be created automatically on first run!

---

### Option 2: Local PostgreSQL Installation

#### Step 1: Install PostgreSQL

Download and install from: https://www.postgresql.org/download/windows/

#### Step 2: Create Database

```powershell
# Open PostgreSQL shell (psql)
psql -U postgres

# Create database
CREATE DATABASE trip_planner_db;

# Exit psql
\q
```

#### Step 3: Configure Environment

Create `.env` file:

```env
STORAGE_TYPE=database
DB_URL=postgresql+asyncpg://postgres:yourpassword@localhost:5432/trip_planner_db
GOOGLE_API_KEY=your_google_api_key_here
```

---

### Option 3: Cloud PostgreSQL (Production)

#### For Google Cloud SQL:

1. Create Cloud SQL PostgreSQL instance
2. Configure connection:

```env
STORAGE_TYPE=database
# Using Cloud SQL Proxy
DB_URL=postgresql+asyncpg://username:password@/dbname?host=/cloudsql/project:region:instance

# Or direct connection with SSL
DB_URL=postgresql+asyncpg://username:password@public-ip:5432/dbname?sslmode=require
```

#### For AWS RDS:

```env
DB_URL=postgresql+asyncpg://username:password@your-rds-endpoint.region.rds.amazonaws.com:5432/trip_planner_db
```

---

## How It Works

### Database Schema

ADK automatically creates the following tables:

1. **sessions** - Stores conversation sessions
   - `id` - Session identifier
   - `app_name` - Application name
   - `user_id` - User identifier
   - `state` - Session state (JSON)
   - `last_update_time` - Timestamp of last update

2. **events** - Stores conversation events
   - `id` - Event identifier
   - `session_id` - Foreign key to sessions
   - `event_type` - Type of event
   - `content` - Event content (JSON)
   - `timestamp` - Event timestamp

### Your Existing Code

Your [storage_config.py](storage_config.py) already handles database connections:

```python
from storage_config import get_session_service, get_memory_service

# This automatically uses the DB_URL from .env
session_service = get_session_service("database")
memory_service = get_memory_service("database")
```

---

## Verification

### Check Database Connection

Run this test script:

```python
import asyncio
import os
from dotenv import load_dotenv
from storage_config import get_session_service

load_dotenv()

async def test_connection():
    service = get_session_service("database")
    
    # Create a test session
    session = await service.create_session(
        app_name="test",
        user_id="test_user",
        state={"test": "data"}
    )
    
    print(f"✅ Connected! Created session: {session.id}")
    
    # List sessions
    sessions = await service.list_sessions(app_name="test", user_id="test_user")
    print(f"✅ Found {len(sessions)} session(s)")
    
    # Clean up
    await service.delete_session("test", "test_user", session.id)
    print("✅ Cleanup successful")

asyncio.run(test_connection())
```

### Query Database Directly

```powershell
# Connect to database
docker exec -it trip-planner-postgres psql -U postgres -d trip_planner_db

# Or for local PostgreSQL
psql -U postgres -d trip_planner_db
```

```sql
-- View all tables
\dt

-- View sessions
SELECT id, app_name, user_id, last_update_time FROM sessions;

-- View events for a session
SELECT id, session_id, event_type, timestamp FROM events 
WHERE session_id = 'your-session-id';

-- Count conversations per user
SELECT user_id, COUNT(*) as session_count 
FROM sessions 
GROUP BY user_id;
```

---

## Using with ADK Web

Your startup scripts already support database storage:

```powershell
# Make sure .env has STORAGE_TYPE=database
$env:STORAGE_TYPE="database"

# Run ADK web interface
.\start_adk_web.ps1
```

The web interface will now persist all conversations to PostgreSQL!

---

## Migrating from SQLite to PostgreSQL

If you have existing SQLite data:

1. **Export SQLite data**:
```python
# Read from SQLite
from google.adk.sessions import DatabaseSessionService

sqlite_service = DatabaseSessionService("sqlite+aiosqlite:///./trip_planner_sessions.db")
sessions = await sqlite_service.list_sessions(app_name="Trip Planner", user_id="user_1")
```

2. **Import to PostgreSQL**:
```python
# Write to PostgreSQL
postgres_service = DatabaseSessionService(os.getenv("DB_URL"))
for session in sessions:
    await postgres_service.create_session(
        app_name=session.app_name,
        user_id=session.user_id,
        state=session.state
    )
    # Copy events...
```

---

## Troubleshooting

### Connection Refused
- **Docker**: Check container is running: `docker ps`
- **Local**: Check PostgreSQL service: `Get-Service postgresql*`
- **Firewall**: Ensure port 5432 is open

### Authentication Failed
- Verify username/password in DB_URL
- Check PostgreSQL authentication (pg_hba.conf)

### Database Does Not Exist
```sql
CREATE DATABASE trip_planner_db;
```

### Tables Not Created
Tables are created automatically. Check logs:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

---

## Production Considerations

### Security
- ✅ Use environment variables for credentials
- ✅ Never commit `.env` to version control
- ✅ Use SSL for cloud connections (`sslmode=require`)
- ✅ Create dedicated database user with limited permissions

### Performance
- ✅ Add indexes for frequently queried columns
- ✅ Configure connection pooling
- ✅ Monitor database size and set up archival strategy

### Backup
```powershell
# Backup database
docker exec trip-planner-postgres pg_dump -U postgres trip_planner_db > backup.sql

# Restore database
cat backup.sql | docker exec -i trip-planner-postgres psql -U postgres trip_planner_db
```

---

## Next Steps

1. ✅ Install PostgreSQL (Docker recommended)
2. ✅ Create `.env` file with DB_URL
3. ✅ Run `python main.py` - tables created automatically
4. ✅ Test with `adk web` - conversations now persist!

Your conversations will now survive restarts and be ready for production deployment! 🚀
