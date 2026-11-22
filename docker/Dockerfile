# NVIDIA Isaac Sim + Isaac Lab Dockerfile
# Builds on top of the official Isaac Sim NGC image and adds
# Isaac Lab, Python test tooling, and project source code.
#
# Build args:
#   ISAACSIM_BASE_IMAGE_ARG  - Base Isaac Sim image (default: nvcr.io/nvidia/isaac-sim)
#   ISAACSIM_VERSION_ARG     - Isaac Sim version (default: 6.2.0)
#   ISAACSIM_ROOT_PATH_ARG   - Isaac Sim root path in container
#   ISAACLAB_PATH_ARG        - Isaac Lab project path in container
#   DOCKER_USER_HOME_ARG     - User home directory in container

ARG ISAACSIM_BASE_IMAGE_ARG=nvcr.io/nvidia/isaac-sim
ARG ISAACSIM_VERSION_ARG=6.2.0
ARG ISAACSIM_ROOT_PATH_ARG=/isaac-sim
ARG ISAACLAB_PATH_ARG=/workspace/isaaclab
ARG DOCKER_USER_HOME_ARG=/root

FROM ${ISAACSIM_BASE_IMAGE_ARG}:${ISAACSIM_VERSION_ARG} AS base

# Keep uv pinned so image builds use a predictable package manager version.
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /uvx /bin/

# Build args declared before FROM are only available to the FROM instruction.
ARG ISAACSIM_ROOT_PATH_ARG=/isaac-sim
ARG ISAACLAB_PATH_ARG=/workspace/isaaclab
ARG DOCKER_USER_HOME_ARG=/root

# Set build-time environment variables
ENV ISAACSIM_ROOT_PATH=${ISAACSIM_ROOT_PATH_ARG} \
    ISAACLAB_PATH=${ISAACLAB_PATH_ARG} \
    DOCKER_USER_HOME=${DOCKER_USER_HOME_ARG} \
    ACCEPT_EULA=Y \
    PRIVACY_CONSENT=Y \
    DEBIAN_FRONTEND=noninteractive

# Install system dependencies needed for Isaac Lab and Python testing
# The Isaac Sim image defaults to an unprivileged user; apt needs root access.
USER root
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    wget \
    curl \
    ca-certificates \
    xvfb \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Keep Python dependencies in an isolated environment instead of modifying the
# Isaac Sim image's externally managed system Python.
RUN uv venv --python python3 /opt/venv
ENV PATH="/opt/venv/bin:${PATH}"

# Create project directories
RUN mkdir -p ${ISAACLAB_PATH}/src/isaac_sim/tasks \
              ${ISAACLAB_PATH}/src/isaac_sim/sensors \
              ${ISAACLAB_PATH}/tests \
              ${ISAACLAB_PATH}/logs \
              ${ISAACLAB_PATH}/data_storage

# Set working directory
WORKDIR ${ISAACLAB_PATH}

# Copy project source code into the container (overridden by bind mounts at runtime)
COPY src/ ${ISAACLAB_PATH}/src/
COPY tests/ ${ISAACLAB_PATH}/tests/
COPY requirements.txt ${ISAACLAB_PATH}/requirements.txt

# Install Python dependencies from requirements.txt if present
RUN if [ -f ${ISAACLAB_PATH}/requirements.txt ]; then \
        uv pip install --python /opt/venv/bin/python --no-cache -r ${ISAACLAB_PATH}/requirements.txt; \
    fi

# Default command: keep container alive for interactive use
CMD ["bash"]
