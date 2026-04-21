"""Build a ribbon from the animator's current edge selection.

Workflow mirrors antCGi's selection-driven demo:

1. Pick an edge loop on the driving mesh that traces the ribbon's spine.
2. :func:`curve_from_edges` runs ``polyToCurve`` to turn the selection into a
   NURBS curve.
3. :func:`surface_from_single_curve` duplicates that spine and offsets it
   along a world axis to give us a second rail.
4. Both rails are lofted into a ribbon NURBS surface.
5. The lofted surface is handed to :func:`ribbon_rig.core.builder.build_ribbon`,
   which runs the rest of the usual pipeline (follicles, joints, controls,
   stretch, twist, volume).

This module is pure Python where it can be (``grouped_edges_by_mesh``,
``offset_vector_for_axis``) and delegates the live-scene work to a
Maya-dependent function that's gated by ``@pytest.mark.maya``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from ribbon_rig.config import defaults
from ribbon_rig.core.builder import RibbonRig, build_ribbon
from ribbon_rig.utils.maya_utils import undo_chunk
from ribbon_rig.utils.naming import ribbon_name
from ribbon_rig.utils.selection_utils import SelectionError


_OFFSET_AXES: dict[str, tuple[float, float, float]] = {
    "X": (1.0, 0.0, 0.0),
    "Y": (0.0, 1.0, 0.0),
    "Z": (0.0, 0.0, 1.0),
}


def grouped_edges_by_mesh(edges: Iterable[str]) -> dict[str, list[str]]:
    """Group ``mesh.e[<id>]`` strings by their mesh shape name. Pure.

    Example::

        >>> grouped_edges_by_mesh(["pCube1.e[0]", "pCube1.e[3]", "pSphere1.e[8]"])
        {'pCube1': ['pCube1.e[0]', 'pCube1.e[3]'], 'pSphere1': ['pSphere1.e[8]']}
    """
    out: dict[str, list[str]] = {}
    for edge in edges:
        if ".e[" not in edge:
            raise SelectionError(f"{edge!r} is not a mesh edge.")
        mesh = edge.split(".e[", 1)[0]
        out.setdefault(mesh, []).append(edge)
    return out


def offset_vector_for_axis(axis: str, width: float) -> tuple[float, float, float]:
    """Resolve ``('Y', 2.5)`` to ``(0, 2.5, 0)`` etc. Pure."""
    axis_upper = axis.upper() if isinstance(axis, str) else ""
    if axis_upper not in _OFFSET_AXES:
        raise ValueError(f"axis must be X/Y/Z, got {axis!r}")
    if width <= 0:
        raise ValueError(f"width must be > 0, got {width!r}")
    return tuple(c * float(width) for c in _OFFSET_AXES[axis_upper])  # type: ignore[return-value]


@dataclass
class SelectionSurface:
    """Result of converting an edge selection into a lofted NURBS surface."""

    surface: str
    spine_curve: str
    offset_curve: str
    loft_node: Optional[str] = None


def curve_from_edges(
    edges: list[str],
    name: str,
    side: str,
    degree: int = defaults.DEFAULT_DEGREE,
) -> str:
    """Convert a list of mesh edges to a single NURBS curve via ``polyToCurve``.

    Returns the curve transform name.
    """
    from maya import cmds  # type: ignore

    if not edges:
        raise SelectionError("No edges supplied. Pick an edge loop first.")

    cmds.select(edges, replace=True)
    curve_transforms = cmds.polyToCurve(
        form=2,
        degree=degree,
        conformToSmoothMeshPreview=False,
    )
    if not curve_transforms:
        raise RuntimeError("polyToCurve returned nothing — is the edge loop valid?")

    curve = curve_transforms[0]
    target = ribbon_name(side, name, "spine") + "_crv"
    cmds.delete(curve, constructionHistory=True)
    return cmds.rename(curve, target)


def surface_from_single_curve(
    spine_curve: str,
    name: str,
    side: str,
    width: float = defaults.DEFAULT_WIDTH,
    offset_axis: str = defaults.DEFAULT_AXIS,
    degree: int = defaults.DEFAULT_DEGREE,
) -> SelectionSurface:
    """Offset ``spine_curve`` along ``offset_axis`` and loft to a NURBS surface.

    The original curve is kept, so the animator can re-use it as a reference
    later (e.g. to drive a second ribbon or sanity-check placement).
    """
    from maya import cmds  # type: ignore

    if not cmds.objExists(spine_curve):
        raise ValueError(f"{spine_curve!r} does not exist.")

    offset_curve_name = ribbon_name(side, name, "offset") + "_crv"
    offset_curve = cmds.duplicate(spine_curve, name=offset_curve_name)[0]

    dx, dy, dz = offset_vector_for_axis(offset_axis, width)
    cmds.move(dx, dy, dz, offset_curve, relative=True, objectSpace=True)

    surface_name = ribbon_name(side, name, "surface")
    loft_result = cmds.loft(
        spine_curve,
        offset_curve,
        name=surface_name,
        ch=False,
        uniform=True,
        close=False,
        autoReverse=True,
        degree=degree,
        sectionSpans=1,
        range=False,
        polygon=0,
        reverseSurfaceNormals=True,
    )
    surface = loft_result[0]
    loft_node = loft_result[1] if len(loft_result) > 1 else None

    return SelectionSurface(
        surface=surface,
        spine_curve=spine_curve,
        offset_curve=offset_curve,
        loft_node=loft_node,
    )


def build_ribbon_from_selection(
    edges: list[str],
    name: str = defaults.DEFAULT_NAME,
    side: str = defaults.DEFAULT_SIDE,
    width: float = defaults.DEFAULT_WIDTH,
    offset_axis: str = defaults.DEFAULT_AXIS,
    divisions: int = defaults.DEFAULT_DIVISIONS,
    degree: int = defaults.DEFAULT_DEGREE,
    control_joint_count: int = defaults.DEFAULT_CONTROL_JOINT_COUNT,
    control_shape: str = defaults.DEFAULT_CONTROL_SHAPE,
    control_size: Optional[float] = None,
    enable_stretch: bool = True,
    enable_twist: bool = True,
    twist_mode: str = defaults.DEFAULT_TWIST_MODE,
    enable_volume: bool = True,
    volume_intensity: float = defaults.DEFAULT_VOLUME,
) -> RibbonRig:
    """End-to-end pipeline: edge selection → NURBS surface → full ribbon rig.

    Bundled into a single undo chunk so one ``Ctrl+Z`` wipes the whole build.
    """
    with undo_chunk(f"build_ribbon_from_selection[{name}]"):
        spine = curve_from_edges(edges, name=name, side=side, degree=degree)
        lofted = surface_from_single_curve(
            spine_curve=spine,
            name=name,
            side=side,
            width=width,
            offset_axis=offset_axis,
            degree=degree,
        )

        rig = build_ribbon(
            name=name,
            side=side,
            divisions=divisions,
            degree=degree,
            control_joint_count=control_joint_count,
            control_shape=control_shape,
            control_size=control_size,
            enable_stretch=enable_stretch,
            enable_twist=enable_twist,
            twist_mode=twist_mode,
            enable_volume=enable_volume,
            volume_intensity=volume_intensity,
            surface=lofted.surface,
        )
        return rig
