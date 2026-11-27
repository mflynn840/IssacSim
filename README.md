---
noteId: "0ff8e520e60911f18a3625635c40449a"
tags: []

---

# NVIDIA Isaac Sim + Isaac Lab

Production-ready project for AI robotics with NVIDIA Isaac Sim and Isaac Lab.
Physically simulated robot arms, mobile robots, and manipulators with GPU-accelerated
physics, RTX sensor simulation, ROS 2 integration, and reinforcement learning
workflows through Isaac Lab.

## Features

- **Physically simulated robots**: robot arms, mobile robots, and manipulators
- **GPU-accelerated physics**: PhysX with RTX rendering
- **Sensors**: cameras, depth, LiDAR, and synthetic data generation
- **ROS 2 integration**: ready for ROS 2 Humble workflows
- **Reinforcement learning**: Isaac Lab integration for RL and imitation learning
- **Docker Compose**: containerized deployment with NVIDIA GPU support
- **Unit tests**: pytest-based test suite (runs without Isaac Sim installed)

## Project Structure

```
IssacSim/
├── .env.base                 # Environment configuration
├── .gitignore                # Git ignore rules
├── docker-compose.yml        # Docker Compose service definitions
├── install.sh                # One-time setup script
├── run.sh                    # Launch / test runner script
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── docker/
│   └── Dockerfile            # Container image definition
├── src/isaac_sim/
│   ├── __init__.py           # Package init
│   ├── launcher.py           # Isaac Sim application launcher
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── navigation.py     # Robot navigation task
│   │   ├── grasping.py       # Object grasping task
│   │   ├── obstacle_avoidance.py  # Reactive obstacle avoidance
│   │   └── manipulation.py   # Object manipulation task
│   └── sensors/
│       ├── __init__.py
│       ├── camera.py         # RGB camera sensor
│       ├── depth.py          # Depth sensor
│       └── lidar.py          # LiDAR sensor
├── tests/
│   ├── __init__.py
│   ├── test_launcher.py      # Launcher tests
│   ├── test_tasks.py         # Task module tests
│   └── test_sensors.py       # Sensor tests
└── .github/workflows/
    └── ci.yml                # GitHub Actions CI pipeline
```

## Prerequisites

- NVIDIA GPU with RTX support
- Windows 11 with the Isaac Sim 6.2 workstation package for WSL2 use, or
- Native Ubuntu 22.04/24.04 with NVIDIA drivers, Docker Engine >= 26.0.0, Docker Compose >= 2.25.0, and NVIDIA Container Toolkit

## Quick Start

### 1. WSL2 on Windows

Install the Isaac Sim 6.2 Windows standalone package from NVIDIA and extract it to:

```text
%LOCALAPPDATA%\IsaacSim\6.2.0
```

Keep about 50 GB free while installing. The WSL launcher detects `python.bat` in that location and runs the demo in native Windows Isaac Sim, which uses the Windows NVIDIA Vulkan driver. To use another install location, set `ISAACSIM_WINDOWS_ROOT` to its Windows or WSL path.

### 2. Native Ubuntu with Docker

```bash
cd /home/michael/AI/IssacSim
chmod +x install.sh run.sh
./install.sh
```

This setup builds the Isaac Sim container and local test environment. The Isaac Sim container is supported on native Linux; WSL2 Docker GPU passthrough does not provide the Vulkan driver needed by Isaac Sim's RTX renderer.

### 3. Launch Isaac Sim

```bash
# Start the target-and-hole demo in Isaac Sim
./run.sh

# Explicitly launch the original roaming rover scene
./run.sh demo

# Launch the target-and-hole demo
./run.sh demo2

# Start only the container in detached mode
./run.sh up

# Stop the container
./run.sh down
```

Once inside the container, you can run Isaac Sim directly:

```bash
# Inside the container
./isaac-sim.sh --help
```

### 4. Run a rover demo

```bash
# Default: the rover searches for a bright object and pushes it into a hole
./run.sh

# Same scene by name; run until the simulator window is closed or Ctrl+C
./run.sh demo2

# Run the target-and-hole scene for a fixed duration
./run.sh demo2 30

# Keep the original roaming rover scene
./run.sh demo
```

