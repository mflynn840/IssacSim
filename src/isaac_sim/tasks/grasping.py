"""
Grasping task: pick up an object with a manipulator arm.

This module provides a GraspingTask that can be used with Isaac Sim
to train or evaluate object grasping policies.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional, Tuple

logger = logging.getLogger("isaac_sim.tasks.grasping")


@dataclass
class GraspingConfig:
    """Configuration for the grasping task."""

    robot_prim_path: str = "/World/Robot"
    end_effector_prim_path: str = "/World/Robot/gripper"
    object_prim_path: str = "/World/Object"
    approach_distance: float = 0.1
    grasp_velocity: float = 0.05
    lift_height: float = 0.2
    max_episode_steps: int = 500


@dataclass
class GraspingResult:
    """Result of a grasping episode."""

    object_grasped: bool = False
    object_lifted: bool = False
    steps_taken: int = 0
    grasp_attempts: int = 0
    final_object_position: Tuple[float, float, float] = (0.0, 0.0, 0.0)


class GraspingTask:
    """
    Grasping task for a manipulator arm.

    The task moves the end effector to an object, closes the gripper to
    grasp it, and optionally lifts it to a target height.
    """

    def __init__(self, config: Optional[GraspingConfig] = None) -> None:
        self.config = config or GraspingConfig()
        self._result = GraspingResult()
        self._gripper_closed = False
        self._object_held = False
        self._is_running = False

        logger.info(
            "GraspingTask initialized: robot=%s, object=%s",
            self.config.robot_prim_path,
            self.config.object_prim_path,
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset the task to its initial state."""
        self._result = GraspingResult()
        self._gripper_closed = False
        self._object_held = False
        self._is_running = False
        logger.debug("GraspingTask reset.")

    def start(self) -> None:
        """Start a new grasping episode."""
        self.reset()
        self._is_running = True
        logger.info("GraspingTask started.")

    def stop(self) -> GraspingResult:
        """Stop the current episode and return results."""
        self._is_running = False
        logger.info(
            "GraspingTask stopped: grasped=%s, lifted=%s, steps=%d",
            self._result.object_grasped,
            self._result.object_lifted,
            self._result.steps_taken,
        )
        return self._result

    # ------------------------------------------------------------------
    # Step
    # ------------------------------------------------------------------

    def step(
        self,
        end_effector_position: Tuple[float, float, float],
        object_position: Tuple[float, float, float],
        gripper_state: bool = False,
    ) -> GraspingResult:
        """
        Advance the grasping task by one step.

        Parameters
        ----------
        end_effector_position : tuple of float
            Current (x, y, z) position of the end effector.
        object_position : tuple of float
            Current (x, y, z) position of the target object.
        gripper_state : bool
            Current gripper state (True = closed).

        Returns
        -------
        GraspingResult
            Current result state.
        """
        if not self._is_running:
            return self._result

        self._result.final_object_position = object_position

        # Compute distance from end effector to object
        dx = object_position[0] - end_effector_position[0]
        dy = object_position[1] - end_effector_position[1]
        dz = object_position[2] - end_effector_position[2]
        distance = (dx * dx + dy * dy + dz * dz) ** 0.5

        # Attempt grasp when close enough
        if distance < self.config.approach_distance and not self._gripper_closed:
            self._gripper_closed = gripper_state
            self._result.grasp_attempts += 1
            if self._gripper_closed:
                self._object_held = True
                self._result.object_grasped = True
                logger.info("Object grasped.")

        # Check lift condition
        if self._object_held and object_position[2] >= self.config.lift_height:
            self._result.object_lifted = True
            self._is_running = False
            logger.info("Object lifted to target height.")

        # Max steps
        self._result.steps_taken += 1
        if self._result.steps_taken >= self.config.max_episode_steps:
            self._is_running = False
            logger.warning("Max episode steps reached.")

        return self._result

    @property
    def result(self) -> GraspingResult:
        """Get the current grasping result."""
        return self._result

    @property
    def is_running(self) -> bool:
        """Whether the grasping task is currently running."""
        return self._is_running