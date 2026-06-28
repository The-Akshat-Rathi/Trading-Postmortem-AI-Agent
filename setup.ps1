# One-command setup for Windows PowerShell.
# Usage:  .\setup.ps1
#
# Checks your Python version, creates/reuses a venv, and installs only the
# core (mock-mode) dependencies. Run this instead of typing each step by hand.

$ErrorActionPreference = "Stop"

Write-Host "Checking Python version..." -ForegroundColor Cyan
$pyVersion = (python --version) 2>&1
Write-Host $pyVersion

if ($pyVersion -notmatch "Python 3\.(11|12|13)\.") {
    Write-Host ""
    Write-Host "WARNING: This project is tested on Python 3.11-3.13." -ForegroundColor Yellow
    Write-Host "You have: $pyVersion" -ForegroundColor Yellow
    Write-Host "If install fails below, install Python 3.11 from python.org and re-run this script." -ForegroundColor Yellow
    Write-Host ""
}

if (Test-Path ".venv") {
    Write-Host "Reusing existing .venv" -ForegroundColor Cyan
} else {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    python -m venv .venv
}

Write-Host "Activating virtual environment..." -ForegroundColor Cyan
. .\.venv\Scripts\Activate.ps1

Write-Host "Upgrading pip..." -ForegroundColor Cyan
python -m pip install --upgrade pip

Write-Host "Installing core dependencies (mock-mode only, no API key needed)..." -ForegroundColor Cyan
python -m pip install -r requirements.txt

Write-Host ""
Write-Host "Setup complete. Try:" -ForegroundColor Green
Write-Host "  python main.py sample_data/sample_trades.csv --out report.md"
Write-Host "  streamlit run app.py"
Write-Host "  pytest tests/ -v"
