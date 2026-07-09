@echo off
chcp 65001 >nul 2>&1
title Build MPC Movie Recommender .exe

echo.
echo  ========================================
echo   Building MPC Movie Recommender .exe
echo  ========================================
echo.

cd /d "%~dp0"

python --version 2>nul
if errorlevel 1 (
    echo  ERROR: Python not found.
    pause
    exit /b 1
)

echo  Checking PyInstaller...
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo  Installing PyInstaller...
    pip install pyinstaller
    echo.
)

echo  Building... (patches scipy, then runs PyInstaller)
echo.

python build_exe.py

echo.
pause
