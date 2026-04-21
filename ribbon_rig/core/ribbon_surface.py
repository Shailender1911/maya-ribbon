"""Create the base NURBS plane that a ribbon rig deforms.

The resulting surface is the single source of truth for every downstream
system: follicles sample it, bind joints ride the follicles, control joints
skin-deform it, and curveInfo measures its arc length for stretch/squash.

Two construction modes:

- :func:`build_parametric_surface` — classic straight ribbon from axis+width+divisions
- :func:`build_from_curves` — lofted ribbon between an outer and inner curve (Phase 7)

Public surface API:

- :func:`build_parametric_surface`
- :func:`validate_surface_params` (pure — used by UI for live validation)
- :func:`surface_shape_of` (convenience)
"""

from __future__ import annotations

from typing import NamedTuple

from ribbon_rig.config import defaults
from ribbon_rig.utils.naming import ribbon_name

_AXIS_VECTORS: dict[str, tuple[float, float, float]] = {
    "X": (1.0, 0.0, 0.0),
    "Y": (0.0, 1.0, 0.0),
    "Z": (0.0, 0.0, 1.0),
}


class SurfaceParams(NamedTuple):
    """Normalised parameters ready to hand to ``cmds.nurbsPlane``."""

    name: str
    side: str
    axis: str
    axis_vector: tuple[float, float, float]
    width: float
    length_ratio: float
    divisions: int
    degree: int


def validate_surface_params(
    name: str = defaults.DEFAULT_NAME,
    side: str = defaults.DEFAULT_SIDE,
    width: float = defaults.DEFAULT_WIDTH,
    length_ratio: float = defaults.DEFAULT_LENGTH_RATIO,
    divisions: int = defaults.DEFAULT_DIVISIONS,
    degree: int = defaults.DEFAULT_DEGREE,
    axis: str = defaults.DEFAULT_AXIS,
) -> SurfaceParams:
    """Validate and normalise ribbon-surface parameters. Pure function.

    Raises :class:`ValueError` with a message suitable for a UI modal dialog.
    """
    if not name or not name.strip():
        raise ValueError("name must be a non-empty string")
    if side not in ("L", "R", "C"):
        raise ValueError(f"side must be L/R/C, got {side!r}")
    if width <= 0:
        raise ValueError(f"width must be > 0, got {width!r}")
    if length_ratio <= 0:
        raise ValueError(f"length_ratio must be > 0, got {length_ratio!r}")
    if not isinstance(divisions, int) or divisions < 2:
        raise ValueError(f"divisions must be an int >= 2, got {divisions!r}")
    if degree not in (1, 2, 3, 5, 7):
        raise ValueError(
            f"degree must be a NURBS-legal value (1, 2, 3, 5, 7), got {degree!r}"
        )
    axis_upper = axis.upper()
    if axis_upper not in _AXIS_VECTORS:
        raise ValueError(f"axis must be X/Y/Z, got {axis!r}")

    return SurfaceParams(
        name=name.strip(),
        side=side,
        axis=axis_upper,
        axis_vector=_AXIS_VECTORS[axis_upper],
        width=float(width),
        length_ratio=float(length_ratio),
        divisions=int(divisions),
        degree=int(degree),
    )


def build_parametric_surface(
    name: str = defaults.DEFAULT_NAME,
    side: str = defaults.DEFAULT_SIDE,
    width: float = defaults.DEFAULT_WIDTH,
    length_ratio: float = defaults.DEFAULT_LENGTH_RATIO,
    divisions: int = defaults.DEFAULT_DIVISIONS,
    degree: int = defaults.DEFAULT_DEGREE,
    axis: str = defaults.DEFAULT_AXIS,
) -> str:
    """Build the NURBS plane. Returns the transform name.

    Matches antCGi's default: ``axis=Z``, ``width=2.5``, ``lengthRatio=0.2``,
    ``degree=3``, ``u=divisions``, ``v=1``.
    """
    from maya import cmds  # type: ignore

    params = validate_surface_params(
        name=name,
        side=side,
        width=width,
        length_ratio=length_ratio,
        divisions=divisions,
        degree=degree,
        axis=axis,
    )
    node_name = ribbon_name(params.side, params.name, "surface")

    transform, _ = cmds.nurbsPlane(
        axis=params.axis_vector,
        width=params.width,
        lengthRatio=params.length_ratio,
        degree=params.degree,
        u=params.divisions,
        v=1,
        constructionHistory=False,
        name=node_name,
    )
    return transform


def surface_shape_of(transform: str) -> str:
    """Return the ``nurbsSurface`` shape child of ``transform``."""
    from maya import cmds  # type: ignore

    shapes = cmds.listRelatives(
        transform, shapes=True, type="nurbsSurface", fullPath=False
    ) or []
    if not shapes:
        raise ValueError(f"{transform!r} has no nurbsSurface shape child.")
    return shapes[0]
