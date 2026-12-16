@echo off
REM Alternative: YouDube NSIS Installer Builder
REM Use this if you prefer NSIS over WiX

echo ================================
echo   YouDube - NSIS Builder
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

REM Check if dist/YouDube.exe exists
if not exist "dist\YouDube.exe" (
    echo ERROR: dist\YouDube.exe not found!
    echo.
    echo Please run install.bat first to build the executable:
    echo   install.bat
    echo.
    pause
    exit /b 1
)

echo Building NSIS installer...
makensis.exe /V4 YouDube.nsi
if errorlevel 1 (
    echo ERROR: NSIS build failed
    pause
    exit /b 1
)

if exist "dist\YouDubeSetup.exe" (
    echo.
    echo ================================
    echo SUCCESS! Installer Created:
    echo.
    echo Location: dist\YouDubeSetup.exe
    echo ================================
) else (
    echo ERROR: Installer creation failed
)

echo.
pause
