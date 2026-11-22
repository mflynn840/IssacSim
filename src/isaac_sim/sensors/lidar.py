"""
LiDAR sensor interface for Isaac Sim.

Wraps an Isaac Sim LiDAR prim and provides methods to capture point clouds
and scan data.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional, Any

logger = logging.getLogger("isaac_sim.sensors.lidar")


@dataclass
class LidarConfig:
    """Configuration for a LiDAR sensor."""

    prim_path: str = "/World/Lidar"
    horizontal_fov: float = 360.0
    vertical_fov: float = 30.0
    horizontal_resolution: float = 0.4
    vertical_resolution: float = 1.0
    min_range: float = 0.1
    max_range: float = 100.0
    rotation_rate: float = 10.0  # Hz


@dataclass
class LidarScan:
    """A single LiDAR scan."""

    points: Any  # numpy array of shape (N, 3)
    intensities: Any  # numpy array of shape (N,)
    timestamp: float
    frame_id: int


class LidarSensor:
    """
    LiDAR sensor wrapper for Isaac Sim.

    Provides methods to capture 3D LiDAR scans and access raw scan data.
    """

    def __init__(self, config: Optional[LidarConfig] = None) -> None:
        self.config = config or LidarConfig()
        self._lidar = None
        self._frame_id = 0
        self._is_initialized = False

        logger.info(
            "LidarSensor initialized: prim=%s, h_fov=%.1f, v_fov=%.1f, range=[%.2f, %.2f]",
            self.config.prim_path,
            self.config.horizontal_fov,
            self.config.vertical_fov,
            self.config.min_range,
            self.config.max_range,
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def initialize(self, stage: Any) -> None:
        """Initialize the LiDAR sensor from an Isaac Sim stage."""
        try:
            from omni.isaac.core.sensors.lidar import Lidar
        except ImportError:
            logger.warning(
                "omni.isaac.core.sensors.lidar not available. "
                "LidarSensor will operate in mock mode."
            )
            self._is_initialized = True
            return

        self._lidar = Lidar(
            prim_path=self.config.prim_path,
            horizontal_fov=self.config.horizontal_fov,
            vertical_fov=self.config.vertical_fov,
        )
        self._lidar.initialize(stage)
        self._is_initialized = True
        logger.info("LidarSensor initialized on stage.")

    def capture(self) -> Optional[LidarScan]:
        """
        Capture a single LiDAR scan.

        Returns
        -------
        LidarScan or None
            The captured scan, or None if not initialized.
        """
        if not self._is_initialized:
            logger.warning("LidarSensor not initialized. Call initialize() first.")
            return None

        if self._lidar is not None:
            point_cloud = self._lidar.get_point_cloud()  # type: ignore[attr-defined]
            intensities = self._lidar.get_intensities()  # type: ignore[attr-defined]
        else:
            import numpy as np

            # Generate mock point cloud in a circle around the sensor
            n_points = 1000
            angles = np.linspace(0, 2 * np.pi, n_points)
            radii = np.random.uniform(
                self.config.min_range, self.config.max_range, n_points
            )
            point_cloud = np.stack(
                [
                    radii * np.cos(angles),
                    radii * np.sin(angles),
                    np.zeros(n_points),
                ],
                axis=1,
            )
            intensities = np.ones(n_points, dtype=np.float32)

        scan = LidarScan(
            points=point_cloud,
            intensities=intensities,
            timestamp=self._frame_id / self.config.rotation_rate,
            frame_id=self._frame_id,
        )
        self._frame_id += 1
        return scan

    @property
    def is_initialized(self) -> bool:
        """Whether the LiDAR sensor has been initialized."""
        return self._is_initialized