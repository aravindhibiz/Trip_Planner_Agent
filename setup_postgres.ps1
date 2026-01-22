# PostgreSQL Setup Script for Trip Planner Agent
# This script helps you set up PostgreSQL for conversation storage

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host "  Trip Planner Agent - PostgreSQL Setup" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host ""

# Function to check if Docker is installed
function Test-Docker {
    try {
        $dockerVersion = docker --version 2>$null
        if ($dockerVersion) {
            Write-Host "[+] Docker is installed: " -NoNewline -ForegroundColor Green
            Write-Host $dockerVersion
            return $true
        }
    } catch {
        return $false
    }
    return $false
}

# Function to check if PostgreSQL container is running
function Test-PostgresContainer {
    $container = docker ps --filter "name=trip-planner-postgres" --format "{{.Names}}" 2>$null
    return ($container -eq "trip-planner-postgres")
}

# Main script
Write-Host "Checking prerequisites..." -ForegroundColor Yellow
Write-Host ""

# Check Docker
if (Test-Docker) {
    Write-Host "[+] Docker check passed" -ForegroundColor Green
} else {
    Write-Host "[!] Docker is not installed or not running" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install Docker Desktop from: https://www.docker.com/products/docker-desktop/" -ForegroundColor Yellow
    Write-Host "Then run this script again." -ForegroundColor Yellow
    Write-Host ""
    pause
    exit 1
}

Write-Host ""

# Check if container already exists
if (Test-PostgresContainer) {
    Write-Host "[+] PostgreSQL container is already running!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Container details:" -ForegroundColor Cyan
    docker ps --filter "name=trip-planner-postgres" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
} else {
    Write-Host "[!] PostgreSQL container not found. Starting setup..." -ForegroundColor Yellow
    Write-Host ""
    
    # Check if docker-compose.yml exists
    if (Test-Path "docker-compose.yml") {
        Write-Host "[*] Using docker-compose.yml..." -ForegroundColor Cyan
        docker-compose up -d
    } else {
        Write-Host "[*] Starting PostgreSQL container directly..." -ForegroundColor Cyan
        docker run --name trip-planner-postgres `
            -e POSTGRES_PASSWORD=tripplanner123 `
            -e POSTGRES_DB=trip_planner_db `
            -p 5432:5432 `
            -d postgres:15-alpine
    }
    
    Write-Host ""
    Write-Host "[+] Waiting for PostgreSQL to be ready..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    
    # Verify container started
    if (Test-PostgresContainer) {
        Write-Host "[+] PostgreSQL container started successfully!" -ForegroundColor Green
    } else {
        Write-Host "[!] Failed to start PostgreSQL container" -ForegroundColor Red
        Write-Host "Check Docker logs with: docker logs trip-planner-postgres" -ForegroundColor Yellow
        exit 1
    }
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan

# Check .env file
Write-Host ""
Write-Host "Checking configuration..." -ForegroundColor Yellow
Write-Host ""

if (Test-Path ".env") {
    Write-Host "[+] .env file exists" -ForegroundColor Green
    
    # Check if DB_URL is set
    $envContent = Get-Content ".env" -Raw
    if ($envContent -match "DB_URL=postgresql") {
        Write-Host "[+] PostgreSQL DB_URL is configured" -ForegroundColor Green
    } else {
        Write-Host "[!] DB_URL not set to PostgreSQL" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Please update your .env file with:" -ForegroundColor Cyan
        Write-Host "DB_URL=postgresql+asyncpg://postgres:tripplanner123@localhost:5432/trip_planner_db" -ForegroundColor White
    }
    
    # Check STORAGE_TYPE
    if ($envContent -match "STORAGE_TYPE=database") {
        Write-Host "[+] STORAGE_TYPE is set to database" -ForegroundColor Green
    } else {
        Write-Host "[!] STORAGE_TYPE should be set to 'database'" -ForegroundColor Yellow
    }
} else {
    Write-Host "[!] .env file not found" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Creating .env file from template..." -ForegroundColor Cyan
    
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "[+] Created .env from .env.example" -ForegroundColor Green
        Write-Host ""
        Write-Host "Please edit .env and add your GOOGLE_API_KEY" -ForegroundColor Yellow
    } else {
        # Create basic .env
        @"
# Storage Configuration
STORAGE_TYPE=database

# PostgreSQL Database Configuration
DB_URL=postgresql+asyncpg://postgres:tripplanner123@localhost:5432/trip_planner_db

# API Keys
GOOGLE_API_KEY=your_google_api_key_here
"@ | Out-File -FilePath ".env" -Encoding UTF8
        
        Write-Host "[+] Created .env file with PostgreSQL configuration" -ForegroundColor Green
        Write-Host ""
        Write-Host "[!] Please edit .env and add your GOOGLE_API_KEY" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan

# Test connection
Write-Host ""
Write-Host "Testing PostgreSQL connection..." -ForegroundColor Yellow
Write-Host ""

# Activate virtual environment if it exists
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "[*] Activating virtual environment..." -ForegroundColor Cyan
    & .venv\Scripts\Activate.ps1
}

# Run test script if it exists
if (Test-Path "test_postgres.py") {
    Write-Host "[*] Running connection test..." -ForegroundColor Cyan
    Write-Host ""
    python test_postgres.py
} else {
    Write-Host "[!] test_postgres.py not found, skipping connection test" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host ""

Write-Host "PostgreSQL is ready for your Trip Planner Agent!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Ensure GOOGLE_API_KEY is set in .env" -ForegroundColor White
Write-Host "  2. Run your agent: " -NoNewline -ForegroundColor White
Write-Host "python main.py" -ForegroundColor Yellow
Write-Host "  3. Or use web interface: " -NoNewline -ForegroundColor White
Write-Host "adk web" -ForegroundColor Yellow
Write-Host ""
Write-Host "Useful commands:" -ForegroundColor Cyan
Write-Host "  - Stop PostgreSQL:  " -NoNewline -ForegroundColor White
Write-Host "docker stop trip-planner-postgres" -ForegroundColor Yellow
Write-Host "  - Start PostgreSQL: " -NoNewline -ForegroundColor White
Write-Host "docker start trip-planner-postgres" -ForegroundColor Yellow
Write-Host "  - View logs:        " -NoNewline -ForegroundColor White
Write-Host "docker logs trip-planner-postgres" -ForegroundColor Yellow
Write-Host "  - Access database:  " -NoNewline -ForegroundColor White
Write-Host "docker exec -it trip-planner-postgres psql -U postgres -d trip_planner_db" -ForegroundColor Yellow
Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host ""
