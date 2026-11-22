"""
Depth sensor interface for Isaac Sim.

Wraps an Isaac Sim depth camera prim and provides methods to capture
depth images and point clouds.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional, Tuple, Any

logger = logging.getLogger("isaac_sim.sensors.depth")


@dataclass
class DepthConfig:
    """Configuration for a depth sensor."""

    prim_path: str = "/World/DepthCamera"
    resolution: Tuple[int, int] = (640, 480)
    min_depth: float = 0.1
    max_depth: float = 100.0


@dataclass
class DepthFrame:
    """A single depth frame capture."""

    depth: Any  # numpy array of shape (H, W)
    timestamp: float
    frame_id: int


class DepthSensor:
    """
    Depth sensor wrapper for Isaac Sim.

    Provides methods to capture depth images and convert them to point clouds.
    """

    def __init__(self, config: Optional[DepthConfig] = None) -> None:
        self.config = config or DepthConfig()
        self._depth_camera = None
        self._frame_id = 0
        self._is_initialized = False

        logger.info(
            "DepthSensor initialized: prim=%s, resolution=%sx%s, range=[%.2f, %.2f]",
            self.config.prim_path,
            self.config.resolution[0],
            self.config.resolution[1],
            self.config.min_depth,
            self.config.max_depth,
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def initialize(self, stage: Any) -> None:
        """Initialize the depth sensor from an Isaac Sim stage."""
        try:
            from omni.isaac.core.sensors.camera import Camera
        except ImportError:
            logger.warning(
                "omni.isaac.core.sensors.camera not available. "
                "DepthSensor will operate in mock mode."
            )
            self._is_initialized = True
            return

        self._depth_camera = Camera(
            prim_path=self.config.prim_path,
            resolution=self.config.resolution,
        )
        self._depth_camera.initialize(stage)
        self._is_initialized = True
        logger.info("DepthSensor initialized on stage.")

    def capture(self) -> Optional[DepthFrame]:
        """
        Capture a single depth frame.

        Returns
        -------
        DepthFrame or None
            The captured depth frame, or None if not initialized.
        """
        if not self._is_initialized:
            logger.warning("DepthSensor not initialized. Call initialize() first.")
            return None

        if self._depth_camera is not None:
            depth = self._depth_camera.get_depth()  # type: ignore[attr-defined]
        else:
            import numpy as np

            depth = np.full(
                (self.config.resolution[1], self.config.resolution[0]),
                self.config.max_depth,
                dtype=np.float32,
            )

        frame = DepthFrame(
            depth=depth,
            timestamp=self._frame_id / 30.0,
            frame_id=self._frame_id,
        )
        self._frame_id += 1
        return frame

    def to_point_cloud(
        self,
        depth_frame: DepthFrame,
        intrinsics: dict,
    ) -> Any:
        """
        Convert a depth frame to a point cloud.

        Parameters
        ----------
        depth_frame : DepthFrame
            The depth frame to convert.
        intrinsics : dict
            Camera intrinsic parameters.

        Returns
        -------
        Any
            Point cloud as numpy array of shape (N, 3).
        """
        import numpy as np

        depth = depth_frame.depth
        h, w = depth.shape
        fx = intrinsics.get("focal_length", 500.0)
        fy = intrinsics.get("focal_length", 500.0)
        cx = w / 2.0
        cy = h / 2.0

        # Create pixel grid
        u, v = np.meshgrid(np.arange(w), np.arange(h))
        u = u.astype(np.float32)
        v = v.astype(np.float32)

        # Back-project to 3D
        z = depth
        x = (u - cx) * z / fx
        y = (v - cy) * z / fy

        points = np.stack([x, y, z], axis=-1)
        points = points.reshape(-1, 3)

        # Filter invalid points
        valid = (points[:, 2] > self.config.min_depth) & (
            points[:, 2] < self.config.max_depth
        )
        points = points[valid]

        return points

    @property
    def is_initialized(self) -> bool:
        """Whether the depth sensor has been initialized."""
        return self._is_initialized