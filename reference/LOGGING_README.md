# Logging Configuration for Trip Planner Agent

## Overview

The Trip Planner Agent now includes comprehensive structured logging throughout the application. This provides visibility into agent operations, API calls, errors, and performance metrics.

## Features

### 1. **Structured Logging**
- **Format**: `timestamp - module - level - [file:line] - message`
- **Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Dual Output**: Console (INFO+) and File (DEBUG+)

### 2. **Log Destinations**

#### Console Output (stdout)
- **Level**: INFO and above
- **Purpose**: Real-time monitoring during development
- **Format**: Colored output with timestamps

#### File Output (trip_planner.log)
- **Level**: DEBUG and above
- **Purpose**: Complete audit trail for debugging
- **Rotation**: Manual (consider implementing rotation for production)
- **Encoding**: UTF-8 to handle international characters

### 3. **What's Logged**

#### Application Events
- Application startup and shutdown
- Session creation and management
- Agent execution start/end with duration
- User queries (first 100 chars for privacy)

#### Tool Invocations
```
2026-01-19 10:30:15 - weather_api - INFO - [weather_api.py:45] - Fetching weather for Mumbai on 2026-01-25
2026-01-19 10:30:16 - weather_api - INFO - [weather_api.py:78] - Weather data retrieved successfully for Mumbai on 2026-01-25: 28°C max, Clear
```

#### API Calls
```
2026-01-19 10:30:20 - flight_api - INFO - [flight_api.py:62] - Searching flights: Chennai → Mumbai on 2026-01-25 for 1 adult(s)
2026-01-19 10:30:22 - flight_api - DEBUG - [flight_api.py:85] - Calling SerpAPI for flights with params: {...}
2026-01-19 10:30:24 - flight_api - INFO - [flight_api.py:195] - Found 8 flights for MAA → BOM on 2026-01-25. Cheapest: ₹2100
```

#### Errors
```
2026-01-19 10:30:30 - hotel_api - ERROR - [hotel_api.py:67] - SerpAPI hotel search error: Insufficient credits
```

### 4. **Log Levels**

| Level | Usage | Example |
|-------|-------|---------|
| DEBUG | Detailed diagnostic info | API request parameters, data parsing |
| INFO | General informational events | Tool calls, successful operations |
| WARNING | Warning messages | Degraded functionality, recoverable errors |
| ERROR | Error events | API failures, exceptions |
| CRITICAL | Critical failures | System crashes, data corruption |

## Configuration

### Basic Setup (Already Configured)

The logging is automatically configured when you run `main.py`:

```python
from main import setup_logging
logger = setup_logging()
```

### Customization

#### Change Log Levels

**For Development (more verbose):**
```python
root_logger.setLevel(logging.DEBUG)
console_handler.setLevel(logging.DEBUG)
```

**For Production (less verbose):**
```python
root_logger.setLevel(logging.INFO)
console_handler.setLevel(logging.WARNING)
```

#### Modify Log Format

Edit the formatter in `main.py`:

```python
formatter = logging.Formatter(
    fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
```

#### Add Rotating File Handler (Recommended for Production)

```python
from logging.handlers import RotatingFileHandler

file_handler = RotatingFileHandler(
    'trip_planner.log',
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5,
    encoding='utf-8'
)
```

## Using Logs

### Development

1. **Run the application:**
   ```bash
   python main.py
   ```

2. **Monitor console** for real-time INFO messages

3. **Check `trip_planner.log`** for detailed DEBUG information

### Debugging

1. **Search for errors:**
   ```bash
   Select-String -Path "trip_planner.log" -Pattern "ERROR|CRITICAL"
   ```

2. **Filter by module:**
   ```bash
   Select-String -Path "trip_planner.log" -Pattern "flight_api"
   ```

3. **View last 50 lines:**
   ```bash
   Get-Content "trip_planner.log" -Tail 50
   ```

### Performance Analysis

Look for duration logs:
```bash
Select-String -Path "trip_planner.log" -Pattern "completed in"
```

Example output:
```
2026-01-19 10:30:45 - __main__ - INFO - [main.py:165] - Agent execution completed in 24.53 seconds
```

## Production Considerations

### 1. **Cloud Logging Integration**

For production, integrate with Google Cloud Logging:

```python
import google.cloud.logging

client = google.cloud.logging.Client()
client.setup_logging()

# Existing handlers still work
logger = setup_logging()
```

