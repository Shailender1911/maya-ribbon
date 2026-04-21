"""Create the ribbon's bind-joint chain.

One joint is parented under each follicle with zeroed local TRS so it
inherits the follicle's pose exactly. These are the joints the animator's
final mesh will skin to.
"""

from __future__ import annotations

from typing import Sequence

from ribbon_rig.config import defaults
from ribbon_rig.utils.naming import ribbon_name


def create_bind_joints(
    follicles: Sequence[str],
    side: str = defaults.DEFAULT_SIDE,
    part: str = defaults.DEFAULT_NAME,
    radius: float = 0.25,
) -> list[str]:
    """Create one zeroed joint per follicle. Returns joint names in follicle order.

    The joints are created at world-origin first, then parented under their
    follicle and re-zeroed so they adopt the follicle's pose.
    """
    from maya import cmds  # type: ignore

    if not follicles:
        raise ValueError("follicles must be a non-empty sequence")
    _assert_all_exist(follicles, cmds, label="follicle")

    joints: list[str] = []
    for i, follicle in enumerate(follicles):
        joint_name = ribbon_name(side, part, "bind", i)
        cmds.select(clear=True)
        joint = cmds.joint(name=joint_name, radius=radius)
        cmds.parent(joint, follicle)
        # Zero transforms so the joint sits exactly at the follicle.
        for attr, value in (("translate", (0, 0, 0)), ("rotate", (0, 0, 0)), ("scale", (1, 1, 1))):
            cmds.setAttr(f"{joint}.{attr}", *value, type="double3")
        joints.append(joint)
    return joints


def create_control_joints_on_surface(
    surface: str,
    u_values: Sequence[float] | None = None,
    count: int = defaults.DEFAULT_CONTROL_JOINT_COUNT,
    side: str = defaults.DEFAULT_SIDE,
    part: str = defaults.DEFAULT_NAME,
    radius: float = 0.5,
) -> list[str]:
    """Create joints at specified U-values on the surface for the skin-cluster.

    By default we emit ``count`` joints spread evenly from 0 to 1 (for the
    classic 3-joint root/mid/tip setup pass ``count=3``).

    Joints are created at world-origin and snapped to the surface sample
    point; their rotations are NOT snapped (the skin cluster needs them
    axis-aligned so rotation behaves predictably when animators rotate the
    tip or root controls).
    """
    from maya import cmds  # type: ignore

    if not cmds.objExists(surface):
        raise ValueError(f"surface {surface!r} does not exist")

    if u_values is None:
        u_values = _evenly_spaced(count)
    u_values = list(u_values)
    if not u_values:
        raise ValueError("u_values must not be empty")

    surface_shape = _surface_shape(surface, cmds)
    joints: list[str] = []
    for i, u in enumerate(u_values):
        world_point = _sample_surface_point(surface_shape, u, 0.5, cmds)
        cmds.select(clear=True)
        joint_name = ribbon_name(side, part, "ctrljnt", i)
        joint = cmds.joint(name=joint_name, position=world_point, radius=radius)
        joints.append(joint)
    return joints


# ---------------------------------------------------------------------------
# Pure helpers (testable)
# ---------------------------------------------------------------------------


def _evenly_spaced(count: int) -> list[float]:
    """Return ``count`` U values from 0 to 1 inclusive."""
    if count < 2:
        raise ValueError(f"count must be >= 2 for control joints, got {count!r}")
    return [i / (count - 1) for i in range(count)]


# ---------------------------------------------------------------------------
# Maya-touching helpers
# ---------------------------------------------------------------------------


def _assert_all_exist(names: Sequence[str], cmds, label: str) -> None:
    for name in names:
        if not cmds.objExists(name):
            raise ValueError(f"{label} {name!r} does not exist")


def _surface_shape(node: str, cmds) -> str:
    if cmds.nodeType(node) == "nurbsSurface":
        return node
    shapes = cmds.listRelatives(
        node, shapes=True, type="nurbsSurface", fullPath=False
    ) or []
    if not shapes:
        raise ValueError(f"{node!r} has no nurbsSurface shape child")
    return shapes[0]


def _sample_surface_point(
    surface_shape: str,
    u: float,
    v: float,
    cmds,
) -> tuple[float, float, float]:
    """Return the world-space point on ``surface_shape`` at (u, v)."""
    # pointOnSurface gives us a 3-tuple directly — no temporary node needed.
    position = cmds.pointOnSurface(
        surface_shape, parameter=(u, v), position=True
    )
    return tuple(position)  # type: ignore[return-value]
