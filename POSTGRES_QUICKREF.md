# PostgreSQL Quick Reference for Trip Planner Agent

## Quick Start

### Option 1: Automated Setup (Recommended)
```powershell
# Run the setup script
.\setup_postgres.ps1
```

### Option 2: Manual Docker Setup
```powershell
# Start PostgreSQL container
docker run --name trip-planner-postgres `
  -e POSTGRES_PASSWORD=tripplanner123 `
  -e POSTGRES_DB=trip_planner_db `
  -p 5432:5432 `
  -d postgres:15-alpine

# Or use docker-compose
docker-compose up -d
```

### Option 3: Docker Compose
```powershell
docker-compose up -d
```

---

## Configuration

### .env File
```env
STORAGE_TYPE=database
DB_URL=postgresql+asyncpg://postgres:tripplanner123@localhost:5432/trip_planner_db
GOOGLE_API_KEY=your_api_key_here
```

---

## Usage

### Run Your Agent
```powershell
# Command line
python main.py

# Web interface
adk web

# With specific storage type
$env:STORAGE_TYPE="database"
python main.py
```

### Test Connection
```powershell
python test_postgres.py
```

---

## Docker Commands

### Container Management
```powershell
# Start container
docker start trip-planner-postgres

# Stop container
docker stop trip-planner-postgres

# Restart container
docker restart trip-planner-postgres

# View status
docker ps -a --filter "name=trip-planner-postgres"

# View logs
docker logs trip-planner-postgres
docker logs -f trip-planner-postgres  # Follow logs

# Remove container (WARNING: deletes data)
docker rm -f trip-planner-postgres
```

### Database Access
```powershell
# Connect to PostgreSQL shell
docker exec -it trip-planner-postgres psql -U postgres -d trip_planner_db

# Run single SQL command
docker exec trip-planner-postgres psql -U postgres -d trip_planner_db -c "SELECT COUNT(*) FROM sessions;"
```

---

## SQL Queries

### Inside psql shell
```sql
-- List all tables
\dt

-- Describe sessions table
\d sessions

-- View all sessions
SELECT id, app_name, user_id, 
       to_timestamp(last_update_time) as last_update 
FROM sessions;

-- View recent sessions
SELECT id, app_name, user_id, 
       to_timestamp(last_update_time) as last_update 
FROM sessions 
ORDER BY last_update_time DESC 
LIMIT 10;

-- Count sessions per user
SELECT user_id, COUNT(*) as session_count 
FROM sessions 
GROUP BY user_id;

-- View events for a specific session
SELECT * FROM events 
WHERE session_id = 'your-session-id' 
ORDER BY timestamp;

-- Count total events
SELECT COUNT(*) FROM events;

-- View session state
SELECT id, state 
FROM sessions 
WHERE app_name = 'Trip Planner';

-- Delete old sessions (older than 7 days)
DELETE FROM sessions 
WHERE last_update_time < extract(epoch from now() - interval '7 days');

-- Exit psql
\q
```

---

## Backup & Restore

### Backup
```powershell
# Create backup
docker exec trip-planner-postgres pg_dump -U postgres trip_planner_db > backup_$(Get-Date -Format "yyyyMMdd_HHmmss").sql

# Backup with docker-compose
docker-compose exec postgres pg_dump -U postgres trip_planner_db > backup.sql
```

### Restore
```powershell
# Restore from backup
Get-Content backup.sql | docker exec -i trip-planner-postgres psql -U postgres trip_planner_db

# Or
docker exec -i trip-planner-postgres psql -U postgres trip_planner_db < backup.sql
```

---

## Troubleshooting

### Connection Issues

**Problem**: Can't connect to database
```powershell
# Check if container is running
docker ps

# Check container logs
docker logs trip-planner-postgres

# Verify port is accessible
Test-NetConnection localhost -Port 5432
```

**Problem**: "password authentication failed"
- Check DB_URL in .env matches container password
- Default password: `tripplanner123`

**Problem**: "database does not exist"
```powershell
# Create database
docker exec trip-planner-postgres psql -U postgres -c "CREATE DATABASE trip_planner_db;"
```

### Performance Issues

**Problem**: Slow queries
```sql
-- Check table sizes
SELECT 
  schemaname,
  tablename,
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables 
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Add indexes if needed
CREATE INDEX idx_sessions_user ON sessions(user_id);
CREATE INDEX idx_events_session ON events(session_id);
```

### Data Management

**Problem**: Database getting too large
```sql
-- Clean old sessions
DELETE FROM sessions 
WHERE last_update_time < extract(epoch from now() - interval '30 days');

-- Vacuum to reclaim space
VACUUM FULL;
```

---

## Production Checklist

- [ ] Use strong password (not default)
- [ ] Enable SSL connections
- [ ] Set up regular backups
- [ ] Configure connection pooling
- [ ] Add indexes for performance
- [ ] Set up monitoring
- [ ] Configure log rotation
- [ ] Implement data retention policy
- [ ] Use environment-specific configs
- [ ] Store credentials securely (Azure Key Vault, AWS Secrets Manager, etc.)

---

## Connection String Formats

### Local Docker
```
postgresql+asyncpg://postgres:tripplanner123@localhost:5432/trip_planner_db
```

### Google Cloud SQL
```
postgresql+asyncpg://user:pass@/dbname?host=/cloudsql/project:region:instance
```

### AWS RDS
```
postgresql+asyncpg://user:pass@instance.region.rds.amazonaws.com:5432/dbname
```

### Azure Database
```
postgresql+asyncpg://user@server:pass@server.postgres.database.azure.com:5432/dbname?sslmode=require
```

### With SSL
```
postgresql+asyncpg://user:pass@host:5432/dbname?sslmode=require&sslrootcert=/path/to/cert
```

---

## Environment Variables

```powershell
# Set for current session
$env:STORAGE_TYPE="database"
$env:DB_URL="postgresql+asyncpg://postgres:tripplanner123@localhost:5432/trip_planner_db"

# Or use .env file (recommended)
# Create .env file and python-dotenv will load it automatically
```

---

## Migration from SQLite

```python
# See POSTGRES_SETUP.md for detailed migration steps
# Basic approach:
# 1. Read sessions from SQLite
# 2. Write sessions to PostgreSQL
# 3. Update .env to use PostgreSQL
```

---

## Monitoring

### Check Database Size
```sql
SELECT pg_size_pretty(pg_database_size('trip_planner_db'));
```

### Active Connections
```sql
SELECT count(*) FROM pg_stat_activity WHERE datname = 'trip_planner_db';
```

### Connection Details
```sql
SELECT pid, usename, application_name, client_addr, state 
FROM pg_stat_activity 
WHERE datname = 'trip_planner_db';
```

---

## Useful Links

- [ADK Sessions Documentation](https://google.github.io/adk-docs/sessions/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Docker PostgreSQL Image](https://hub.docker.com/_/postgres)
- [asyncpg Documentation](https://magicstack.github.io/asyncpg/)

---

## Need Help?

1. Check logs: `docker logs trip-planner-postgres`
2. Test connection: `python test_postgres.py`
3. Review setup guide: [POSTGRES_SETUP.md](POSTGRES_SETUP.md)
4. Check ADK documentation: https://google.github.io/adk-docs/
