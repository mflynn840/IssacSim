"""
Obstacle avoidance task: reactive navigation around obstacles.

This module provides an ObstacleAvoidanceTask for training or evaluating
robot behaviors that must navigate while avoiding dynamic obstacles.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Tuple, Optional

logger = logging.getLogger("isaac_sim.tasks.obstacle_avoidance")


@dataclass
class ObstacleAvoidanceConfig:
    """Configuration for the obstacle avoidance task."""

    robot_prim_path: str = "/World/Robot"
    safety_distance: float = 0.5
    max_speed: float = 2.0
    max_episode_steps: int = 1000


@dataclass
class ObstacleAvoidanceResult:
    """Result of an obstacle avoidance episode."""

    success: bool = True  # True if no collisions occurred
    collisions: int = 0
    steps_taken: int = 0
    min_distance_to_obstacle: float = float("inf")


class ObstacleAvoidanceTask:
    """
    Reactive obstacle avoidance task.

    Monitors robot position relative to obstacles and tracks collisions
    and minimum distances encountered during an episode.
    """

    def __init__(self, config: Optional[ObstacleAvoidanceConfig] = None) -> None:
        self.config = config or ObstacleAvoidanceConfig()
        self._result = ObstacleAvoidanceResult()
        self._is_running = False

        logger.info(
            "ObstacleAvoidanceTask initialized: robot=%s, safety_distance=%.2f",
            self.config.robot_prim_path,
            self.config.safety_distance,
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset the task to its initial state."""
        self._result = ObstacleAvoidanceResult()
        self._is_running = False
        logger.debug("ObstacleAvoidanceTask reset.")

    def start(self) -> None:
        """Start a new avoidance episode."""
        self.reset()
        self._is_running = True
        logger.info("ObstacleAvoidanceTask started.")

    def stop(self) -> ObstacleAvoidanceResult:
        """Stop the current episode and return results."""
        self._is_running = False
        logger.info(
            "ObstacleAvoidanceTask stopped: collisions=%d, steps=%d",
            self._result.collisions,
            self._result.steps_taken,
        )
        return self._result

    # ------------------------------------------------------------------
    # Step
    # ------------------------------------------------------------------

    def step(
        self,
        robot_position: Tuple[float, float, float],
        obstacle_positions: List[Tuple[float, float, float]],
    ) -> ObstacleAvoidanceResult:
        """
        Advance the avoidance task by one step.

        Parameters
        ----------
        robot_position : tuple of float
            Current (x, y, z) position of the robot.
        obstacle_positions : list of tuple of float
            Positions of obstacles in the scene.

        Returns
        -------
        ObstacleAvoidanceResult
            Current result state.
        """
        if not self._is_running:
            return self._result

        self._result.steps_taken += 1

        # Find the closest obstacle
        min_dist = float("inf")
        for obs in obstacle_positions:
            dx = robot_position[0] - obs[0]
            dy = robot_position[1] - obs[1]
            dz = robot_position[2] - obs[2]
            dist = (dx * dx + dy * dy + dz * dz) ** 0.5
            if dist < min_dist:
                min_dist = dist

        self._result.min_distance_to_obstacle = min(
            self._result.min_distance_to_obstacle, min_dist
        )

        # Collision detection
        if min_dist < self.config.safety_distance:
            self._result.collisions += 1
            self._result.success = False
            logger.warning(
                "Proximity alert: obstacle at distance %.3f (safety: %.3f)",
                min_dist,
                self.config.safety_distance,
            )

        # Max steps
        if self._result.steps_taken >= self.config.max_episode_steps:
            self._is_running = False

        return self._result

    @property
    def result(self) -> ObstacleAvoidanceResult:
        """Get the current avoidance result."""
        return self._result

    @property
    def is_running(self) -> bool:
        """Whether the avoidance task is currently running."""
        return self._is_running