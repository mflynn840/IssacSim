"""
Unit tests for the Isaac Sim launcher.
"""

import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# Ensure the src directory is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from isaac_sim.launcher import IsaacSimLauncher, create_launcher


class TestIsaacSimLauncher(unittest.TestCase):
    """Tests for the IsaacSimLauncher class."""

    def test_create_launcher_defaults(self):
        """Launcher should have sensible defaults."""
        launcher = IsaacSimLauncher()
        self.assertTrue(launcher.headless)
        self.assertFalse(launcher.livestream)
        self.assertEqual(launcher.livestream_port, 8211)
        self.assertFalse(launcher._running)
        self.assertIsNone(launcher._simulation_app)

    def test_create_launcher_custom(self):
        """Launcher should accept custom configuration."""
        launcher = IsaacSimLauncher(
            headless=False,
            livestream=True,
            livestream_port=9090,
        )
        self.assertFalse(launcher.headless)
        self.assertTrue(launcher.livestream)
        self.assertEqual(launcher.livestream_port, 9090)

    def test_create_launcher_factory(self):
        """Factory function should return a configured launcher."""
        launcher = create_launcher(headless=True, livestream=False)
        self.assertIsInstance(launcher, IsaacSimLauncher)
        self.assertTrue(launcher.headless)
        self.assertFalse(launcher.livestream)

    def test_step_without_launch(self):
        """Calling step before launch should be a no-op."""
        launcher = IsaacSimLauncher()
        # Should not raise
        launcher.step()
        self.assertEqual(launcher._step_count, 0)

    def test_shutdown_without_launch(self):
        """Calling shutdown before launch should be a no-op."""
        launcher = IsaacSimLauncher()
        # Should not raise
        launcher.shutdown()
        self.assertFalse(launcher._running)

    def test_launch_without_isaac_sim(self):
        """Launch should raise RuntimeError if Isaac Sim is not installed."""
        import isaac_sim.launcher as launcher_mod
        original = launcher_mod.SimulationApp
        launcher_mod.SimulationApp = None
        try:
            launcher = IsaacSimLauncher()
            with self.assertRaises(RuntimeError):
                launcher.launch()
        finally:
            launcher_mod.SimulationApp = original

    @patch("isaac_sim.launcher.SimulationApp")
    def test_launch_success(self, mock_sim_app):
        """Launch should create a SimulationApp and mark running."""
        mock_app = MagicMock()
        mock_sim_app.return_value = mock_app

        launcher = IsaacSimLauncher(headless=True)
        app = launcher.launch()

        self.assertEqual(app, mock_app)
        self.assertTrue(launcher._running)
        mock_sim_app.assert_called_once()
        # Check headless was passed in the config dict (positional arg)
        call_args = mock_sim_app.call_args[0][0]
        self.assertTrue(call_args.get("headless"))

    def test_run_max_steps(self):
        """run() should stop after max_steps."""
        launcher = IsaacSimLauncher()
        launcher._running = True
        launcher._simulation_app = MagicMock()

        step_count = [0]
        def callback(step):
            step_count[0] = step

        launcher.step_callback = callback
        launcher.run(max_steps=5)

        self.assertEqual(launcher._step_count, 5)


if __name__ == "__main__":
    unittest.main()