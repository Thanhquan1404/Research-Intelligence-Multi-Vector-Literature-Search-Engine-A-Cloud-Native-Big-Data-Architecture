<#
.SYNOPSIS
    One-command environment setup for Windows machines hosting SPECTER2 model inference.

.DESCRIPTION
    Initializes a Python virtual environment (.venv), installs PyTorch and transformers
    for SPECTER2 embedding inference, creates local data directories, and sets up .env.
    Does NOT automatically create or run Docker containers.

.EXAMPLE
    .\setup\setup_windows.ps1
#>

[CmdletBinding()]
param(
    [switch]$InferenceOnly = $false,
    [switch]$SkipPipUpgrade = $false
)

$ErrorActionPreference = "Stop"

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host " [SETUP] Initializing arXiv Pipeline Environment on Windows (PowerShell)" -ForegroundColor Cyan
Write-Host "==============================================================================" -ForegroundColor Cyan

# 1. Resolve Project Root Directory
$SetupDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $SetupDir
Set-Location -Path $ProjectRoot
Write-Host "[INFO] Project Root: $ProjectRoot" -ForegroundColor DarkGray

# 2. Detect Python 3.10+
$PythonCmd = $null
if (Get-Command "py" -ErrorAction SilentlyContinue) {
    $PythonCmd = "py -3"
} elseif (Get-Command "python" -ErrorAction SilentlyContinue) {
    $PythonCmd = "python"
} elseif (Get-Command "python3" -ErrorAction SilentlyContinue) {
    $PythonCmd = "python3"
}

if (-not $PythonCmd) {
    Write-Host "[ERROR] Python was not found in your PATH!" -ForegroundColor Red
    Write-Host "Please install Python 3.10+ from https://www.python.org/downloads/ (check 'Add to PATH')." -ForegroundColor Yellow
    exit 1
}

$PyVersion = & ($PythonCmd.Split()[0]) ($PythonCmd.Split()[1..($PythonCmd.Split().Length - 1)]) --version 2>&1
Write-Host "[INFO] Detected Python: $PyVersion" -ForegroundColor Green

# 3. Detect NVIDIA GPU (CUDA Check)
if (Get-Command "nvidia-smi" -ErrorAction SilentlyContinue) {
    Write-Host "[INFO] NVIDIA GPU detected via nvidia-smi. PyTorch will leverage CUDA acceleration." -ForegroundColor Green
} else {
    Write-Host "[INFO] No NVIDIA GPU detected via nvidia-smi. PyTorch will utilize CPU inference." -ForegroundColor Yellow
}

# 4. Initialize Virtual Environment (.venv)
$VenvDir = Join-Path $ProjectRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "[INFO] Creating virtual environment at .venv..." -ForegroundColor Cyan
    & ($PythonCmd.Split()[0]) ($PythonCmd.Split()[1..($PythonCmd.Split().Length - 1)]) -m venv $VenvDir
    Write-Host "[OK] Virtual environment created." -ForegroundColor Green
} else {
    Write-Host "[INFO] Existing virtual environment found at .venv." -ForegroundColor DarkGray
}

# 5. Upgrade pip
if (-not $SkipPipUpgrade) {
    Write-Host "[INFO] Upgrading pip, setuptools, and wheel..." -ForegroundColor DarkGray
    & $VenvPython -m pip install --upgrade pip setuptools wheel --quiet
}

# 6. Install Dependencies
$InferenceReq = Join-Path $SetupDir "requirements_inference_host.txt"
$CoreReq = Join-Path $ProjectRoot "requirements.txt"

if (Test-Path $InferenceReq) {
    Write-Host "[INFO] Installing SPECTER2 model dependencies (PyTorch, Transformers, Adapters)..." -ForegroundColor Cyan
    & $VenvPip install -r $InferenceReq
}

if (-not $InferenceOnly -and (Test-Path $CoreReq)) {
    Write-Host "[INFO] Installing core pipeline requirements..." -ForegroundColor Cyan
    & $VenvPip install -r $CoreReq
}

# 7. Initialize .env File
$EnvFile = Join-Path $ProjectRoot ".env"
$EnvTemplate = Join-Path $ProjectRoot "env.template"

if (-not (Test-Path $EnvFile)) {
    if (Test-Path $EnvTemplate) {
        Copy-Item -Path $EnvTemplate -Destination $EnvFile
        Write-Host "[OK] Created .env from env.template. Please fill in your Tailscale and MinIO credentials." -ForegroundColor Yellow
    }
} else {
    Write-Host "[INFO] Existing .env file found. Preserving current settings." -ForegroundColor DarkGray
}

# 8. Create Runtime Storage Directories
$StorageDirs = @(
    "data\health",
    "data\raw_responses",
    "data\arxiv_processing",
    "data\events"
)
foreach ($dir in $StorageDirs) {
    $fullPath = Join-Path $ProjectRoot $dir
    if (-not (Test-Path $fullPath)) {
        New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
    }
}
Write-Host "[OK] Storage directories verified." -ForegroundColor Green

# 9. Docker Container Notice (Explicitly Skipped)
Write-Host "------------------------------------------------------------------------------" -ForegroundColor DarkGray
Write-Host "[NOTICE] Docker container and image creation was SKIPPED by design." -ForegroundColor Magenta
Write-Host "         You can personally choose to run Docker services whenever required." -ForegroundColor Magenta
Write-Host "------------------------------------------------------------------------------" -ForegroundColor DarkGray

# 10. Summary & Next Steps
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host " [SUCCESS] Windows Environment Initialization Complete!" -ForegroundColor Green
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Activate virtual environment:  .venv\Scripts\Activate.ps1" -ForegroundColor Yellow
Write-Host "  2. Start SPECTER2 UDP daemon:     python scripts\run_specter_daemon.py --port 9555" -ForegroundColor Yellow
Write-Host "==============================================================================" -ForegroundColor Green
