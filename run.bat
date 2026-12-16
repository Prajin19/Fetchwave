@echo off
REM Quick launcher for Fetchwave

if exist "dist\Fetchwave.exe" (
    start "" "dist\Fetchwave.exe"
) else (
    echo Executable not found. Running from Python source...
    python Fetchwave.py
)
