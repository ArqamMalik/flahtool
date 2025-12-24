@REM @echo off
@REM setlocal enabledelayedexpansion

@REM REM ===============================================================
@REM REM   build.bat  Create ONE-FILE Windows EXE of ESPToolGUI
@REM REM ===============================================================

@REM set APP_NAME=ESP32-S3-Builder
@REM set ENTRYPOINT=esp_tool_gui.py
@REM set VENV_DIR=.venv

@REM echo.
@REM echo ===========================================================
@REM echo Building %APP_NAME% for Windows (one-file)
@REM echo ===========================================================
@REM echo.

@REM REM --------------------------------------------
@REM REM Check entrypoint
@REM REM --------------------------------------------
@REM if not exist "%ENTRYPOINT%" (
@REM     echo ERROR: %ENTRYPOINT% not found. Change ENTRYPOINT or run inside project folder.
@REM     pause
@REM     exit /b 1
@REM )

@REM REM --------------------------------------------
@REM REM Ensure Python exists
@REM REM --------------------------------------------
@REM where python >nul 2>nul
@REM if errorlevel 1 (
@REM     echo ERROR: python.exe not found in PATH.
@REM     pause
@REM     exit /b 1
@REM )

@REM REM --------------------------------------------
@REM REM Create venv if missing
@REM REM --------------------------------------------
@REM if not exist "%VENV_DIR%" (
@REM     echo Creating venv...
@REM     python -m venv "%VENV_DIR%"
@REM )

@REM call "%VENV_DIR%\Scripts\activate.bat"

@REM echo Updating pip...
@REM python -m pip install --upgrade pip wheel

@REM echo Installing build dependencies...
@REM python -m pip install pyinstaller requests pyserial esptool

@REM echo.
@REM echo Cleaning old build artifacts...
@REM echo.
@REM if exist build rd /s /q build
@REM if exist dist rd /s /q dist
@REM if exist __pycache__ rd /s /q __pycache__

@REM echo.
@REM echo Running PyInstaller...
@REM echo.

@REM pyinstaller ^
@REM     --name "%APP_NAME%" ^
@REM     --onefile ^
@REM     --noconsole ^
@REM     --clean ^
@REM     --hidden-import=serial.tools.list_ports ^
@REM     --collect-all esptool ^
@REM     "%ENTRYPOINT%"

@REM echo.
@REM echo ===========================================================
@REM echo ✅ Build complete!
@REM echo Output: dist\%APP_NAME%.exe
@REM echo ===========================================================
@REM echo.

@REM pause




@echo off
setlocal enabledelayedexpansion

REM ===============================================================
REM build.bat — Build ONE-FILE Windows EXE + portable zip:
REM   (app) + esp-idf/ + idf-tools/
REM
REM Usage:
REM   build.bat [ENTRYPOINT.py]
REM Example:
REM   build.bat flash.py
REM ===============================================================

set APP_NAME=ESP32-S3-Builder
set ENTRYPOINT=%~1
if "%ENTRYPOINT%"=="" set ENTRYPOINT=flash.py

set VENV_DIR=.venv

REM ESP-IDF pin
set IDF_VER=v5.5.1
set IDF_REPO=https://github.com/espressif/esp-idf.git
set IDF_CACHE_DIR=.build_cache\esp-idf-%IDF_VER%

echo.
echo ===========================================================
echo Building %APP_NAME% (one-file) + portable zip
echo ===========================================================
echo.

if not exist "%ENTRYPOINT%" (
    echo ERROR: %ENTRYPOINT% not found.
    pause
    exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: python.exe not found in PATH.
    pause
    exit /b 1
)

where git >nul 2>nul
if errorlevel 1 (
    echo ERROR: git.exe not found in PATH. Install Git first.
    pause
    exit /b 1
)

REM ----------------------------
REM Clone ESP-IDF (pinned) into cache
REM ----------------------------
if not exist ".build_cache" mkdir ".build_cache" >nul 2>nul

