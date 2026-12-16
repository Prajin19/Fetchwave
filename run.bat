@echo off
REM Quick launcher for YouDube

if exist "dist\YouDube.exe" (
    start "" "dist\YouDube.exe"
) else (
    echo Executable not found. Running from Python source...
    python YouDube.py
)
