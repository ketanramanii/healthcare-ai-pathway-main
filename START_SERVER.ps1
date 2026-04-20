# ===================================================================
# Healthcare AI Pathway - Server Startup Script
# ===================================================================
# This script starts the backend Flask server on port 5000
# All frontend files are now served from the backend, so NO separate
# frontend server is needed.
# ===================================================================

# Set the project directory
$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Change to project directory
Set-Location $projectDir

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Check if virtual environment exists
if (-not (Test-Path ".\venv")) {
    Write-Host "! Virtual environment not found. Creating one..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Cyan
& ".\venv\Scripts\Activate.ps1"

# Install/update requirements
Write-Host "Installing dependencies..." -ForegroundColor Cyan
pip install -q -r backend/requirements.txt

# Start the server
Write-Host "`n" -ForegroundColor Green
Write-Host "======================================================" -ForegroundColor Green
Write-Host "✓ Healthcare AI Backend Server Starting" -ForegroundColor Green
Write-Host "======================================================" -ForegroundColor Green
Write-Host "Backend: http://127.0.0.1:5000" -ForegroundColor Cyan
Write-Host "Dashboard: http://127.0.0.1:5000/dashboard" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Green
Write-Host "`n" -ForegroundColor Green

python run_server.py
