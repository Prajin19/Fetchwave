@echo off
REM QuickStart Installation Guide for Fetchwave
REM This guide shows you how to install and create installers

color 0A
title Fetchwave - Installation Guide

:menu
cls
echo.
echo =====================================
echo       Fetchwave - Installation Menu
echo =====================================
echo.
echo 1. Install Dependencies ^& Build Executable
echo 2. Create MSI Installer (WiX Toolset)
echo 3. Create NSIS Installer (Alternative)
echo 4. Launch Fetchwave
echo 5. Open Project Folder
echo 6. View Requirements
echo 0. Exit
echo.
set /p choice="Choose an option (0-6): "

if "%choice%"=="1" (
    echo.
    echo Starting installation...
    call install.bat
    goto menu
) else if "%choice%"=="2" (
    echo.
    echo Building MSI installer...
    call build_msi.bat
    goto menu
) else if "%choice%"=="3" (
    echo.
    echo Building NSIS installer...
    call build_msi_nsis.bat
    goto menu
) else if "%choice%"=="4" (
    echo.
    echo Launching Fetchwave...
    call run.bat
    goto menu
) else if "%choice%"=="5" (
    echo.
    start .
    timeout /t 2
    goto menu
) else if "%choice%"=="6" (
    cls
    echo.
    echo =====================================
    echo          Requirements
    echo =====================================
    echo.
    echo PYTHON PACKAGES (Auto-installed):
    type requirements.txt
    echo.
    echo SYSTEM REQUIREMENTS:
    echo - FFmpeg: Required for MP3 conversion
    echo   Download: https://ffmpeg.org/download.html
    echo.
    echo - For MSI Installer: WiX Toolset
    echo   Download: https://wixtoolset.org/releases/
    echo.
    echo - For NSIS Installer: NSIS
    echo   Download: https://nsis.sourceforge.io/Download
    echo.
    pause
    goto menu
) else if "%choice%"=="0" (
    exit /b 0
) else (
    echo Invalid choice. Please try again.
    timeout /t 2
    goto menu
)
