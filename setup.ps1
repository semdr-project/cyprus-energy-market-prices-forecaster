# Cyprus Energy Market Prices Forecaster - Windows setup
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "Setting up Cyprus Energy Market Prices Forecaster..." -ForegroundColor Cyan

# Create virtual environment if it doesn't exist
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv venv
} else {
    Write-Host "Virtual environment already exists."
}

# Install dependencies
Write-Host "Installing dependencies..."
& .\venv\Scripts\pip.exe install -q --upgrade pip
& .\venv\Scripts\pip.exe install -q -r requirements.txt

# Copy .env from example if .env doesn't exist
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env from .env.example..."
    Copy-Item .env.example .env
    Write-Host "Edit .env to set INPUT_FILE and other options."
} else {
    Write-Host ".env already exists."
}

Write-Host ""
Write-Host "Setup complete. To run the forecaster:" -ForegroundColor Green
Write-Host "  .\venv\Scripts\Activate.ps1"
Write-Host "  python forecaster.py"
Write-Host ""
Write-Host "Or in one line:"
Write-Host "  .\venv\Scripts\python.exe forecaster.py"
