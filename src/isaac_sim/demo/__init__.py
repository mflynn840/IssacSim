"""
Demo scenes for NVIDIA Isaac Sim.

Available demos:
    spinning_cube - A rotating cube with a camera for observation
"""

__all__ = ["SpinningCubeDemo"]


def __getattr__(name: str):
    # Keep module execution via ``python -m`` from importing the demo twice.
    if name == "SpinningCubeDemo":
        from isaac_sim.demo.spinning_cube import SpinningCubeDemo

        return SpinningCubeDemo
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
