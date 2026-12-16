@echo off
REM Fetchwave MSI Installer Builder

echo ================================
echo   Fetchwave - MSI Builder
echo ================================
echo.

REM Check if WiX Toolset is installed
where candle.exe >nul 2>&1
if errorlevel 1 (
    echo ERROR: WiX Toolset not found!
    echo.
    echo WiX Toolset is required to build the MSI installer.
    echo.
    echo Download and install from:
    echo https://wixtoolset.org/releases/
    echo.
    echo After installation:
    echo 1. Make sure WiX bin folder is in your PATH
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

echo [1/3] Compiling WiX source file...
candle.exe -out obj\ Fetchwave.wxs
if errorlevel 1 (
    echo ERROR: WiX compilation failed
    pause
    exit /b 1
)
echo.

echo [2/3] Linking MSI package...
light.exe -out dist\Fetchwave.msi obj\Fetchwave.wixobj -ext WixUIExtension
if errorlevel 1 (
    echo ERROR: WiX linking failed
    pause
    exit /b 1
)
echo.

echo [3/3] Cleanup temporary files...
if exist obj (
    rmdir /s /q obj
)
echo.

if exist "dist\Fetchwave.msi" (
    echo ================================
    echo SUCCESS! MSI Created:
    echo.
    echo Location: dist\Fetchwave.msi
    echo.
    echo To install on your machine:
    echo   1. Double-click dist\Fetchwave.msi
    echo   2. Follow the installer wizard
    echo.
    echo To distribute:
    echo   - Share dist\Fetchwave.msi with others
    echo   - Users can install by double-clicking
    echo ================================
) else (
    echo ERROR: MSI creation failed
)

echo.
pause
