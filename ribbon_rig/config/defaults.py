"""Default parameters for ribbon builds.

Values mirror the antCGi tutorial defaults so that running the tool with no
tweaks produces a sane out-of-the-box ribbon. Override per-build via the UI or
by passing kwargs to the core builder functions.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# NURBS surface
# ---------------------------------------------------------------------------

DEFAULT_WIDTH: float = 2.5
"""Width of the NURBS plane along the axis of deformation."""

DEFAULT_LENGTH_RATIO: float = 0.2
"""Length (perpendicular to the deformation axis). 0.2 keeps the ribbon narrow."""

DEFAULT_DIVISIONS: int = 5
"""Number of U patches; also the number of follicles/bind joints created."""

DEFAULT_DEGREE: int = 3
"""Degree of the NURBS surface. 3 gives a smooth C2-continuous curve."""

VALID_AXES: tuple[str, ...] = ("X", "Y", "Z")
DEFAULT_AXIS: str = "Z"
"""Axis the ribbon faces (matches antCGi's Z-axis default)."""

VALID_ORIENTATIONS: tuple[str, ...] = ("horizontal", "vertical")
DEFAULT_ORIENTATION: str = "horizontal"
"""Horizontal = spines/tails; vertical = legs."""

# ---------------------------------------------------------------------------
# Naming
# ---------------------------------------------------------------------------

DEFAULT_NAME: str = "ribbon"
DEFAULT_SIDE: str = "C"
"""Sides: L (left), R (right), C (center)."""

# ---------------------------------------------------------------------------
# Control shapes
# ---------------------------------------------------------------------------

VALID_CONTROL_SHAPES: tuple[str, ...] = ("circle", "cube", "arrow", "square", "sphere")
DEFAULT_CONTROL_SHAPE: str = "circle"
DEFAULT_CONTROL_RADIUS: float = 1.0

# Maya colour override indices (drawing override color)
DEFAULT_CONTROL_COLOR_ROOT: int = 13   # red
DEFAULT_CONTROL_COLOR_MID: int = 14    # green
DEFAULT_CONTROL_COLOR_TIP: int = 17    # yellow

# ---------------------------------------------------------------------------
# Deformation
# ---------------------------------------------------------------------------

DEFAULT_STRETCH: float = 1.0
DEFAULT_SQUASH: float = 1.0
DEFAULT_VOLUME: float = 1.0

VALID_TWIST_MODES: tuple[str, ...] = ("uniform", "root", "tip")
DEFAULT_TWIST_MODE: str = "uniform"

# ---------------------------------------------------------------------------
# Number of control joints driving the ribbon
# ---------------------------------------------------------------------------

DEFAULT_CONTROL_JOINT_COUNT: int = 3
"""Root, mid, tip — the classic antCGi three-control pattern."""

# ---------------------------------------------------------------------------
# Selection-driven builds
# ---------------------------------------------------------------------------

DEFAULT_CONTROLS_RATIO: int = 1
"""1 = one control per bind joint, 2 = every other, etc."""

DEFAULT_CLOSED_LOOP: bool = False
DEFAULT_FLIP_RIBBON: bool = False
