"""
Camera sensor interface for Isaac Sim.

Wraps an Isaac Sim camera prim and provides methods to capture RGB images,
camera intrinsics, and extrinsics.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional, Tuple, Any

logger = logging.getLogger("isaac_sim.sensors.camera")


@dataclass
class CameraConfig:
    """Configuration for a camera sensor."""

    prim_path: str = "/World/Camera"
    resolution: Tuple[int, int] = (640, 480)
    focal_length: float = 24.0
    focus_distance: float = 10.0
    f_stop: float = 1.8
    clipping_range: Tuple[float, float] = (0.1, 1000.0)


@dataclass
class CameraFrame:
    """A single camera frame capture."""

    rgb: Any  # numpy array of shape (H, W, 3)
    timestamp: float
    frame_id: int


class CameraSensor:
    """
    RGB camera sensor wrapper for Isaac Sim.

    Provides methods to capture images and query camera parameters.
    Requires an active Isaac Sim simulation with a camera prim.
    """

    def __init__(self, config: Optional[CameraConfig] = None) -> None:
        self.config = config or CameraConfig()
        self._camera = None
        self._frame_id = 0
        self._is_initialized = False

        logger.info(
            "CameraSensor initialized: prim=%s, resolution=%sx%s",
            self.config.prim_path,
            self.config.resolution[0],
            self.config.resolution[1],
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def initialize(self, stage: Any) -> None:
        """
        Initialize the camera sensor from an Isaac Sim stage.

        Parameters
        ----------
        stage : Any
            The USD stage from Isaac Sim (omni.usd context).
        """
        try:
            from omni.isaac.core.sensors.camera import Camera
        except ImportError:
            logger.warning(
                "omni.isaac.core.sensors.camera not available. "
                "CameraSensor will operate in mock mode."
            )
            self._is_initialized = True
            return

        self._camera = Camera(
            prim_path=self.config.prim_path,
            resolution=self.config.resolution,
            focal_length=self.config.focal_length,
            focus_distance=self.config.focus_distance,
            f_stop=self.config.f_stop,
            clipping_range=self.config.clipping_range,
        )
        self._camera.initialize(stage)
        self._is_initialized = True
        logger.info("CameraSensor initialized on stage.")

    def capture(self) -> Optional[CameraFrame]:
        """
        Capture a single RGB frame from the camera.

        Returns
        -------
        CameraFrame or None
            The captured frame, or None if the sensor is not initialized.
        """
        if not self._is_initialized:
            logger.warning("CameraSensor not initialized. Call initialize() first.")
            return None

        if self._camera is not None:
            rgb = self._camera.get_rgb()  # type: ignore[attr-defined]
        else:
            # Mock frame for testing / development without Isaac Sim
            import numpy as np

            rgb = np.zeros(
                (self.config.resolution[1], self.config.resolution[0], 3),
                dtype=np.uint8,
            )

        frame = CameraFrame(
            rgb=rgb,
            timestamp=self._frame_id / 30.0,
            frame_id=self._frame_id,
        )
        self._frame_id += 1
        return frame

    def get_intrinsics(self) -> Optional[dict]:
        """
        Get camera intrinsic parameters.

        Returns
        -------
        dict or None
            Dictionary with focal_length, principal_point, etc.
        """
        if not self._is_initialized:
            return None
        if self._camera is not None:
            return {
                "focal_length": self.config.focal_length,
                "focus_distance": self.config.focus_distance,
                "f_stop": self.config.f_stop,
                "resolution": self.config.resolution,
            }
        return {
            "focal_length": self.config.focal_length,
            "focus_distance": self.config.focus_distance,
            "f_stop": self.config.f_stop,
            "resolution": self.config.resolution,
        }

    @property
    def is_initialized(self) -> bool:
        """Whether the camera sensor has been initialized."""
        return self._is_initialized