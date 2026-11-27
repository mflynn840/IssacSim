"""
Spinning Cube Demo.

Creates an Isaac Sim stage with a rotating cube, a camera, and a distant light.
Runs the simulation for a configurable number of steps and logs frame info.

Designed to run inside the Isaac Sim Docker container. Isaac Sim 4.5+
uses the isaacsim.* Python namespace; legacy omni.isaac.* imports are kept
as a fallback for older images.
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
        demo2: bool = False,
    ) -> None:
        self.duration_seconds = duration_seconds
        self.target_fps = target_fps
        self.cube_size = cube_size
        self.spin_rate_deg_per_sec = spin_rate_deg_per_sec
        self.headless = headless
        self.demo2 = demo2
        self._simulation_app = None
        self._world = None
        self._cube = None
        self._camera = None
        self._robot_translate = None
        self._robot_rotate = None
        self._robot_position = [-1.25, -0.7]
        self._robot_yaw = 0.0
        self._step_count = 0
        self._target_position = [0.65, 0.65]
        self._hole_position = [1.25, 1.0]
        self._target_prim = None
        self._mission_phase = "searching"
        self._start_time: Optional[float] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Launch Isaac Sim, create the spinning cube scene, and run."""
        try:
            from isaacsim import SimulationApp
        except ImportError as exc:
            try:
                from omni.isaac.kit import SimulationApp
            except ImportError:
                logger.error(
                    "Isaac Sim's Python API is not available. Run this with "
                    "the Isaac Sim Python launcher (./run.sh demo)."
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
            # Give Kit a frame to finish bringing up the GUI before authoring a stage.
            self._simulation_app.update()
            self._setup_scene()
            self._run_loop()
        except Exception:
            # Log before close(): Kit teardown can terminate the Python process,
            # which otherwise hides the original standalone-script exception.
            logger.exception("Spinning cube demo failed")
            raise
        finally:
            self._shutdown()

    # ------------------------------------------------------------------
    # Scene setup
    # ------------------------------------------------------------------

    def _setup_scene(self) -> None:
        """Create the stage, cube, camera, and lighting."""
        import numpy as np

        try:
            from isaacsim.core.api import World
            from isaacsim.core.api.objects import DynamicCuboid
            from isaacsim.core.utils.prims import define_prim
            from isaacsim.sensors.camera import Camera
        except ImportError:
            from omni.isaac.core import World
            from omni.isaac.core.objects import DynamicCuboid
            from omni.isaac.core.utils.prims import define_prim
            from omni.isaac.core.sensors.camera import Camera
        from pxr import Gf

        self._world = World(stage_units_in_meters=1.0)
        self._world.scene.add_default_ground_plane()

        # Add a distant light so the cube is visible
        light_prim = define_prim("/World/DistantLight", "DistantLight")
        light_prim.GetAttribute("inputs:intensity").Set(2000.0)
        light_prim.GetAttribute("inputs:color").Set(Gf.Vec3f(1.0, 1.0, 1.0))

        if self.demo2:
            # A dark recessed disk and bright rim make the goal read as a hole.
            hole = UsdGeom.Cylinder.Define(stage, "/World/Hole")
            hole.CreateAxisAttr("Z")
            hole.CreateRadiusAttr(0.38)
            hole.CreateHeightAttr(0.05)
            hole.AddTranslateOp().Set(Gf.Vec3d(*self._hole_position, -0.025))
            hole.GetDisplayColorAttr().Set([Gf.Vec3f(0.025, 0.03, 0.045)])
            for index in range(24):
                angle = 2.0 * np.pi * index / 24
                marker = UsdGeom.Sphere.Define(stage, f"/World/Hole/Rim_{index}")
                marker.AddTranslateOp().Set(Gf.Vec3d(
                    self._hole_position[0] + 0.39 * np.cos(angle),
                    self._hole_position[1] + 0.39 * np.sin(angle), 0.025))
                marker.AddScaleOp().Set(Gf.Vec3f(0.035, 0.035, 0.035))
                marker.GetDisplayColorAttr().Set([Gf.Vec3f(0.15, 0.9, 0.75)])
            self._target_prim = UsdGeom.Sphere.Define(stage, "/World/Target")
            self._target_translate = self._target_prim.AddTranslateOp()
            self._target_translate.Set(Gf.Vec3d(0.65, 0.65, 0.18))
            self._target_prim.AddScaleOp().Set(Gf.Vec3f(0.18, 0.18, 0.18))
            self._target_prim.GetDisplayColorAttr().Set([Gf.Vec3f(1.0, 0.32, 0.08)])
        else:
            # Create the spinning cube
            self._cube = DynamicCuboid(
                prim_path="/World/SpinningCube",
                name="spinning_cube",
                position=np.array([0.0, 0.0, self.cube_size / 2.0]),
                scale=np.array([self.cube_size] * 3),
                color=np.array([0.2, 0.7, 0.9]),
            )
            self._world.scene.add(self._cube)

        # A deliberately clumsy little rover acts out a toy navigation policy:
        # it follows looping waypoints, over-corrects its turns, and occasionally
        # pauses as if it is reconsidering its life choices. It is visual-only,
        # so it stays reliable across Isaac Sim physics backends.
        from omni.usd import get_context
        from pxr import UsdGeom

        stage = get_context().get_stage()
        robot = UsdGeom.Xform.Define(stage, "/World/ClumsyRover")
        self._robot_translate = robot.AddTranslateOp()
        self._robot_rotate = robot.AddRotateZOp()
        self._robot_translate.Set(
            Gf.Vec3d(self._robot_position[0], self._robot_position[1], 0.0)
        )

        def add_cube(name, position, scale, color):
            prim = UsdGeom.Cube.Define(stage, f"/World/ClumsyRover/{name}")
            prim.AddTranslateOp().Set(Gf.Vec3d(*position))
            prim.AddScaleOp().Set(Gf.Vec3f(*scale))
            prim.GetDisplayColorAttr().Set([Gf.Vec3f(*color)])

        def add_cylinder(name, position, radius, height, color):
            prim = UsdGeom.Cylinder.Define(stage, f"/World/ClumsyRover/{name}")
            prim.CreateAxisAttr("Y")
            prim.CreateRadiusAttr(radius)
            prim.CreateHeightAttr(height)
            prim.AddTranslateOp().Set(Gf.Vec3d(*position))
            prim.GetDisplayColorAttr().Set([Gf.Vec3f(*color)])

        add_cube("Body", (0.0, 0.0, 0.25), (0.34, 0.25, 0.13), (0.12, 0.48, 0.95))
        add_cube("Nose", (0.20, 0.0, 0.27), (0.10, 0.13, 0.07), (1.0, 0.48, 0.08))
        add_cube("EyeLeft", (0.15, 0.065, 0.36), (0.035, 0.035, 0.04), (1.0, 1.0, 1.0))
        add_cube("EyeRight", (0.15, -0.065, 0.36), (0.035, 0.035, 0.04), (1.0, 1.0, 1.0))
        wheel_index = 0
        for x in (-0.11, 0.11):
            for y in (-0.145, 0.145):
                add_cylinder(
                    f"Wheel_{wheel_index}",
                    (x, y, 0.11),
                    0.085,
                    0.045,
                    (0.08, 0.08, 0.10),
                )
                wheel_index += 1

        # Add a camera to observe the scene
        self._camera = Camera(
            prim_path="/World/ObservationCamera",
            position=np.array([2.0, 2.0, 1.5]),
            resolution=(640, 480),
        )
        self._camera.initialize()
        self._camera.add_rgb_to_frame()
        self._camera.set_focus_distance(2.5)

        # Point the camera at the cube
        self._camera.set_world_pose(
            position=np.array([2.0, 2.0, 1.5]),
            orientation=np.array([0.6533, 0.2706, 0.2706, 0.6533]),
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

                # Follow a moving waypoint with a noisy proportional controller.
                # The wobble and periodic hesitation make the rover look like a
                # tiny, under-trained RL agent instead of a perfect path planner.
                if self.demo2:
                    self._step_roomba_mission(elapsed, target_dt, Gf, np)
                else:
                    phase = elapsed * 0.22
                    goal_x = 1.7 * np.cos(phase)
                    goal_y = 1.25 * np.sin(phase * 1.3)
                    dx = goal_x - self._robot_position[0]
                    dy = goal_y - self._robot_position[1]
                    desired_yaw = np.arctan2(dy, dx)
                    yaw_error = (desired_yaw - self._robot_yaw + np.pi) % (2.0 * np.pi) - np.pi
                    wobble = 0.30 * np.sin(elapsed * 4.3) + 0.12 * np.sin(elapsed * 9.1)
                    self._robot_yaw += np.clip(2.0 * yaw_error + wobble, -2.2, 2.2) * target_dt
                    speed = 0.48 * max(0.12, np.cos(yaw_error))
                    if 5.2 < elapsed % 8.0 < 5.9:
                        speed *= -0.22
                    self._robot_position[0] += speed * np.cos(self._robot_yaw) * target_dt
                    self._robot_position[1] += speed * np.sin(self._robot_yaw) * target_dt
                    bob = 0.018 * abs(np.sin(elapsed * 8.0))
                    self._robot_translate.Set(Gf.Vec3d(self._robot_position[0], self._robot_position[1], bob))
                    self._robot_rotate.Set(float(np.rad2deg(self._robot_yaw)))

                if self._cube is not None:
                    spin_angle = np.deg2rad(
                        (self.spin_rate_deg_per_sec * elapsed) % 360.0
                    )
                    quat = np.array(
                        [np.cos(spin_angle / 2.0), 0.0, 0.0, np.sin(spin_angle / 2.0)]
                    )
                    self._cube.set_world_pose(orientation=quat)

                # Orbit the camera slowly around the center of the scene.
                orbit_angle = np.deg2rad((20.0 * elapsed) % 360.0)
                cam_x = 2.0 * np.cos(orbit_angle)
                cam_y = 2.0 * np.sin(orbit_angle)
                self._camera.set_world_pose(
                    position=np.array([cam_x, cam_y, 1.5]),
                    orientation=np.array([0.6533, 0.2706, 0.2706, 0.6533]),
                )

                frame = self._camera.get_rgb()
                if self._step_count % 60 == 0:
                    logger.info(
                        "Frame %d | t=%.2fs | %s",
                        self._step_count, elapsed,
                        f"mission={self._mission_phase}" if self.demo2 else f"cube_spin={np.rad2deg(spin_angle) % 360.0:.1f} deg",
                    )

                sleep_time = target_dt - ((time.time() - self._start_time) % target_dt)
                if sleep_time > 0:
                    time.sleep(sleep_time)

        except KeyboardInterrupt:
            logger.info("Demo interrupted by user.")

        logger.info(
            "Demo complete: %d steps over %.2fs",
            self._step_count,
            time.time() - self._start_time,
        )
        if self._step_count == 0:
            raise RuntimeError(
                "Isaac Sim exited before the demo rendered its first frame. "
                "Check the GUI/display connection and the Kit log for the first error."
            )

    def _step_roomba_mission(self, elapsed, dt, Gf, np) -> None:
        """Wobble toward the target, line up, and nudge it into the goal hole."""
        hole = np.asarray(self._hole_position)
        target = np.asarray(self._target_position)
        toward_hole = hole - target
        toward_hole /= max(np.linalg.norm(toward_hole), 1e-6)
        behind_target = target - 0.34 * toward_hole
        to_approach = np.asarray(self._robot_position) - behind_target
        distance_to_approach = np.linalg.norm(to_approach)
        target_distance = np.linalg.norm(np.asarray(self._robot_position) - target)

        if self._mission_phase != "dropping" and np.linalg.norm(hole - target) < 0.22:
            self._mission_phase = "dropping"
            self._drop_started = elapsed
            logger.info("Target found! The Roomba pushed it to the hole.")
        elif self._mission_phase != "dropping":
            self._mission_phase = "searching" if distance_to_approach > 0.48 else "lining up"
            if distance_to_approach > 0.28:
                goal = behind_target
            else:
                self._mission_phase = "pushing"
                goal = hole + 0.65 * toward_hole
                # The target only scoots when the rover is behind it and close.
                if target_distance < 0.55 and np.dot(
                    np.asarray(self._robot_position) - target, toward_hole
                ) < -0.15:
                    target += toward_hole * 0.42 * dt
                    self._target_position = target.tolist()
                    self._target_translate.Set(Gf.Vec3d(target[0], target[1], 0.18))
        else:
            drop_progress = min(1.0, (elapsed - self._drop_started) / 0.75)
            self._target_translate.Set(Gf.Vec3d(target[0], target[1], 0.18 * (1.0 - drop_progress)))
            # Reset for another goofy attempt after the target disappears.
            if drop_progress >= 1.0 and elapsed - self._drop_started > 2.5:
                self._target_position = [-0.45, 0.9]
                self._target_translate.Set(Gf.Vec3d(-0.45, 0.9, 0.18))
                self._mission_phase = "searching"
                logger.info("New target rolled in. Searching again...")
            goal = [self._robot_position[0] - 0.4, self._robot_position[1] + 0.2]

        dx, dy = goal[0] - self._robot_position[0], goal[1] - self._robot_position[1]
        desired_yaw = np.arctan2(dy, dx)
        yaw_error = (desired_yaw - self._robot_yaw + np.pi) % (2.0 * np.pi) - np.pi
        wobble = 0.34 * np.sin(elapsed * 4.3) + 0.13 * np.sin(elapsed * 9.1)
        self._robot_yaw += np.clip(2.0 * yaw_error + wobble, -2.2, 2.2) * dt
        speed = 0.43 * max(0.10, np.cos(yaw_error))
        if 5.2 < elapsed % 8.0 < 5.9:
            speed *= -0.22
        self._robot_position[0] += speed * np.cos(self._robot_yaw) * dt
        self._robot_position[1] += speed * np.sin(self._robot_yaw) * dt
        bob = 0.018 * abs(np.sin(elapsed * 8.0))
        self._robot_translate.Set(Gf.Vec3d(self._robot_position[0], self._robot_position[1], bob))
        self._robot_rotate.Set(float(np.rad2deg(self._robot_yaw)))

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
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    import sys

    duration = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
    demo2 = len(sys.argv) > 2 and sys.argv[2].lower() == "demo2"
    run_spinning_cube_demo(duration_seconds=duration, demo2=demo2)
