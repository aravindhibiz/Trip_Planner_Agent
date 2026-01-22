# Running ADK Web with PostgreSQL Storage

## Key Insight: Different Drivers for Different Contexts

⚠️ **Important:** ADK uses different database connection methods:

| Context | Driver | Connection String | Why? |
|---------|--------|-------------------|------|
| `python main.py` | **Sync** (psycopg2) | `postgresql://...` | Avoids greenlet/async initialization issues |
| `adk web` | **Async** (asyncpg) | `postgresql+asyncpg://...` | Required by async web framework |

**Both save to the same PostgreSQL database** - just using different drivers!

---

## Problem
By default, `adk web` uses local file storage (SQLite) instead of your configured PostgreSQL database from `.env`.

## Solution
Use the `--session_service_uri` flag to specify PostgreSQL connection string.

---

## Quick Start

### Option 1: Use the Startup Script (Recommended)
```powershell
.\start_adk_web_postgres.ps1
```

This script automatically:
- Loads your `.env` configuration
- Extracts the `DB_URL`
- Starts `adk web` with PostgreSQL storage

### Option 2: Manual Command
```powershell
# IMPORTANT: adk web requires async driver (asyncpg)
adk web --session_service_uri "postgresql+asyncpg://postgres:postgres@localhost:5432/trip_planner"
```

**Note:** `adk web` requires the **async** driver (`postgresql+asyncpg://`), while `python main.py` uses the sync driver (`postgresql://`) to avoid greenlet issues.

---

## Comparison

### Default ADK Web (Without Configuration)
```powershell
adk web
```
**Storage:**
- ✗ Uses local SQLite: `trip_planner_agent\.adk\session.db`
- ✗ Each agent has separate storage
- ✗ Conversations NOT in PostgreSQL

### ADK Web with PostgreSQL
```powershell
# Note: Uses async driver (asyncpg) - required by adk web
adk web --session_service_uri "postgresql+asyncpg://postgres:postgres@localhost:5432/trip_planner"
```
**Storage:**
- ✓ Uses PostgreSQL database
- ✓ All agents share same database
- ✓ Conversations persist to PostgreSQL
- ✓ Can query with SQL

---

## Verification

### 1. Check ADK Web Logs
When starting with PostgreSQL, you should see:
```
INFO - Using DatabaseSessionService with URL: postgresql://...
```

Instead of:
```
INFO - Using per-agent session storage rooted at D:\Trip_Planner_Agent
```

### 2. Query PostgreSQL Directly
```powershell
psql -U postgres -d trip_planner

# Check sessions table
SELECT id, app_name, user_id, to_timestamp(last_update_time) 
FROM sessions 
ORDER BY last_update_time DESC;

# Check events
SELECT COUNT(*) FROM events;
```

### 3. Test in Browser
1. Open http://localhost:8000
2. Start a conversation with your agent
3. Run the SQL query above to see the session and events

---

## Configuration Files

### Your .env File
```env
STORAGE_TYPE=database
DB_URL=postgresql://postgres:postgres@localhost:5432/trip_planner
GOOGLE_API_KEY=your_key_here
```

**Important:** The `STORAGE_TYPE` environment variable is NOT used by `adk web`. You must use the `--session_service_uri` flag.

---

## Storage Comparison Table

| Method | Command | Storage Location | Persists? |
|--------|---------|------------------|-----------|
| `python main.py` | Direct script | Uses `.env` DB_URL | ✓ |
| `adk web` (default) | Web interface | Local SQLite files | ✓ (local only) |
| `adk web --session_service_uri` | Web with config | PostgreSQL | ✓ |

---

## Common Issues

### Issue 0: Driver Compatibility
**Problem:** `adk web` requires async driver but `main.py` uses sync driver

**Solution:** 
- For `adk web`: Use `postgresql+asyncpg://...` (async)
- For `main.py`: Use `postgresql://...` (sync, avoids greenlet errors)
- The startup script handles this conversion automatically

### Issue 1: Still Using Local Storage
**Problem:** After running `adk web`, logs show "Using per-agent session storage"