if not exist "%IDF_CACHE_DIR%\tools\idf.py" (
    echo Cloning ESP-IDF %IDF_VER% into %IDF_CACHE_DIR% ...
    if exist "%IDF_CACHE_DIR%" rd /s /q "%IDF_CACHE_DIR%"
    git clone -b %IDF_VER% --recursive %IDF_REPO% "%IDF_CACHE_DIR%"
    if errorlevel 1 (
        echo ERROR: git clone failed.
        pause
        exit /b 1
    )
) else (
    echo Using cached ESP-IDF: %IDF_CACHE_DIR%
)

REM ----------------------------
REM venv for PyInstaller only
REM ----------------------------
if not exist "%VENV_DIR%" (
    echo Creating venv...
    python -m venv "%VENV_DIR%"
)

call "%VENV_DIR%\Scripts\activate.bat"

echo Updating pip...
python -m pip install --upgrade pip wheel setuptools

echo Installing requirements...
python -m pip install -r requirements.txt

echo.
echo Cleaning old build artifacts...
if exist build rd /s /q build
if exist dist rd /s /q dist
if exist release rd /s /q release
if exist __pycache__ rd /s /q __pycache__

echo.
echo Running PyInstaller...
pyinstaller ^
    --name "%APP_NAME%" ^
    --onefile ^
    --noconsole ^
    --clean ^
    --hidden-import=serial.tools.list_ports ^
    --collect-all esptool ^
    --collect-all ttkbootstrap ^
    "%ENTRYPOINT%"

if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    pause
    exit /b 1
)

echo.
echo ✅ EXE built: dist\%APP_NAME%.exe

REM ----------------------------
REM Assemble portable release folder
REM ----------------------------
echo.
echo Packaging portable folder...
mkdir "release\%APP_NAME%" >nul 2>nul

copy "dist\%APP_NAME%.exe" "release\%APP_NAME%\" >nul
xcopy "%IDF_CACHE_DIR%" "release\%APP_NAME%\esp-idf" /E /I /H /Y >nul

REM Prepare idf-tools inside release bundle
set TOOLS_DIR=%CD%\release\%APP_NAME%\idf-tools
if exist "%TOOLS_DIR%" rd /s /q "%TOOLS_DIR%"
mkdir "%TOOLS_DIR%" >nul 2>nul

echo.
echo 🔧 Preparing idf-tools into: %TOOLS_DIR%
echo    (running ESP-IDF install.bat OUTSIDE venv)

cmd.exe /c ^
  "set VIRTUAL_ENV= & ^
   set PYTHONHOME= & ^
   set PYTHONPATH= & ^
   set PIP_REQUIRE_VIRTUALENV= & ^
   set IDF_TOOLS_PATH=%TOOLS_DIR% & ^
   set ESP_PYTHON=python & ^
   call release\%APP_NAME%\esp-idf\install.bat"

if errorlevel 1 (
    echo ERROR: ESP-IDF install.bat failed while preparing idf-tools.
    pause
    exit /b 1
)

echo ✅ idf-tools prepared.

REM Verify export.bat + idf.py
echo.
echo 🧪 Verifying export.bat + idf.py ...
cmd.exe /c ^
  "set VIRTUAL_ENV= & ^
   set PYTHONHOME= & ^
   set PYTHONPATH= & ^
   set PIP_REQUIRE_VIRTUALENV= & ^
   set IDF_TOOLS_PATH=%TOOLS_DIR% & ^
   set ESP_PYTHON=python & ^
   call release\%APP_NAME%\esp-idf\export.bat && ^
   idf.py --version"

if errorlevel 1 (
    echo ERROR: export.bat / idf.py verification failed.
    pause
    exit /b 1
)

echo ✅ export.bat verification passed.

powershell -NoProfile -Command ^
  "Compress-Archive -Path 'release\%APP_NAME%\*' -DestinationPath '%APP_NAME%-windows.zip' -Force"

echo.
echo ✅ Portable zip: %APP_NAME%-windows.zip
pause
