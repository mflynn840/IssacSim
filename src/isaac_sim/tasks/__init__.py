"""
Robot task modules for NVIDIA Isaac Sim.

Available tasks:
    navigation          - Robot navigation to a goal pose
    grasping            - Object grasping with a manipulator arm
    obstacle_avoidance  - Reactive obstacle avoidance while navigating
    manipulation        - General object manipulation (pick, place, push)
"""

from isaac_sim.tasks.navigation import NavigationTask
from isaac_sim.tasks.grasping import GraspingTask
from isaac_sim.tasks.obstacle_avoidance import ObstacleAvoidanceTask
from isaac_sim.tasks.manipulation import ManipulationTask

__all__ = [
    "NavigationTask",
    "GraspingTask",
    "ObstacleAvoidanceTask",
    "ManipulationTask",
]