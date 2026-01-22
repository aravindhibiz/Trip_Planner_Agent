# Start ADK Web with SQLite Storage (Quick & Easy)
# This script starts the ADK web interface with SQLite database for persistent storage

Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host "Starting ADK Web with SQLite Storage" -ForegroundColor Cyan
Write-Host "=" * 80 -ForegroundColor Cyan

# Activate virtual environment if it exists
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & ".\.venv\Scripts\Activate.ps1"
} else {
    Write-Host "⚠️  Virtual environment not found at .\.venv" -ForegroundColor Yellow
    Write-Host "    Proceeding with system Python..." -ForegroundColor Gray
}

Write-Host ""
Write-Host "Configuration:" -ForegroundColor Yellow
Write-Host "  Database: SQLite (file-based)" -ForegroundColor White
Write-Host "  File: .\trip_planner_sessions.db" -ForegroundColor White
Write-Host "  Web Port: 8000" -ForegroundColor White
Write-Host ""
Write-Host "Access at: http://localhost:8000" -ForegroundColor Green
Write-Host "All conversations will be saved to trip_planner_sessions.db" -ForegroundColor Green
Write-Host ""
Write-Host "Press Ctrl+C to stop" -ForegroundColor Gray
Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host ""

# Start ADK web with SQLite session service
python -m google.adk.cli web --port 8000 --session_db_url "sqlite+aiosqlite:///./trip_planner_sessions.db" .
