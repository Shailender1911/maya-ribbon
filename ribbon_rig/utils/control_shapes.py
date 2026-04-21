"""Control-curve shape library.

CV coordinate data is kept separate from the Maya build calls so the geometry
can be unit-tested without ``mayapy``.
"""

from __future__ import annotations

import math
from typing import Optional, Sequence

from ribbon_rig.config.defaults import VALID_CONTROL_SHAPES
from ribbon_rig.utils.maya_utils import freeze_transforms, set_display_color

# ---------------------------------------------------------------------------
# CV / curve point data
# ---------------------------------------------------------------------------

Point = tuple[float, float, float]


def _circle_points(segments: int = 16, radius: float = 1.0, axis: str = "Y") -> list[Point]:
    """Return ``segments + 1`` points tracing a unit circle on the given axis plane.

    The last point is forced to equal the first so the NURBS curve closes
    exactly — otherwise float rounding (``sin(tau) ≈ -2.45e-16``) leaves a
    sub-micron gap that trips skinCluster and curveInfo downstream.
    """
    axis = axis.upper()
    if axis not in ("X", "Y", "Z"):
        raise ValueError(f"axis must be X/Y/Z, got {axis!r}")

    pts: list[Point] = []
    for i in range(segments):
        t = (i / segments) * math.tau
        c, s = math.cos(t) * radius, math.sin(t) * radius
        if axis == "Y":
            pts.append((c, 0.0, s))
        elif axis == "X":
            pts.append((0.0, c, s))
        else:  # Z
            pts.append((c, s, 0.0))
    pts.append(pts[0])  # explicit closure
    return pts


def _cube_points(size: float = 1.0) -> list[Point]:
    """12 edges of a unit cube traced as a single polyline."""
    s = size
    # Order chosen so the curve never lifts the pen off the cube
    return [
        (-s, -s, -s), ( s, -s, -s), ( s,  s, -s), (-s,  s, -s), (-s, -s, -s),
        (-s, -s,  s), ( s, -s,  s), ( s, -s, -s),
        ( s, -s,  s), ( s,  s,  s), ( s,  s, -s),
        ( s,  s,  s), (-s,  s,  s), (-s,  s, -s),
        (-s,  s,  s), (-s, -s,  s),
    ]


def _square_points(size: float = 1.0) -> list[Point]:
    """Flat square on the XZ plane (animator-friendly for flat facial controls)."""
    s = size
    return [(-s, 0.0, -s), (s, 0.0, -s), (s, 0.0, s), (-s, 0.0, s), (-s, 0.0, -s)]


def _arrow_points(length: float = 1.0) -> list[Point]:
    """Single-axis arrow along +Z, useful for twist-end controls."""
    ln = length
    tip = ln * 1.2
    w = ln * 0.2
    return [
        (-w, 0.0, 0.0),
        ( w, 0.0, 0.0),
        ( w, 0.0, ln),
        ( w * 2, 0.0, ln),
        ( 0.0, 0.0, tip),
        (-w * 2, 0.0, ln),
        (-w, 0.0, ln),
        (-w, 0.0, 0.0),
    ]


def _sphere_points(segments: int = 16, radius: float = 1.0) -> list[Point]:
    """Three orthogonal circles; animators read this as a 'volume ball' control."""
    return (
        _circle_points(segments, radius, "Y")
        + _circle_points(segments, radius, "X")
        + _circle_points(segments, radius, "Z")
    )


def shape_points(shape: str, size: float = 1.0) -> list[Point]:
    """Public: return the CV list for a named shape, scaled by ``size``."""
    if shape not in VALID_CONTROL_SHAPES:
        raise ValueError(
            f"shape must be one of {VALID_CONTROL_SHAPES}, got {shape!r}"
        )
    if size <= 0:
        raise ValueError(f"size must be > 0, got {size!r}")
    if shape == "circle":
        return _circle_points(radius=size)
    if shape == "cube":
        return _cube_points(size=size)
    if shape == "arrow":
        return _arrow_points(length=size)
    if shape == "square":
        return _square_points(size=size)
    if shape == "sphere":
        return _sphere_points(radius=size)
    raise AssertionError("unreachable")  # pragma: no cover


# ---------------------------------------------------------------------------
# Maya builders (call at rig time)
# ---------------------------------------------------------------------------


def create_control_curve(
    name: str,
    shape: str = "circle",
    size: float = 1.0,
    color: Optional[int] = None,
    points: Optional[Sequence[Point]] = None,
) -> str:
    """Create a NURBS curve transform named ``name`` tracing the requested shape.

    Returns the transform node name. If ``points`` is provided it overrides
    ``shape``/``size`` — useful when shaping custom selection-driven controls.
    """
    from maya import cmds  # type: ignore

    pts = list(points) if points is not None else shape_points(shape, size)
    degree = 1 if shape in ("cube", "square", "arrow") else 3
    curve = cmds.curve(name=name, degree=degree, point=pts)
    freeze_transforms(curve)
    if color is not None:
        set_display_color(curve, color)
    return curve
