@echo off
setlocal enabledelayedexpansion

REM Check if YouDube.exe exists
if not exist "dist\YouDube.exe" (
    echo ERROR: dist\YouDube.exe not found!
    echo.
    echo Please run: .\install.bat
    pause
    exit /b 1
)

echo Starting YouDube...
echo.

REM Run the app with error handling
start "" "dist\YouDube.exe"

if errorlevel 1 (
    echo.
    echo ERROR: Failed to start YouDube
    echo.
    echo If you see "FFmpeg not found" error:
    echo 1. Install FFmpeg: https://ffmpeg.org/download.html
    echo 2. Add it to PATH or run: ffmpeg -version
    echo.
    pause
)

endlocal
