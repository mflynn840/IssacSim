#!/usr/bin/env bash
#
# install.sh - One-time setup for NVIDIA Isaac Sim + Isaac Lab project
#
# This script:
#   1. Verifies Docker and NVIDIA Container Toolkit are installed
#   2. Creates required host-side directories and volumes
#   3. Pulls the Isaac Sim base image from NVIDIA NGC
#   4. Builds the project Docker image
#   5. Sets up the Python virtual environment for local development
#   6. Makes run.sh executable
#
# Usage:
#   ./install.sh
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
log_info()  { echo "[INFO]  $*"; }
log_warn()  { echo "[WARN]  $*" >&2; }
log_error() { echo "[ERROR] $*" >&2; }

# ---------------------------------------------------------------------------
# Prerequisite checks
# ---------------------------------------------------------------------------
log_info "Checking prerequisites..."

# Check Docker
if ! command -v docker &>/dev/null; then
    log_error "Docker is not installed. Please install Docker Engine first."
    log_error "See: https://docs.docker.com/engine/install/"
    exit 1
fi
log_info "Docker found: $(docker --version)"

# Check Docker Compose
if ! docker compose version &>/dev/null; then
    log_error "Docker Compose is not installed or not a Docker plugin."
    log_error "See: https://docs.docker.com/compose/install/"
    exit 1
fi
log_info "Docker Compose found: $(docker compose version | head -1)"

# Check NVIDIA Container Toolkit (nvidia-smi inside a container)
if ! docker run --rm --gpus all nvidia/cuda:12.2-base-ubuntu22.04 nvidia-smi &>/dev/null; then
    log_warn "NVIDIA Container Toolkit may not be configured correctly."
    log_warn "GPU acceleration will not work until it is fixed."
    log_warn "See: https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html"
else
    log_info "NVIDIA Container Toolkit is working (GPU passthrough confirmed)."
fi

# Check for NVIDIA GPU
if ! nvidia-smi &>/dev/null; then
    log_warn "nvidia-smi not found on host. Ensure NVIDIA drivers are installed."
else
    log_info "NVIDIA GPU detected on host:"
    nvidia-smi --query-gpu=name,driver_version --format=csv,noheader | head -1
fi

# ---------------------------------------------------------------------------
# Environment file
# ---------------------------------------------------------------------------
log_info "Setting up environment configuration..."
if [ ! -f .env.base ]; then
    cat > .env.base <<'EOF'
###
# NVIDIA Isaac Sim + Isaac Lab - Environment Configuration
###

ACCEPT_EULA=Y
PRIVACY_CONSENT=Y

ISAACSIM_BASE_IMAGE=nvcr.io/nvidia/isaac-sim
ISAACSIM_VERSION=6.2.0

DOCKER_ISAACSIM_ROOT_PATH=/isaac-sim
DOCKER_ISAACLAB_PATH=/workspace/isaaclab
DOCKER_USER_HOME=/root
DOCKER_NAME_SUFFIX=""

DISPLAY=${DISPLAY:-}
ISAACSIM_LIVESTREAM_PORT=${ISAACSIM_LIVESTREAM_PORT:-8211}

ROS2_ENABLED=${ROS2_ENABLED:-true}
ROS2_DISTRO=${ROS2_DISTRO:-humble}
EOF
    log_info "Created .env.base"
else
    log_info ".env.base already exists, skipping."
fi

# ---------------------------------------------------------------------------
# Host-side directories
# ---------------------------------------------------------------------------
log_info "Creating host-side directories..."
mkdir -p "${SCRIPT_DIR}/src/isaac_sim/tasks"
mkdir -p "${SCRIPT_DIR}/src/isaac_sim/sensors"
mkdir -p "${SCRIPT_DIR}/tests"
mkdir -p "${SCRIPT_DIR}/logs"
mkdir -p "${SCRIPT_DIR}/data_storage"
touch "${SCRIPT_DIR}/.isaac-sim-docker-history"
log_info "Host directories created."

# ---------------------------------------------------------------------------
# Pull Isaac Sim base image
# ---------------------------------------------------------------------------
log_info "Pulling Isaac Sim base image (this may take a while)..."
IMAGE="${ISAACSIM_BASE_IMAGE:-nvcr.io/nvidia/isaac-sim}:${ISAACSIM_VERSION:-6.2.0}"
docker pull "${IMAGE}"
log_info "Isaac Sim base image pulled: ${IMAGE}"

# ---------------------------------------------------------------------------
# Build project Docker image
# ---------------------------------------------------------------------------
log_info "Building project Docker image..."
docker compose build isaac-sim-lab
log_info "Project Docker image built successfully."

# ---------------------------------------------------------------------------
# Python virtual environment for local development (outside container)
# ---------------------------------------------------------------------------
log_info "Setting up local Python virtual environment..."
if ! command -v uv &>/dev/null; then
    if ! command -v curl &>/dev/null; then
        log_error "curl is required to install uv. Install curl and rerun ./install.sh."
        exit 1
    fi
    log_info "uv not found; installing uv with the official installer..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="${HOME}/.local/bin:${PATH}"
if ! command -v uv &>/dev/null; then
    log_error "uv installation did not provide an executable on PATH."
    exit 1
fi
log_info "uv found: $(uv --version)"

uv venv --python python3 "${SCRIPT_DIR}/.venv"
uv pip install --python "${SCRIPT_DIR}/.venv/bin/python" -r "${SCRIPT_DIR}/requirements.txt"
log_info "Python dependencies installed in .venv"

# ---------------------------------------------------------------------------
# Make scripts executable
# ---------------------------------------------------------------------------
chmod +x "${SCRIPT_DIR}/run.sh"
chmod +x "${SCRIPT_DIR}/install.sh"

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
log_info "Installation complete!"
log_info ""
log_info "Next steps:"
log_info "  1. Review and adjust .env.base if needed"
log_info "  2. Run: ./run.sh          # Launch Isaac Sim container"
log_info "  3. Run: ./run.sh test     # Run unit tests inside container"
log_info "  4. Run: .venv/bin/pytest tests/ -v"
