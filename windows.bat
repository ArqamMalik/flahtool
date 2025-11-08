@echo off
setlocal enabledelayedexpansion

REM ===============================================================
REM   build.bat  Create ONE-FILE Windows EXE of ESPToolGUI
REM ===============================================================

set APP_NAME=ESP32-S3-Builder
set ENTRYPOINT=esp_tool_gui.py
set VENV_DIR=.venv

echo.
echo ===========================================================
echo Building %APP_NAME% for Windows (one-file)
echo ===========================================================
echo.

REM --------------------------------------------
REM Check entrypoint
REM --------------------------------------------
if not exist "%ENTRYPOINT%" (
    echo ERROR: %ENTRYPOINT% not found. Change ENTRYPOINT or run inside project folder.
    pause
    exit /b 1
)

REM --------------------------------------------
REM Ensure Python exists
REM --------------------------------------------
where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: python.exe not found in PATH.
    pause
    exit /b 1
)

REM --------------------------------------------
REM Create venv if missing
REM --------------------------------------------
if not exist "%VENV_DIR%" (
    echo Creating venv...
    python -m venv "%VENV_DIR%"
)

call "%VENV_DIR%\Scripts\activate.bat"

echo Updating pip...
python -m pip install --upgrade pip wheel

echo Installing build dependencies...
python -m pip install pyinstaller requests pyserial esptool

echo.
echo Cleaning old build artifacts...
echo.
if exist build rd /s /q build
if exist dist rd /s /q dist
if exist __pycache__ rd /s /q __pycache__

echo.
echo Running PyInstaller...
echo.

pyinstaller ^
    --name "%APP_NAME%" ^
    --onefile ^
    --noconsole ^
    --clean ^
    --hidden-import=serial.tools.list_ports ^
    --collect-all esptool ^
    "%ENTRYPOINT%"

echo.
echo ===========================================================
echo ✅ Build complete!
echo Output: dist\%APP_NAME%.exe
echo ===========================================================
echo.

pause
