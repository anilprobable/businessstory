# BusinessStory AI Studio V1.4 — Windows PowerShell Startup Script
# Launches the No-Code Creator Dashboard in safe DEMO MODE by default.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$VenvStreamlit = Join-Path $RepoRoot ".venv\Scripts\streamlit.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating local virtual environment (.venv)..." -ForegroundColor Cyan
    python -m venv .venv
}

if (-not (Test-Path $VenvStreamlit)) {
    Write-Host "Installing V1.4 dashboard dependencies..." -ForegroundColor Cyan
    & $VenvPython -m pip install -r requirements-dashboard.txt
}

if (-not $env:BUSINESSSTORY_DASHBOARD_MODE) {
    $env:BUSINESSSTORY_DASHBOARD_MODE = "DEMO"
}

Write-Host "Starting BusinessStory AI Studio V1.4 ($($env:BUSINESSSTORY_DASHBOARD_MODE) MODE)..." -ForegroundColor Green
Write-Host "Open http://localhost:8501 in your browser. Press Ctrl+C to stop." -ForegroundColor Yellow
& $VenvStreamlit run dashboard/app.py
