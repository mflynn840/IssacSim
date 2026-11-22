#!/usr/bin/env bash
#
# run.sh - Launch NVIDIA Isaac Sim + Isaac Lab via Docker Compose
#
# Usage:
#   ./run.sh              # Start/reuse the container and open the spinning cube demo
#   ./run.sh up           # Start services in background without launching Isaac Sim
#   ./run.sh down         # Stop and remove containers
#   ./run.sh test         # Run unit tests inside the container
#   ./run.sh headless     # Launch Isaac Sim in headless mode (no GUI)
#   ./run.sh demo         # Run the spinning cube demo (inside container)
#   ./run.sh demo 30      # Run demo for 30 seconds
#
# Examples:
#   ./run.sh navigation
#   ./run.sh grasping
#   ./run.sh obstacle_avoidance
#   ./run.sh manipulation
#   ./run.sh demo
#   ./run.sh demo 20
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

COMPOSE_ARGS=()
GUI_XAUTHORITY="${XAUTHORITY:-${HOME}/.Xauthority}"
USE_WSLG=false

compose() {
    docker compose "${COMPOSE_ARGS[@]}" "$@"
}

usage() {
    echo "Usage: $0 [up|down|test|headless|demo [seconds]|<task_module>]"
    echo ""
    echo "Commands:"
    echo "  (no arg)    Start/reuse the container and open the spinning cube demo"
    echo "  up          Start the container in background without launching the simulator"
    echo "  down        Stop and remove containers, networks"
    echo "  test        Run unit tests inside the container"
    echo "  headless    Launch Isaac Sim in headless mode"
    echo "  demo [secs] Open the spinning cube demo; omit seconds to run until stopped"
    echo "  <task>      Run a specific task module (e.g. navigation, grasping)"
    echo ""
    echo "Environment variables (from .env.base):"
    echo "  ACCEPT_EULA, PRIVACY_CONSENT, DISPLAY, ISAACSIM_LIVESTREAM_PORT"
    exit 1
}

ensure_container_started() {
    log_info "Starting or reusing the Isaac Sim container..."
    compose up -d isaac-sim-lab
    if ! compose ps --status running -q isaac-sim-lab | grep -q .; then
        log_error "Isaac Sim container did not reach the running state."
        exit 1
    fi
}

# ---------------------------------------------------------------------------
# Ensure environment file exists
# ---------------------------------------------------------------------------
if [ ! -f .env.base ]; then
    log_error ".env.base not found. Run ./install.sh first."
    exit 1
fi

# Export variables from .env.base (simple parser, ignores comments and blank lines)
set -a
# shellcheck source=/dev/null
source .env.base
set +a

if { [ -n "${WSL_DISTRO_NAME:-}" ] || grep -qi microsoft /proc/sys/kernel/osrelease 2>/dev/null; } \
    && [ -d /mnt/wslg ]; then
    USE_WSLG=true
    if [ -n "${DISPLAY:-}" ]; then
        COMPOSE_ARGS=(-f docker-compose.yml -f docker-compose.wslg.yml)
    fi
elif [ -n "${DISPLAY:-}" ] && [ -r "${GUI_XAUTHORITY}" ] && [ -d /tmp/.X11-unix ]; then
    export XAUTHORITY="${GUI_XAUTHORITY}"
    COMPOSE_ARGS=(-f docker-compose.yml -f docker-compose.gui.yml)
fi

# ---------------------------------------------------------------------------
# Command dispatch
# ---------------------------------------------------------------------------
CMD="${1:-demo}"

case "${CMD}" in
    up|"")
        ensure_container_started
        log_info "Container is running. Attach with:"
        log_info "  docker exec -it isaac-sim-lab bash"
        ;;

    down)
        log_info "Stopping Isaac Sim + Isaac Lab container..."
        compose down
        log_info "Container stopped."
        ;;

    test)
        ensure_container_started
        log_info "Running unit tests inside container..."
        compose exec isaac-sim-lab \
            python -m pytest /workspace/isaaclab/tests -v --cov=src
        ;;

    headless)
        ensure_container_started
        log_info "Launching Isaac Sim in headless mode..."
        compose exec isaac-sim-lab \
            /isaac-sim/_isaac_sim/python.sh /isaac-sim/_isaac_sim/kit/ \
            --headless --livestream --livestream-port="${ISAACSIM_LIVESTREAM_PORT:-8211}"
        ;;

    demo)
        if [ -z "${DISPLAY:-}" ]; then
            log_error "DISPLAY is not set. WSLg or a local X11 display is required for the GUI demo."
            log_error "On WSL2, enable WSLg; on remote/headless hosts, use ./run.sh headless."
            exit 1
        fi
        if [ "${USE_WSLG}" = true ]; then
            if [ ! -d /mnt/wslg ] || [ ! -d /tmp/.X11-unix ]; then
                log_error "WSLg was detected, but its X11 socket or /mnt/wslg mount is unavailable."
                exit 1
            fi
            COMPOSE_ARGS=(-f docker-compose.yml -f docker-compose.wslg.yml)
        else
            if [ ! -r "${GUI_XAUTHORITY}" ] || [ ! -d /tmp/.X11-unix ]; then
                log_error "X11 authorization or socket is unavailable; Isaac Sim cannot open a local GUI."
                log_error "If you are on WSL2, make sure WSLg is enabled and /mnt/wslg exists."
                exit 1
            fi
            export XAUTHORITY="${GUI_XAUTHORITY}"
            COMPOSE_ARGS=(-f docker-compose.yml -f docker-compose.gui.yml)
        fi
        ensure_container_started
        DURATION="${2:-0}"
        log_info "Opening the spinning cube demo in Isaac Sim..."
        compose exec -e PYTHONPATH=/workspace/isaaclab/src isaac-sim-lab \
            /isaac-sim/_isaac_sim/python.sh -m isaac_sim.demo.spinning_cube "${DURATION}"
        ;;

    *)
        # Treat argument as a Python task module to run
        ensure_container_started
        log_info "Running task module: ${CMD}"
        compose exec isaac-sim-lab \
            python -m "isaac_sim.tasks.${CMD}"
        ;;
esac
