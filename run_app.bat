@echo off
chcp 65001 >nul 2>&1
title MPC Movie Recommender

echo.
echo  ========================================
echo     MPC Movie Recommender
echo  ========================================
echo.

cd /d "%~dp0"

echo  Checking Python...
python --version 2>nul
if errorlevel 1 (
    echo.
    echo  ERROR: Python is not installed or not in PATH.
    echo  Install Python 3.8+ from https://python.org
    echo  Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)
echo.

if not exist ".deps_ok" (
    echo  First run: installing dependencies...
    echo.
    pip install pandas numpy scikit-learn rapidfuzz flask pywebview
    echo.
    if errorlevel 1 (
        echo  WARNING: Some packages may have failed.
        echo  The app will try to run anyway.
        echo.
    )
    echo ok > .deps_ok
    echo  Done!
    echo.
)

echo  Starting application...
echo  A window will open shortly.
echo  Close this console to stop the app.
echo.

python app.py

echo.
echo  ========================================
echo  App exited. If there was an error above,
echo  please report it.
echo  ========================================
echo.
pause
