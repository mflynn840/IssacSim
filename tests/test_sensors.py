"""
Unit tests for the sensor modules.
"""

import os
import sys
import unittest

# Ensure the src directory is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from isaac_sim.sensors.camera import CameraSensor, CameraConfig, CameraFrame
from isaac_sim.sensors.depth import DepthSensor, DepthConfig, DepthFrame
from isaac_sim.sensors.lidar import LidarSensor, LidarConfig, LidarScan


class TestCameraSensor(unittest.TestCase):
    """Tests for CameraSensor."""

    def test_default_config(self):
        config = CameraConfig()
        self.assertEqual(config.prim_path, "/World/Camera")
        self.assertEqual(config.resolution, (640, 480))

    def test_capture_without_initialization(self):
        sensor = CameraSensor()
        self.assertFalse(sensor.is_initialized)
        frame = sensor.capture()
        self.assertIsNone(frame)

    def test_capture_mock_mode(self):
        """In mock mode (no Isaac Sim), capture should return a zero frame."""
        sensor = CameraSensor(
            config=CameraConfig(resolution=(64, 48))
        )
        # Manually mark as initialized (simulating mock init)
        sensor._is_initialized = True
        frame = sensor.capture()
        self.assertIsNotNone(frame)
        self.assertIsInstance(frame, CameraFrame)
        self.assertEqual(frame.rgb.shape, (48, 64, 3))
        self.assertEqual(frame.frame_id, 0)

    def test_get_intrinsics(self):
        sensor = CameraSensor()
        sensor._is_initialized = True  # Simulate mock initialization
        intrinsics = sensor.get_intrinsics()
        self.assertIsNotNone(intrinsics)
        self.assertEqual(intrinsics["resolution"], (640, 480))


class TestDepthSensor(unittest.TestCase):
    """Tests for DepthSensor."""

    def test_default_config(self):
        config = DepthConfig()
        self.assertEqual(config.prim_path, "/World/DepthCamera")
        self.assertEqual(config.resolution, (640, 480))
        self.assertEqual(config.min_depth, 0.1)
        self.assertEqual(config.max_depth, 100.0)

    def test_capture_without_initialization(self):
        sensor = DepthSensor()
        self.assertFalse(sensor.is_initialized)
        frame = sensor.capture()
        self.assertIsNone(frame)

    def test_capture_mock_mode(self):
        sensor = DepthSensor(
            config=DepthConfig(resolution=(64, 48))
        )
        sensor._is_initialized = True
        frame = sensor.capture()
        self.assertIsNotNone(frame)
        self.assertIsInstance(frame, DepthFrame)
        self.assertEqual(frame.depth.shape, (48, 64))

    def test_to_point_cloud(self):
        import numpy as np

        sensor = DepthSensor(
            config=DepthConfig(min_depth=0.1, max_depth=100.0)
        )
        sensor._is_initialized = True

        # Create a simple depth frame
        depth = np.full((48, 64), 10.0, dtype=np.float32)
        frame = DepthFrame(depth=depth, timestamp=0.0, frame_id=0)

        intrinsics = {
            "focal_length": 500.0,
            "resolution": (64, 48),
        }

        point_cloud = sensor.to_point_cloud(frame, intrinsics)
        self.assertIsNotNone(point_cloud)
        self.assertEqual(point_cloud.shape[1], 3)
        # All points should be at depth 10.0
        self.assertTrue(np.allclose(point_cloud[:, 2], 10.0))


class TestLidarSensor(unittest.TestCase):
    """Tests for LidarSensor."""

    def test_default_config(self):
        config = LidarConfig()
        self.assertEqual(config.prim_path, "/World/Lidar")
        self.assertEqual(config.horizontal_fov, 360.0)
        self.assertEqual(config.vertical_fov, 30.0)

    def test_capture_without_initialization(self):
        sensor = LidarSensor()
        self.assertFalse(sensor.is_initialized)
        scan = sensor.capture()
        self.assertIsNone(scan)

    def test_capture_mock_mode(self):
        sensor = LidarSensor()
        sensor._is_initialized = True
        scan = sensor.capture()
        self.assertIsNotNone(scan)
        self.assertIsInstance(scan, LidarScan)
        self.assertEqual(scan.points.shape[1], 3)
        self.assertEqual(len(scan.intensities), scan.points.shape[0])


if __name__ == "__main__":
    unittest.main()