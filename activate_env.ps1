# Kaiju Guardians: Earth's Protectors - Virtual Environment Activation Script (PowerShell)
# This script activates the virtual environment for development

Write-Host "🎮 Activating Kaiju Guardians Development Environment..." -ForegroundColor Green
Write-Host ""

# Check if virtual environment exists
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "❌ Virtual environment not found!" -ForegroundColor Red
    Write-Host "Please run the setup commands first to create the virtual environment." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Activate the virtual environment
& "venv\Scripts\Activate.ps1"

Write-Host "✅ Virtual environment activated!" -ForegroundColor Green
Write-Host "You are now in the (kaiju-guardians) environment." -ForegroundColor Cyan
Write-Host ""
Write-Host "Available commands:" -ForegroundColor Yellow
Write-Host "  python test_pygame_setup.py  - Test the pygame installation" -ForegroundColor White
Write-Host "  pytest                       - Run tests" -ForegroundColor White
Write-Host "  black src/                   - Format code" -ForegroundColor White
Write-Host "  pylint src/                  - Lint code" -ForegroundColor White
Write-Host "  mypy src/                    - Type check code" -ForegroundColor White
Write-Host "  pre-commit install           - Install git hooks" -ForegroundColor White
Write-Host ""
Write-Host "To deactivate, type: deactivate" -ForegroundColor Magenta
Write-Host ""