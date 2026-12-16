@echo off
setlocal enabledelayedexpansion

REM Check if Fetchwave.exe exists
if not exist "dist\Fetchwave.exe" (
    echo ERROR: dist\Fetchwave.exe not found!
    echo.
    echo Please run: .\install.bat
    pause
    exit /b 1
)

echo Starting Fetchwave...
echo.

REM Run the app with error handling
start "" "dist\Fetchwave.exe"

if errorlevel 1 (
    echo.
    echo ERROR: Failed to start Fetchwave
    echo.
    echo If you see "FFmpeg not found" error:
    echo 1. Install FFmpeg: https://ffmpeg.org/download.html
    echo 2. Add it to PATH or run: ffmpeg -version
    echo.
    pause
)

endlocal
