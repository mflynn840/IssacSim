"""
Unit tests for the robot task modules.
"""

import os
import sys
import unittest

# Ensure the src directory is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from isaac_sim.tasks.navigation import NavigationTask, NavigationConfig, NavigationResult
from isaac_sim.tasks.grasping import GraspingTask, GraspingConfig, GraspingResult


class TestNavigationTask(unittest.TestCase):
    """Tests for NavigationTask."""

    def test_default_config(self):
        config = NavigationConfig()
        self.assertEqual(config.robot_prim_path, "/World/Robot")
        self.assertEqual(config.goal_position, (5.0, 5.0, 0.0))
        self.assertTrue(config.obstacle_avoidance_enabled)

    def test_task_lifecycle(self):
        task = NavigationTask()
        self.assertFalse(task.is_running)

        task.start()
        self.assertTrue(task.is_running)

        result = task.stop()
        self.assertFalse(task.is_running)
        self.assertIsInstance(result, NavigationResult)

    def test_step_reaches_goal(self):
        task = NavigationTask(
            config=NavigationConfig(goal_position=(1.0, 0.0, 0.0), goal_tolerance=0.1)
        )
        task.start()

        # Step directly to the goal
        result = task.step(current_position=(1.0, 0.0, 0.0))
        self.assertTrue(result.success)
        self.assertFalse(task.is_running)

    def test_step_max_steps(self):
        task = NavigationTask(
            config=NavigationConfig(
                goal_position=(100.0, 100.0, 0.0),
                goal_tolerance=0.1,
                max_episode_steps=5,
            )
        )
        task.start()

        for _ in range(10):
            result = task.step(current_position=(0.0, 0.0, 0.0))
            if not task.is_running:
                break

        self.assertFalse(task.is_running)
        self.assertGreaterEqual(result.steps_taken, 5)

    def test_step_collision_detection(self):
        task = NavigationTask(
            config=NavigationConfig(
                goal_position=(10.0, 0.0, 0.0),
                goal_tolerance=0.1,
                obstacle_avoidance_enabled=True,
            )
        )
        task.start()

        # Step very close to an obstacle
        result = task.step(
            current_position=(0.0, 0.0, 0.0),
            obstacle_positions=[(0.1, 0.0, 0.0)],
        )
        self.assertGreaterEqual(result.collisions, 1)


class TestGraspingTask(unittest.TestCase):
    """Tests for GraspingTask."""

    def test_default_config(self):
        config = GraspingConfig()
        self.assertEqual(config.robot_prim_path, "/World/Robot")
        self.assertEqual(config.object_prim_path, "/World/Object")

    def test_task_lifecycle(self):
        task = GraspingTask()
        self.assertFalse(task.is_running)

        task.start()
        self.assertTrue(task.is_running)

        result = task.stop()
        self.assertFalse(task.is_running)
        self.assertIsInstance(result, GraspingResult)

    def test_step_grasps_object(self):
        task = GraspingTask(
            config=GraspingConfig(approach_distance=0.5, lift_height=0.5)
        )
        task.start()

        # End effector at object, gripper closed
        result = task.step(
            end_effector_position=(0.0, 0.0, 0.0),
            object_position=(0.0, 0.0, 0.0),
            gripper_state=True,
        )
        self.assertTrue(result.object_grasped)


from isaac_sim.tasks.obstacle_avoidance import (
    ObstacleAvoidanceTask,
    ObstacleAvoidanceConfig,
    ObstacleAvoidanceResult,
)


class TestObstacleAvoidanceTask(unittest.TestCase):
    """Tests for ObstacleAvoidanceTask."""

    def test_default_config(self):
        config = ObstacleAvoidanceConfig()
        self.assertEqual(config.robot_prim_path, "/World/Robot")
        self.assertEqual(config.safety_distance, 0.5)

    def test_task_lifecycle(self):
        task = ObstacleAvoidanceTask()
        self.assertFalse(task.is_running)

        task.start()
        self.assertTrue(task.is_running)

        result = task.stop()
        self.assertFalse(task.is_running)
        self.assertIsInstance(result, ObstacleAvoidanceResult)

    def test_step_no_collision(self):
        task = ObstacleAvoidanceTask(
            config=ObstacleAvoidanceConfig(safety_distance=0.5)
        )
        task.start()

        result = task.step(
            robot_position=(0.0, 0.0, 0.0),
            obstacle_positions=[(5.0, 5.0, 0.0)],
        )
        self.assertEqual(result.collisions, 0)
        self.assertTrue(result.success)

    def test_step_collision(self):
        task = ObstacleAvoidanceTask(
            config=ObstacleAvoidanceConfig(safety_distance=0.5)
        )
        task.start()

        result = task.step(
            robot_position=(0.0, 0.0, 0.0),
            obstacle_positions=[(0.1, 0.0, 0.0)],
        )
        self.assertGreaterEqual(result.collisions, 1)
        self.assertFalse(result.success)


from isaac_sim.tasks.manipulation import (
    ManipulationTask,
    ManipulationConfig,
    ManipulationResult,
)


class TestManipulationTask(unittest.TestCase):
    """Tests for ManipulationTask."""

    def test_default_config(self):
        config = ManipulationConfig()
        self.assertEqual(config.robot_prim_path, "/World/Robot")
        self.assertEqual(config.target_position, (1.0, 0.0, 0.5))

    def test_task_lifecycle(self):
        task = ManipulationTask()
        self.assertFalse(task.is_running)

        task.start()
        self.assertTrue(task.is_running)

        result = task.stop()
        self.assertFalse(task.is_running)
        self.assertIsInstance(result, ManipulationResult)

    def test_step_pick_and_place(self):
        task = ManipulationTask(
            config=ManipulationConfig(
                target_position=(1.0, 0.0, 0.5),
                place_tolerance=0.1,
            )
        )
        task.start()

        # Pick up: end effector at object, gripper closed
        result = task.step(
            end_effector_position=(0.0, 0.0, 0.0),
            object_position=(0.0, 0.0, 0.0),
            gripper_closed=True,
        )
        self.assertTrue(result.object_picked)

        # Place: object at target
        result = task.step(
            end_effector_position=(1.0, 0.0, 0.5),
            object_position=(1.0, 0.0, 0.5),
            gripper_closed=False,
        )
        self.assertTrue(result.object_placed)
        self.assertFalse(task.is_running)


if __name__ == "__main__":
    unittest.main()