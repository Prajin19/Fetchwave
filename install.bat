@echo off
REM Fetchwave Installation Script for Windows

echo ================================
echo    Fetchwave - Setup & Install
echo ================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo [1/5] Checking Python version...
python --version
echo.

echo [2/5] Installing required Python packages...
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo.

echo [3/5] Checking for FFmpeg...
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo.
    echo WARNING: FFmpeg is not installed or not in PATH
    echo FFmpeg is required to convert videos to MP3
    echo.
    echo Download from: https://ffmpeg.org/download.html
    echo Or install via: https://www.gyan.dev/ffmpeg/builds/
    echo.
) else (
    echo FFmpeg found!
)
echo.

echo [4/5] Building executable with PyInstaller...
pip install pyinstaller
pyinstaller Fetchwave.spec
if errorlevel 1 (
    echo ERROR: Failed to build executable
    pause
    exit /b 1
)
echo.

echo [5/5] Installation complete!
echo.
echo ================================
echo Executable location: dist\Fetchwave.exe
echo.
echo To run the app:
echo   Option 1: Double-click dist\Fetchwave.exe
echo   Option 2: python Fetchwave.py
echo ================================
echo.
pause