### 2. **Structured JSON Logs**

Use `python-json-logger` for machine-parseable logs:

```bash
pip install python-json-logger
```

```python
from pythonjsonlogger import jsonlogger

formatter = jsonlogger.JsonFormatter(
    '%(asctime)s %(name)s %(levelname)s %(message)s'
)
```

### 3. **Log Aggregation**

Consider:
- **Cloud Logging** (Google Cloud)
- **CloudWatch** (AWS)
- **ELK Stack** (Elasticsearch, Logstash, Kibana)
- **Datadog**, **New Relic**, **Splunk**

### 4. **Sensitive Data**

⚠️ **Never log:**
- API keys or secrets
- User passwords
- Personal identifiable information (PII)
- Credit card numbers
- Session tokens

Currently implemented safeguards:
- API keys retrieved but never logged
- User queries truncated to 100 chars
- State dumps excluded from production INFO level

### 5. **Log Retention**

Set up retention policies:
- Development: 7 days
- Staging: 30 days  
- Production: 90+ days (compliance dependent)

## Monitoring & Alerting

### Key Metrics to Monitor

1. **Error Rate**
   - Track ERROR and CRITICAL log count
   - Alert if > threshold (e.g., 10 errors/hour)

2. **API Failures**
   - SerpAPI errors
   - Weather API timeouts
   - Network failures

3. **Performance**
   - Agent execution time
   - API response times
   - Tool invocation duration

4. **Cost Tracking**
   - SerpAPI call count
   - Gemini API usage

### Sample Monitoring Query (Google Cloud)

```
resource.type="cloud_run_revision"
severity>=ERROR
jsonPayload.module="flight_api" OR jsonPayload.module="hotel_api"
```

## Troubleshooting

### Issue: Logs not appearing

**Check:**
1. Logging setup is called: `logger = setup_logging()`
2. Log file permissions: ensure write access to directory
3. Log level: ensure not set too high (e.g., CRITICAL only)

### Issue: Too much log output

**Solution:**
1. Increase console log level to WARNING
2. Filter third-party library logs:
   ```python
   logging.getLogger('urllib3').setLevel(logging.ERROR)
   ```

### Issue: Log file too large

**Solution:**
1. Implement RotatingFileHandler (see above)
2. Set up log rotation with OS tools:
   - Linux: `logrotate`
   - Windows: Task Scheduler + PowerShell script

## Examples

### Adding Logging to New Modules

```python
import logging

# At module level
logger = logging.getLogger(__name__)

def my_function():
    logger.info("Starting my_function")
    
    try:
        result = some_operation()
        logger.debug(f"Operation result: {result}")
        return result
    except Exception as e:
        logger.error(f"Operation failed: {e}", exc_info=True)
        raise
```

### Context-Aware Logging

```python
logger.info(f"Processing request for user {user_id}, session {session_id}")
```

### Performance Logging

```python
import time

start = time.time()
result = expensive_operation()
duration = time.time() - start
logger.info(f"Operation completed in {duration:.2f}s")
```

## Best Practices

1. ✅ **Use appropriate log levels** - INFO for normal operations, DEBUG for diagnostics
2. ✅ **Include context** - user_id, session_id, operation details
3. ✅ **Log exceptions with stack traces** - use `exc_info=True`
4. ✅ **Be concise** - log essential information, avoid noise
5. ✅ **Use structured logging** - consider JSON format for production
6. ❌ **Don't log in loops** - log summary instead of every iteration
7. ❌ **Don't log sensitive data** - API keys, passwords, PII
8. ❌ **Don't over-log** - balance visibility with performance

## Future Enhancements

- [ ] Implement log rotation (RotatingFileHandler)
- [ ] Add Cloud Trace integration
- [ ] Include request ID for distributed tracing
- [ ] Add cost tracking logs (API usage)
- [ ] Implement structured JSON logging
- [ ] Add performance metrics (histogram)
- [ ] Set up log-based alerting
- [ ] Create logging dashboard (Grafana/Kibana)

## References

- [Python Logging Documentation](https://docs.python.org/3/library/logging.html)
- [Google Cloud Logging](https://cloud.google.com/logging/docs/setup/python)
- [ADK Observability Guide](https://google.github.io/adk-docs/observability/)
- [12-Factor App Logging](https://12factor.net/logs)
