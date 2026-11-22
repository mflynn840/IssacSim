"""
Manipulation task: general object manipulation (pick, place, push).

This module provides a ManipulationTask for training or evaluating
robot arm manipulation policies with Isaac Sim.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional, Tuple

logger = logging.getLogger("isaac_sim.tasks.manipulation")


@dataclass
class ManipulationConfig:
    """Configuration for the manipulation task."""

    robot_prim_path: str = "/World/Robot"
    end_effector_prim_path: str = "/World/Robot/gripper"
    object_prim_path: str = "/World/Object"
    target_position: Tuple[float, float, float] = (1.0, 0.0, 0.5)
    place_tolerance: float = 0.05
    max_episode_steps: int = 500


@dataclass
class ManipulationResult:
    """Result of a manipulation episode."""

    object_picked: bool = False
    object_placed: bool = False
    steps_taken: int = 0
    final_object_position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    distance_to_target: float = float("inf")


class ManipulationTask:
    """
    General manipulation task for a robot arm.

    The task picks up an object and places it at a target position.
    """

    def __init__(self, config: Optional[ManipulationConfig] = None) -> None:
        self.config = config or ManipulationConfig()
        self._result = ManipulationResult()
        self._holding = False
        self._is_running = False

        logger.info(
            "ManipulationTask initialized: robot=%s, object=%s, target=%s",
            self.config.robot_prim_path,
            self.config.object_prim_path,
            self.config.target_position,
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset the task to its initial state."""
        self._result = ManipulationResult()
        self._holding = False
        self._is_running = False
        logger.debug("ManipulationTask reset.")

    def start(self) -> None:
        """Start a new manipulation episode."""
        self.reset()
        self._is_running = True
        logger.info("ManipulationTask started.")

    def stop(self) -> ManipulationResult:
        """Stop the current episode and return results."""
        self._is_running = False
        logger.info(
            "ManipulationTask stopped: picked=%s, placed=%s, steps=%d",
            self._result.object_picked,
            self._result.object_placed,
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
        gripper_closed: bool = False,
    ) -> ManipulationResult:
        """
        Advance the manipulation task by one step.

        Parameters
        ----------
        end_effector_position : tuple of float
            Current (x, y, z) position of the end effector.
        object_position : tuple of float
            Current (x, y, z) position of the object.
        gripper_closed : bool
            Whether the gripper is closed.

        Returns
        -------
        ManipulationResult
            Current result state.
        """
        if not self._is_running:
            return self._result

        self._result.final_object_position = object_position

        # Distance to target
        dx = self.config.target_position[0] - object_position[0]
        dy = self.config.target_position[1] - object_position[1]
        dz = self.config.target_position[2] - object_position[2]
        self._result.distance_to_target = (dx * dx + dy * dy + dz * dz) ** 0.5

        # Pick up object
        if not self._holding:
            ee_dx = object_position[0] - end_effector_position[0]
            ee_dy = object_position[1] - end_effector_position[1]
            ee_dz = object_position[2] - end_effector_position[2]
            ee_distance = (ee_dx * ee_dx + ee_dy * ee_dy + ee_dz * ee_dz) ** 0.5

            if ee_distance < 0.1 and gripper_closed:
                self._holding = True
                self._result.object_picked = True
                logger.info("Object picked up.")

        # Place object at target
        if self._holding and self._result.distance_to_target < self.config.place_tolerance:
            self._result.object_placed = True
            self._is_running = False
            logger.info("Object placed at target.")

        self._result.steps_taken += 1

        # Max steps
        if self._result.steps_taken >= self.config.max_episode_steps:
            self._is_running = False
            logger.warning("Max episode steps reached.")

        return self._result

    @property
    def result(self) -> ManipulationResult:
        """Get the current manipulation result."""
        return self._result

    @property
    def is_running(self) -> bool:
        """Whether the manipulation task is currently running."""
        return self._is_running