"""
Navigation task: move a robot to a target goal while avoiding obstacles.

This module provides a NavigationTask that can be used with Isaac Sim
to train or evaluate robot navigation policies.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional, Tuple, List

logger = logging.getLogger("isaac_sim.tasks.navigation")


@dataclass
class NavigationConfig:
    """Configuration for the navigation task."""

    robot_prim_path: str = "/World/Robot"
    goal_position: Tuple[float, float, float] = (5.0, 5.0, 0.0)
    max_speed: float = 2.0
    goal_tolerance: float = 0.3
    obstacle_avoidance_enabled: bool = True
    max_episode_steps: int = 1000


@dataclass
class NavigationResult:
    """Result of a navigation episode."""

    success: bool = False
    steps_taken: int = 0
    path_length: float = 0.0
    collisions: int = 0
    final_distance_to_goal: float = 0.0


class NavigationTask:
    """
    Navigation task for a mobile robot or manipulator base.

    The task moves the robot from its current position to a configured
    goal position, optionally avoiding obstacles along the way.
    """

    def __init__(self, config: Optional[NavigationConfig] = None) -> None:
        self.config = config or NavigationConfig()
        self._result = NavigationResult()
        self._current_position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        self._path_history: List[Tuple[float, float, float]] = []
        self._is_running = False

        logger.info(
            "NavigationTask initialized: robot=%s, goal=%s",
            self.config.robot_prim_path,
            self.config.goal_position,
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset the task to its initial state."""
        self._result = NavigationResult()
        self._current_position = (0.0, 0.0, 0.0)
        self._path_history = [self._current_position]
        self._is_running = False
        logger.debug("NavigationTask reset.")

    def start(self) -> None:
        """Start a new navigation episode."""
        self.reset()
        self._is_running = True
        logger.info("NavigationTask started.")

    def stop(self) -> NavigationResult:
        """Stop the current episode and return results."""
        self._is_running = False
        logger.info(
            "NavigationTask stopped: success=%s, steps=%d",
            self._result.success,
            self._result.steps_taken,
        )
        return self._result

    # ------------------------------------------------------------------
    # Step
    # ------------------------------------------------------------------

    def step(
        self,
        current_position: Tuple[float, float, float],
        obstacle_positions: Optional[List[Tuple[float, float, float]]] = None,
    ) -> NavigationResult:
        """
        Advance the navigation task by one step.

        Parameters
        ----------
        current_position : tuple of float
            Current (x, y, z) position of the robot.
        obstacle_positions : list of tuple, optional
            Known obstacle positions to avoid.

        Returns
        -------
        NavigationResult
            Current result state (updated in place).
        """
        if not self._is_running:
            return self._result

        self._current_position = current_position
        self._path_history.append(current_position)

        # Compute distance to goal
        dx = self.config.goal_position[0] - current_position[0]
        dy = self.config.goal_position[1] - current_position[1]
        dz = self.config.goal_position[2] - current_position[2]
        distance = (dx * dx + dy * dy + dz * dz) ** 0.5
        self._result.final_distance_to_goal = distance

        # Check for success
        if distance <= self.config.goal_tolerance:
            self._result.success = True
            self._is_running = False
            self._result.steps_taken = len(self._path_history)
            self._compute_path_length()
            logger.info("Navigation goal reached in %d steps.", self._result.steps_taken)
            return self._result

        # Check max steps
        if len(self._path_history) >= self.config.max_episode_steps:
            self._is_running = False
            self._result.steps_taken = len(self._path_history)
            self._compute_path_length()
            logger.warning("Max episode steps reached without reaching goal.")
            return self._result

        # Simple collision check with obstacles
        if obstacle_positions and self.config.obstacle_avoidance_enabled:
            for obs in obstacle_positions:
                odx = current_position[0] - obs[0]
                ody = current_position[1] - obs[1]
                odz = current_position[2] - obs[2]
                if (odx * odx + ody * ody + odz * odz) ** 0.5 < 0.5:
                    self._result.collisions += 1
                    break

        self._result.steps_taken = len(self._path_history)
        return self._result

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _compute_path_length(self) -> None:
        """Compute total path length from history."""
        total = 0.0
        for i in range(1, len(self._path_history)):
            p0 = self._path_history[i - 1]
            p1 = self._path_history[i]
            dx = p1[0] - p0[0]
            dy = p1[1] - p0[1]
            dz = p1[2] - p0[2]
            total += (dx * dx + dy * dy + dz * dz) ** 0.5
        self._result.path_length = total

    @property
    def result(self) -> NavigationResult:
        """Get the current navigation result."""
        return self._result

    @property
    def is_running(self) -> bool:
        """Whether the navigation task is currently running."""
        return self._is_running