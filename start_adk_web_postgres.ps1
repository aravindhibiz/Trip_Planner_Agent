# Start ADK Web with PostgreSQL Storage
# This script starts the ADK web interface configured to use your local PostgreSQL database

Write-Host "Starting ADK Web with PostgreSQL Storage..." -ForegroundColor Cyan
Write-Host ""

# Load environment variables from .env
if (Test-Path ".env") {
    Get-Content ".env" | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]+?)\s*=\s*(.+?)\s*$') {
            $key = $matches[1]
            $value = $matches[2]
            # Remove quotes if present
            $value = $value -replace '^"(.*)"$', '$1'
            $value = $value -replace "^'(.*)'$", '$1'
            [Environment]::SetEnvironmentVariable($key, $value, "Process")
            Write-Host "  Loaded: $key" -ForegroundColor Green
        }
    }
    Write-Host ""
}

# Get the DB_URL from environment
$DB_URL = $env:DB_URL

if (-not $DB_URL) {
    Write-Host "Error: DB_URL not found in .env file" -ForegroundColor Red
    Write-Host "Please ensure your .env file contains:" -ForegroundColor Yellow
    Write-Host "  DB_URL=postgresql://postgres:yourpassword@localhost:5432/trip_planner" -ForegroundColor White
    Write-Host ""
    pause
    exit 1
}

Write-Host "Database Configuration:" -ForegroundColor Cyan
Write-Host "  Using: $($DB_URL.Split('@')[0])@***" -ForegroundColor White
Write-Host ""

# Convert to async driver for adk web (required)
$ASYNC_DB_URL = $DB_URL -replace '^postgresql://', 'postgresql+asyncpg://'
Write-Host "  Converted to async driver for adk web" -ForegroundColor Gray
Write-Host ""

Write-Host "Starting ADK Web Server..." -ForegroundColor Yellow
Write-Host ""

# Start adk web with PostgreSQL session service (using async driver)
adk web --session_service_uri $ASYNC_DB_URL

# Note: The above command will run until you press CTRL+C
