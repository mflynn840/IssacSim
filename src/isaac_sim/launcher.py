"""
Isaac Sim application launcher.

Provides a configurable entrypoint for launching NVIDIA Isaac Sim either
headless (for CI / remote training) or with a GUI (for local development).
The launcher handles simulation lifecycle: startup, stepping, and shutdown.
"""

from __future__ import annotations

import os
import sys
import signal
import logging
from typing import Optional, Callable, Any

try:
    from omni.isaac.kit import SimulationApp
except ImportError:
        SimulationApp = None  # type: ignore[assignment]

logger = logging.getLogger("isaac_sim.launcher")


class IsaacSimLauncher:
    """
    Manages the lifecycle of an Isaac Sim simulation session.

    Parameters
    ----------
    headless : bool, optional
        If True, run Isaac Sim without a rendering window (default: True).
    livestream : bool, optional
        If True, enable livestreaming for remote access (default: False).
    livestream_port : int, optional
        Port for the livestream server (default: 8211).
    simulation_step_callback : callable, optional
        Function called on each physics step. Receives the current step index.
    """

    def __init__(
        self,
        headless: bool = True,
        livestream: bool = False,
        livestream_port: int = 8211,
        simulation_step_callback: Optional[Callable[[int], None]] = None,
    ) -> None:
        self.headless = headless
        self.livestream = livestream
        self.livestream_port = livestream_port
        self.step_callback = simulation_step_callback
        self._simulation_app = None
        self._running = False
        self._step_count = 0

        # Register signal handlers for clean shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def launch(self) -> Any:
        """
        Launch Isaac Sim and return the SimulationApp handle.

        Returns
        -------
        Any
            The SimulationApp object from omni.isaac.kit.

        Raises
        ------
        RuntimeError
            If Isaac Sim cannot be imported or initialized.
        """
        if SimulationApp is None:
            logger.error(
                "Failed to import omni.isaac.kit. "
                "Ensure Isaac Sim is installed and sourced (source ./isaac-sim.sh)."
            )
            raise RuntimeError("Isaac Sim Python API not available")

        config = {
            "headless": self.headless,
            "livestream": self.livestream,
        }

        if self.livestream:
            config["livestream_port"] = self.livestream_port

        # Set environment hints for headless / offscreen rendering
        if self.headless:
            os.environ.setdefault("OMNI_KIT_ALLOW_HEADLESS", "1")

        logger.info(
            "Launching Isaac Sim (headless=%s, livestream=%s, port=%s)",
            self.headless,
            self.livestream,
            self.livestream_port,
        )

        self._simulation_app = SimulationApp(config)
        self._running = True
        return self._simulation_app

    def step(self) -> None:
        """Advance the simulation by one physics step."""
        if not self._running or self._simulation_app is None:
            logger.warning("Simulation is not running. Call launch() first.")
            return

        self._simulation_app.update()
        self._step_count += 1

        if self.step_callback is not None:
            self.step_callback(self._step_count)

    def run(self, max_steps: Optional[int] = None) -> None:
        """
        Run the simulation loop until stopped or max_steps is reached.

        Parameters
        ----------
        max_steps : int, optional
            Maximum number of steps before stopping (default: unlimited).
        """
        if not self._running:
            self.launch()

        logger.info("Starting simulation loop...")
        try:
            while self._running and self._simulation_app is not None:
                if max_steps is not None and self._step_count >= max_steps:
                    logger.info("Reached max_steps=%d, stopping.", max_steps)
                    break
                self.step()
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        """Gracefully shut down the Isaac Sim application."""
        if self._simulation_app is not None:
            logger.info("Shutting down Isaac Sim...")
            self._simulation_app.close()
            self._simulation_app = None
        self._running = False
        logger.info("Isaac Sim shutdown complete.")

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _signal_handler(self, signum: int, frame: Any) -> None:  # noqa: ARG002
        logger.info("Received signal %s, shutting down...", signum)
        self._running = False


def create_launcher(
    headless: bool = True,
    livestream: bool = False,
    livestream_port: int = 8211,
    **kwargs: Any,
) -> IsaacSimLauncher:
    """
    Factory function to create an IsaacSimLauncher.

    Parameters
    ----------
    headless : bool, optional
        Run without GUI (default: True).
    livestream : bool, optional
        Enable livestreaming (default: False).
    livestream_port : int, optional
        Livestream port (default: 8211).
    **kwargs
        Additional keyword arguments passed to IsaacSimLauncher.

    Returns
    -------
    IsaacSimLauncher
        Configured launcher instance.
    """
    return IsaacSimLauncher(
        headless=headless,
        livestream=livestream,
        livestream_port=livestream_port,
        **kwargs,
    )