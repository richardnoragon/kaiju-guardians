@echo off
REM Kaiju Guardians: Earth's Protectors - Virtual Environment Activation Script (Windows)
REM This script activates the virtual environment for development

echo 🎮 Activating Kaiju Guardians Development Environment...
echo.

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo ❌ Virtual environment not found!
    echo Please run setup_environment.bat first to create the virtual environment.
    pause
    exit /b 1
)

REM Activate the virtual environment
call venv\Scripts\activate.bat

echo ✅ Virtual environment activated!
echo You are now in the (kaiju-guardians) environment.
echo.
echo Available commands:
echo   python test_pygame_setup.py  - Test the pygame installation
echo   pytest                       - Run tests
echo   black src/                   - Format code
echo   pylint src/                  - Lint code
echo   mypy src/                    - Type check code
echo.
echo To deactivate, type: deactivate
echo.

REM Keep the command prompt open
cmd /k