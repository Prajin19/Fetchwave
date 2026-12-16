@echo off
REM Alternative: Fetchwave NSIS Installer Builder
REM Use this if you prefer NSIS over WiX

echo ================================
echo   Fetchwave - NSIS Builder
echo ================================
echo.

REM Check if NSIS is installed
where makensis.exe >nul 2>&1
if errorlevel 1 (
    echo ERROR: NSIS not found!
    echo.
    echo NSIS is required to build the installer.
    echo.
    echo Download and install from:
    echo https://nsis.sourceforge.io/Download
    echo.
    echo After installation:
    echo 1. Make sure NSIS bin folder is in your PATH
    echo 2. Run this script again
    echo.
    pause
    exit /b 1
)

REM Check if dist/Fetchwave.exe exists
if not exist "dist\Fetchwave.exe" (
    echo ERROR: dist\Fetchwave.exe not found!
    echo.
    echo Please run install.bat first to build the executable:
    echo   install.bat
    echo.
    pause
    exit /b 1
)

echo Building NSIS installer...
makensis.exe /V4 Fetchwave.nsi
if errorlevel 1 (
    echo ERROR: NSIS build failed
    pause
    exit /b 1
)

if exist "dist\FetchwaveSetup.exe" (
    echo.
    echo ================================
    echo SUCCESS! Installer Created:
    echo.
    echo Location: dist\FetchwaveSetup.exe
    echo ================================
) else (
    echo ERROR: Installer creation failed
)

echo.
pause