**Solution:** You must use the `--session_service_uri` flag with async driver:
```powershell
adk web --session_service_uri "postgresql+asyncpg://postgres:postgres@localhost:5432/trip_planner"
```

### Issue 2: Connection Refused
**Problem:** Cannot connect to PostgreSQL

**Check:**
```powershell
# Verify PostgreSQL is running
Get-Service postgresql*

# Test connection
psql -U postgres -d trip_planner -c "SELECT 1"
```

### Issue 3: Wrong Database URL Format
**Correct formats:**
- ✓ `postgresql+asyncpg://postgres:pass@localhost:5432/dbname` (for `adk web`)
- ✓ `postgresql://postgres:pass@localhost:5432/dbname` (for `main.py`)
- ✓ `sqlite+aiosqlite:///./sessions.db` (SQLite)
- ✗ `postgresql://...` for adk web (must use asyncpg)
- ✗ `postgresql+asyncpg://...` for main.py (causes greenlet errors)

---

## Multiple Ways to Run Your Agent

### 1. Python Script (Uses .env automatically)
```powershell
python main.py
```
- ✓ Reads `DB_URL` from `.env`
- ✓ Uses PostgreSQL
- ✗ No web interface

### 2. ADK Web with PostgreSQL
```powershell
.\start_adk_web_postgres.ps1
# or
adk web --session_service_uri "postgresql+asyncpg://postgres:postgres@localhost:5432/trip_planner"
```
- ✓ Web interface
- ✓ Uses PostgreSQL
- ✓ Same database as main.py
- ℹ️ Uses async driver (asyncpg)

### 3. ADK Web Default (SQLite)
```powershell
adk web
```
- ✓ Web interface
- ✗ Uses separate SQLite files
- ✗ Different storage than main.py

---

## Environment-Specific Configuration

### Development (Quick Testing)
```powershell
# Use in-memory (fast, no persistence)
adk web --session_service_uri "memory://"
```

### Local Development (Persistent)
```powershell
# Use local SQLite
adk web --session_service_uri "sqlite+aiosqlite:///./sessions.db"
```

### Production (PostgreSQL)
```powershell
# Use PostgreSQL with async driver (required for adk web)
adk web --session_service_uri "postgresql+asyncpg://user:pass@localhost:5432/dbname"
```

---

## Additional Options

```powershell
# Change port
adk web --port 3000 --session_service_uri "postgresql+asyncpg://postgres:postgres@localhost:5432/trip_planner"

# Custom host
adk web --host 0.0.0.0 --session_service_uri "postgresql+asyncpg://postgres:postgres@localhost:5432/trip_planner"

# Disable auto-reload
adk web --no-reload --session_service_uri "postgresql+asyncpg://postgres:postgres@localhost:5432/trip_planner"
```

---

## Best Practices

1. **Use environment variables:**
   ```powershell
   $DB_URL = $env:DB_URL
   adk web --session_service_uri $DB_URL
   ```

2. **Use the startup script:**
   - Automatically loads from `.env`
   - Handles configuration
   - Shows clear status

3. **Verify storage after starting:**
   - Check logs for "Using DatabaseSessionService"
   - Query PostgreSQL to confirm

4. **Keep both scripts:**
   - `start_adk_web.ps1` - SQLite (default)
   - `start_adk_web_postgres.ps1` - PostgreSQL (production)

---

## Summary

✓ **What Works Now:**
- Running `python main.py` saves to PostgreSQL
- Running `.\start_adk_web_postgres.ps1` saves to PostgreSQL
- Both methods use the same database
- You can query conversations with SQL

✓ **What's Different:**
- Regular `adk web` uses local SQLite (not PostgreSQL)
- You must use `--session_service_uri` flag for PostgreSQL
- The `.env` file's `STORAGE_TYPE` is only for Python scripts

✓ **Next Steps:**
1. Use `.\start_adk_web_postgres.ps1` instead of `adk web`
2. All conversations will now be saved to PostgreSQL
3. Query your database to see the results
