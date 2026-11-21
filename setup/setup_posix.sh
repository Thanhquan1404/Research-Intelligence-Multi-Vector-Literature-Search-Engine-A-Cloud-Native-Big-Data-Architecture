#!/usr/bin/env bash
# ==============================================================================
# arXiv Pipeline & Model Setup Script (macOS / Linux)
# ==============================================================================
# Purpose: Initialize Python venv, install dependencies, create runtime
#          directories, and configure .env in ONE command.
#
# NOTE: Docker container creation is intentionally skipped (user-configured).
# ==============================================================================

set -euo pipefail

SETUP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SETUP_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

echo "=============================================================================="
echo "[SETUP] Initializing arXiv Pipeline Environment on POSIX (macOS / Linux)"
echo "=============================================================================="
echo "[INFO] Project root: ${PROJECT_ROOT}"

# 1. Detect Python 3.10+
PYTHON_BIN=""
for cmd in python3.11 python3.12 python3.10 python3 python; do
    if command -v "${cmd}" >/dev/null 2>&1; then
        PYTHON_BIN="$(command -v "${cmd}")"
        break
    fi
done

if [[ -z "${PYTHON_BIN}" ]]; then
    echo "[ERROR] Python 3 was not found on your system PATH!"
    echo "Please install Python 3.10 or higher."
    exit 1
fi

echo "[INFO] Using Python binary: ${PYTHON_BIN}"
"${PYTHON_BIN}" --version

# 2. Virtual Environment Setup
VENV_DIR="${PROJECT_ROOT}/.venv"
VENV_PYTHON="${VENV_DIR}/bin/python"
VENV_PIP="${VENV_DIR}/bin/pip"

if [[ ! -f "${VENV_PYTHON}" ]]; then
    echo "[INFO] Creating virtual environment at .venv..."
    "${PYTHON_BIN}" -m venv "${VENV_DIR}"
    echo "[OK] Virtual environment created."
else
    echo "[INFO] Virtual environment .venv already exists."
fi

# 3. Upgrade pip
echo "[INFO] Upgrading pip, setuptools, and wheel..."
"${VENV_PYTHON}" -m pip install --upgrade pip setuptools wheel --quiet

# 4. Install Dependencies
if [[ -f "setup/requirements_inference_host.txt" ]]; then
    echo "[INFO] Installing model inference requirements (PyTorch, Transformers, Adapters)..."
    "${VENV_PIP}" install -r setup/requirements_inference_host.txt || true
fi

if [[ -f "requirements.txt" ]]; then
    echo "[INFO] Installing core pipeline requirements..."
    "${VENV_PIP}" install -r requirements.txt
fi

# 5. Initialize .env File
if [[ ! -f ".env" ]]; then
    if [[ -f "env.template" ]]; then
        echo "[INFO] Creating .env from env.template..."
        cp env.template .env
        echo "[OK] .env created. Remember to edit your Tailscale and MinIO credentials."
    fi
else
    echo "[INFO] Existing .env file found. Preserving current settings."
fi

# 6. Create Runtime Storage Directories
echo "[INFO] Creating runtime data directories..."
mkdir -p data/health data/raw_responses data/arxiv_processing data/events
echo "[OK] Storage directories verified."

# 7. Docker Notice (Explicitly Skipped)
echo "------------------------------------------------------------------------------"
echo "[NOTICE] Docker container and image creation was SKIPPED by design."
echo "         You can personally choose to run Docker services whenever required."
echo "------------------------------------------------------------------------------"

echo "=============================================================================="
echo "[SUCCESS] POSIX Environment Initialization Complete!"
echo "=============================================================================="
echo "Next steps:"
echo "  1. Activate virtual environment:  source .venv/bin/activate"
echo "  2. Run pipeline:                  python scripts/run_pipeline.py"
echo "  3. Run SPECTER2 daemon:           python scripts/run_specter_daemon.py"
echo "=============================================================================="
