@echo off
REM EPC Agent Quick Start Script for Windows

echo ==================================================
echo EPC Document Collection Agent - Quick Start
echo ==================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo X Python is not installed. Please install Python 3.8 or higher.
    pause
    exit /b 1
)

echo + Python found
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
    echo + Virtual environment created
) else (
    echo + Virtual environment already exists
)
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
echo + Virtual environment activated
echo.

REM Install dependencies
echo Installing dependencies...
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo + Dependencies installed
echo.

REM Install Playwright browsers
echo Installing Playwright browsers...
playwright install chromium
echo + Playwright browsers installed
echo.

REM Setup directories
echo Setting up directory structure...
python config.py
echo + Directories created
echo.

REM Run the agent
echo ==================================================
echo Starting EPC Agent
echo ==================================================
echo.
echo Press Ctrl+C to stop at any time
echo.
timeout /t 2 /nobreak >nul

python agent.py %*