@echo off
REM Purple Merit ETL Service Runner for Windows
REM Usage: run_etl.bat [seed|stream] [options]

setlocal enabledelayedexpansion

echo Purple Merit ETL Service
echo =======================

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if virtual environment exists
if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies if requirements.txt exists
if exist "requirements.txt" (
    echo Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
)

REM Check command line arguments
if "%1"=="" (
    echo Usage: run_etl.bat [seed^|stream] [options]
    echo.
    echo Examples:
    echo   run_etl.bat seed
    echo   run_etl.bat seed --data-dir data/sample
    echo   run_etl.bat stream
    echo   run_etl.bat stream --watch-dir data/incoming
    echo.
    echo Press any key to exit...
    pause >nul
    exit /b 1
)

REM Run the ETL service
echo Starting ETL service...
python main_etl.py %*

REM Keep window open if there was an error
if errorlevel 1 (
    echo.
    echo ETL service exited with an error
    echo Press any key to exit...
    pause >nul
)

endlocal
