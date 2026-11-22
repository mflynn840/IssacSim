"""
Spinning Cube Demo.

Creates an Isaac Sim stage with a rotating cube, a camera, and a distant light.
Runs the simulation for a configurable number of steps and logs frame info.

Designed to run INSIDE the Isaac Sim Docker container where the
omni.isaac.* Python APIs are available.
"""

from __future__ import annotations

import logging
import time
from typing import Optional

logger = logging.getLogger("isaac_sim.demo.spinning_cube")


class SpinningCubeDemo:
    """
    A simple, visually interesting Isaac Sim demo.

    Spins a cube on the stage while a camera orbits it, demonstrating
    physics simulation, rendering, and camera capture.
    """

    def __init__(
        self,
        duration_seconds: float = 10.0,
        target_fps: int = 60,
        cube_size: float = 0.5,
        spin_rate_deg_per_sec: float = 360.0,
        headless: bool = False,
    ) -> None:
        self.duration_seconds = duration_seconds
        self.target_fps = target_fps
        self.cube_size = cube_size
        self.spin_rate_deg_per_sec = spin_rate_deg_per_sec
        self.headless = headless
        self._simulation_app = None
        self._world = None
        self._cube = None
        self._camera = None
        self._step_count = 0
        self._start_time: Optional[float] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Launch Isaac Sim, create the spinning cube scene, and run."""
        try:
            from omni.isaac.kit import SimulationApp
        except ImportError as exc:
            logger.error(
                "omni.isaac.kit is not available. This demo must run inside "
                "the Isaac Sim Docker container (./run.sh demo)."
            )
            raise RuntimeError("Isaac Sim Python API not available") from exc

        logger.info(
            "Starting SpinningCubeDemo: duration=%.1fs, fps=%d, cube_size=%.2f, "
            "spin_rate=%.0f deg/s",
            self.duration_seconds,
            self.target_fps,
            self.cube_size,
            self.spin_rate_deg_per_sec,
        )

        # Launch with a local GUI by default; callers can still request headless.
        self._simulation_app = SimulationApp(
            {"headless": self.headless, "livestream": False}
        )

        try:
            self._setup_scene()
            self._run_loop()
        finally:
            self._shutdown()

    # ------------------------------------------------------------------
    # Scene setup
    # ------------------------------------------------------------------

    def _setup_scene(self) -> None:
        """Create the stage, cube, camera, and lighting."""
        from omni.isaac.core import World
        from omni.isaac.core.objects import DynamicCuboid
        from omni.isaac.core.prims import XFormPrim
        from omni.isaac.core.utils.prims import define_prim
        from pxr import Gf

        self._world = World(stage_units_in_meters=1.0)
        self._world.scene.add_default_ground_plane()

        # Add a distant light so the cube is visible
        light_prim = define_prim("/World/DistantLight", "DistantLight")
        light_prim.GetAttribute("inputs:intensity").Set(2000.0)
        light_prim.GetAttribute("inputs:color").Set(Gf.Vec3f(1.0, 1.0, 1.0))

        # Create the spinning cube
        self._cube = DynamicCuboid(
            prim_path="/World/SpinningCube",
            name="spinning_cube",
            position=Gf.Vec3f(0.0, 0.0, self.cube_size / 2.0),
            scale=Gf.Vec3f(
                self.cube_size, self.cube_size, self.cube_size
            ),
            color=Gf.Vec3f(0.2, 0.7, 0.9),  # bright cyan-blue
        )
        self._world.scene.add(self._cube)

        # Add a camera to observe the cube
        from omni.isaac.core.sensors.camera import Camera

        self._camera = Camera(
            prim_path="/World/ObservationCamera",
            position=Gf.Vec3f(2.0, 2.0, 1.5),
            resolution=(640, 480),
        )
        self._camera.initialize()
        self._camera.set_focus_distance(2.5)

        # Point the camera at the cube
        camera_xform = XFormPrim(prim_path="/World/ObservationCamera")
        camera_xform.set_world_pose(
            position=Gf.Vec3f(2.0, 2.0, 1.5),
            orientation=Gf.Quatf(0.6533, 0.2706, 0.2706, 0.6533),
        )

        logger.info(
            "Scene setup complete: cube + camera + ground plane + light"
        )

    # ------------------------------------------------------------------
    # Simulation loop
    # ------------------------------------------------------------------

    def _run_loop(self) -> None:
        """Step the simulation and spin the cube for the configured duration."""
        import numpy as np
        from pxr import Gf

        self._world.reset()
        self._start_time = time.time()
        target_dt = 1.0 / self.target_fps

        if self.duration_seconds > 0:
            logger.info("Simulation loop running for %.1f seconds...", self.duration_seconds)
        else:
            logger.info("Simulation loop running... close the Isaac Sim window or press Ctrl+C to stop.")

        try:
            while self._simulation_app.is_running():
                elapsed = time.time() - self._start_time
                if self.duration_seconds > 0 and elapsed >= self.duration_seconds:
                    logger.info(
                        "Demo duration reached (%.1fs). Stopping.", elapsed
                    )
                    break

                # Step physics
                self._world.step(render=True)
                self._step_count += 1

                # Spin the cube: rotate around Z axis
                spin_angle = np.deg2rad(
                    (self.spin_rate_deg_per_sec * elapsed) % 360.0
                )
                quat = Gf.Quatf(
                    np.cos(spin_angle / 2.0),
                    Gf.Vec3f(0.0, 0.0, np.sin(spin_angle / 2.0)),
                )
                self._cube.set_world_pose(orientation=quat)

                # Orbit the camera slowly around the cube
                orbit_angle = np.deg2rad((20.0 * elapsed) % 360.0)
                cam_x = 2.0 * np.cos(orbit_angle)
                cam_y = 2.0 * np.sin(orbit_angle)
                self._camera.set_world_pose(
                    position=Gf.Vec3f(cam_x, cam_y, 1.5),
                    orientation=Gf.Quatf(
                        0.6533, 0.2706, 0.2706, 0.6533
                    ),  # keep looking at center
                )

                # Capture a frame (demonstrates sensor API)
                frame = self._camera.get_rgb()

                # Log progress every 60 frames (~1 second at 60 FPS)
                if self._step_count % 60 == 0:
                    logger.info(
                        "Frame %d | t=%.2fs | cube_spin=%.1f deg | "
                        "cam=(%.2f, %.2f)",
                        self._step_count,
                        elapsed,
                        np.rad2deg(spin_angle) % 360.0,
                        cam_x,
                        cam_y,
                    )

                # Throttle to target FPS
                sleep_time = target_dt - (
                    (time.time() - self._start_time) % target_dt
                )
                if sleep_time > 0:
                    time.sleep(sleep_time)

        except KeyboardInterrupt:
            logger.info("Demo interrupted by user.")

        logger.info(
            "Demo complete: %d steps over %.2fs",
            self._step_count,
            time.time() - self._start_time,
        )

    # ------------------------------------------------------------------
    # Shutdown
    # ------------------------------------------------------------------

    def _shutdown(self) -> None:
        """Close the simulation application."""
        if self._simulation_app is not None:
            logger.info("Shutting down Isaac Sim...")
            self._simulation_app.close()
            self._simulation_app = None


def run_spinning_cube_demo(
    duration_seconds: float = 10.0,
    target_fps: int = 60,
    **kwargs,
) -> None:
    """
    Convenience function to run the spinning cube demo.

    Parameters
    ----------
    duration_seconds : float
        How long to run the demo (default: 10s).
    target_fps : int
        Target simulation frame rate (default: 60).
    **kwargs
        Additional arguments passed to SpinningCubeDemo.
    """
    demo = SpinningCubeDemo(
        duration_seconds=duration_seconds,
        target_fps=target_fps,
        **kwargs,
    )
    demo.run()


if __name__ == "__main__":
    import sys

    duration = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
    run_spinning_cube_demo(duration_seconds=duration)