The default `./run.sh` opens a small rover that searches for an orange target, lines up behind it, and nudges it into a glowing hole. It celebrates by wandering off while the next target appears. The rover's intentionally wobbly behavior is scripted, not a trained RL model. The demo stays open until you close the simulator window or press Ctrl+C. Use `./run.sh demo` for the original roaming rover scene. WSL2 launches the native Windows workstation package; native Linux uses Docker and the local X11 display.

For remote or headless hosts, use livestreaming:

```bash
# Start Isaac Sim headless with livestreaming on port 8211
./run.sh headless

# Then open http://localhost:8211 in your browser
```

### 4. Stop the container

```bash
./run.sh down
```

### 4. Run unit tests

```bash
# Inside the container
./run.sh test

# Locally
.venv/bin/pytest tests/ -v
```

### 5. Headless mode (for remote / CI)

```bash
./run.sh headless
```

This launches Isaac Sim in headless mode with livestreaming on port 8211.

## Environment Variables

Edit `.env.base` to customize:

| Variable | Default | Description |
|----------|---------|-------------|
| `ACCEPT_EULA` | `Y` | Accept NVIDIA Omniverse EULA |
| `PRIVACY_CONSENT` | `Y` | Privacy consent |
| `ISAACSIM_VERSION` | `6.2.0` | Isaac Sim version |
| `DISPLAY` | `` | X11 display (for GUI mode) |
| `ISAACSIM_LIVESTREAM_PORT` | `8211` | Livestream port (headless) |
| `ROS2_ENABLED` | `true` | Enable ROS 2 support |
| `ROS2_DISTRO` | `humble` | ROS 2 distribution |

## Supported Tasks

### Navigation
Move a robot to a target goal position with optional obstacle avoidance.

```python
from isaac_sim.tasks.navigation import NavigationTask, NavigationConfig

task = NavigationTask(
    config=NavigationConfig(
        goal_position=(5.0, 5.0, 0.0),
        goal_tolerance=0.3,
        obstacle_avoidance_enabled=True,
    )
)
task.start()
result = task.step(current_position=(0.0, 0.0, 0.0))
```

### Grasping
Pick up an object with a manipulator arm.

```python
from isaac_sim.tasks.grasping import GraspingTask, GraspingConfig

task = GraspingTask(
    config=GraspingConfig(
        approach_distance=0.1,
        lift_height=0.2,
    )
)
task.start()
result = task.step(
    end_effector_position=(0.0, 0.0, 0.1),
    object_position=(0.0, 0.0, 0.0),
    gripper_state=True,
)
```

### Obstacle Avoidance
Reactive navigation around obstacles.

```python
from isaac_sim.tasks.obstacle_avoidance import ObstacleAvoidanceTask

task = ObstacleAvoidanceTask()
task.start()
result = task.step(
    robot_position=(0.0, 0.0, 0.0),
    obstacle_positions=[(1.0, 0.0, 0.0)],
)
```

### Manipulation
Pick and place objects at target positions.

```python
from isaac_sim.tasks.manipulation import ManipulationTask

task = ManipulationTask()
task.start()
result = task.step(
    end_effector_position=(0.0, 0.0, 0.0),
    object_position=(0.0, 0.0, 0.0),
    gripper_closed=True,
)
```

### Sensors

```python
from isaac_sim.sensors.camera import CameraSensor, CameraConfig
from isaac_sim.sensors.depth import DepthSensor
from isaac_sim.sensors.lidar import LidarSensor

camera = CameraSensor(CameraConfig(resolution=(640, 480)))
depth = DepthSensor()
lidar = LidarSensor()
```

## CI Pipeline

GitHub Actions runs unit tests on every push and pull request.
See `.github/workflows/ci.yml`.

## License

This project is provided as-is for use with NVIDIA Isaac Sim.
Isaac Sim is subject to the [NVIDIA Software License Agreement](https://www.nvidia.com/en-us/agreements/license/).
