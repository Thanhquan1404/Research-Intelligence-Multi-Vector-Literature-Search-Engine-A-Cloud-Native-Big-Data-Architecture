@echo off
setlocal enabledelayedexpansion

:: ==============================================================================
:: arXiv Pipeline & SPECTER2 Inference Node Windows Setup Script (.cmd)
:: ==============================================================================
:: Purpose: Initialize Python venv, install model/pipeline dependencies,
::          create runtime directories, and copy .env template in ONE command.
::
:: NOTE: Docker container creation is intentionally skipped (user-configured).
:: ==============================================================================

echo ==============================================================================
echo [SETUP] Initializing arXiv Pipeline Environment on Windows
echo ==============================================================================

:: Resolve project root directory (one level up from setup/)
set "SETUP_DIR=%~dp0"
for %%I in ("%SETUP_DIR%..") do set "PROJECT_ROOT=%%~fI"
cd /d "%PROJECT_ROOT%"

echo [INFO] Project root: %PROJECT_ROOT%

:: 1. Detect Python Executable
set "PYTHON_EXE="
where py.exe >nul 2>&1
if %ERRORLEVEL% equ 0 (
    set "PYTHON_EXE=py -3"
) else (
    where python.exe >nul 2>&1
    if %ERRORLEVEL% equ 0 (
        set "PYTHON_EXE=python"
    )
)

if "%PYTHON_EXE%"=="" (
    echo [ERROR] Python 3 was not found in PATH!
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    exit /b 1
)

echo [INFO] Using Python: %PYTHON_EXE%
%PYTHON_EXE% --version

:: 2. Initialize Virtual Environment (.venv)
if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating Python virtual environment in .venv...
    %PYTHON_EXE% -m venv .venv
    if %ERRORLEVEL% neq 0 (
        echo [ERROR] Failed to create virtual environment!
        exit /b 1
    )
    echo [OK] Virtual environment created.
) else (
    echo [INFO] Virtual environment .venv already exists.
)

:: Activate Virtual Environment
set "VENV_PYTHON=%PROJECT_ROOT%\.venv\Scripts\python.exe"
set "VENV_PIP=%PROJECT_ROOT%\.venv\Scripts\pip.exe"

echo [INFO] Upgrading pip, setuptools, and wheel...
"%VENV_PYTHON%" -m pip install --upgrade pip setuptools wheel --quiet

:: 3. Install Dependencies
echo [INFO] Installing SPECTER2 model dependencies for Windows inference host...
if exist "setup\requirements_inference_host.txt" (
    "%VENV_PIP%" install -r setup\requirements_inference_host.txt
    if %ERRORLEVEL% neq 0 (
        echo [WARNING] Some inference dependencies failed to install. Continuing with base requirements...
    )
)

echo [INFO] Installing core pipeline requirements...
if exist "requirements.txt" (
    "%VENV_PIP%" install -r requirements.txt
    if %ERRORLEVEL% neq 0 (
        echo [WARNING] Core requirements encountered issues. Please check output.
    )
)

:: 4. Initialize .env Configuration File
if not exist ".env" (
    if exist "env.template" (
        echo [INFO] Creating .env from env.template...
        copy "env.template" ".env" >nul
        echo [OK] .env created. Remember to fill in your Tailscale IPs and MinIO credentials.
    )
) else (
    echo [INFO] Existing .env file found. Preserving your configuration.
)

:: 5. Create Runtime Storage Directories
echo [INFO] Creating runtime data directories...
if not exist "data\health" mkdir "data\health"
if not exist "data\raw_responses" mkdir "data\raw_responses"
if not exist "data\arxiv_processing" mkdir "data\arxiv_processing"
if not exist "data\events" mkdir "data\events"
echo [OK] Storage directories verified.

:: 6. Docker Container Notice (Explicitly Skipped)
echo ------------------------------------------------------------------------------
echo [NOTICE] Docker container and image creation was SKIPPED by design.
echo          You can personally start Docker containers whenever needed.
echo ------------------------------------------------------------------------------

echo ==============================================================================
echo [SUCCESS] Windows Environment Initialization Complete!
echo ==============================================================================
echo Next steps:
echo   1. Activate environment:     .venv\Scripts\activate
echo   2. Run SPECTER2 UDP daemon:  python scripts\run_specter_daemon.py --port 9555
echo ==============================================================================

endlocal
exit /b 0
