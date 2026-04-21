"""Skin control joints to the ribbon and wrap them in animator-friendly controls.

Pattern (matches antCGi "Rigging in Maya Part 18 — Ribbons")::

    C_spine_ctrl_root_grp   <- zero-out offset transform (used for space switching)
        C_spine_ctrl_root   <- NURBS curve the animator picks
            C_spine_ctrljnt_00  <- joint skinned to the ribbon plane

Moving the NURBS curve drags the control joint, which deforms the NURBS plane
through the ``skinCluster``, which moves the follicles, which moves the bind
joints riding them.
"""

from __future__ import annotations

from typing import Optional, Sequence

from ribbon_rig.config import defaults
from ribbon_rig.utils.control_shapes import create_control_curve
from ribbon_rig.utils.maya_utils import safe_parent, set_display_color
from ribbon_rig.utils.naming import ribbon_name


def pick_control_colors(count: int) -> list[int]:
    """Return a list of Maya colour indices for ``count`` controls.

    Root/tip get the primary colours from :mod:`defaults`; any mid-controls
    share the default mid colour.
    """
    if count < 1:
        raise ValueError(f"count must be >= 1, got {count!r}")
    if count == 1:
        return [defaults.DEFAULT_CONTROL_COLOR_ROOT]
    if count == 2:
        return [defaults.DEFAULT_CONTROL_COLOR_ROOT, defaults.DEFAULT_CONTROL_COLOR_TIP]
    return [
        defaults.DEFAULT_CONTROL_COLOR_ROOT,
        *[defaults.DEFAULT_CONTROL_COLOR_MID] * (count - 2),
        defaults.DEFAULT_CONTROL_COLOR_TIP,
    ]


def create_offset_group(node: str, suffix: str = "grp") -> str:
    """Create a zero-out transform parented where ``node`` lives, then parent ``node`` into it.

    Returned group has the original world transforms; ``node`` is left with
    identity local TRS (critical for clean animation curves).
    """
    from maya import cmds  # type: ignore

    parent_list = cmds.listRelatives(node, parent=True) or []
    current_parent: Optional[str] = parent_list[0] if parent_list else None

    group_name = f"{node}_{suffix}"
    group = cmds.createNode("transform", name=group_name, parent=current_parent)
    cmds.matchTransform(group, node, position=True, rotation=True, scale=True)
    cmds.parent(node, group)
    # Reset node so its local TRS is now identity.
    cmds.setAttr(f"{node}.translate", 0, 0, 0, type="double3")
    cmds.setAttr(f"{node}.rotate", 0, 0, 0, type="double3")
    cmds.setAttr(f"{node}.scale", 1, 1, 1, type="double3")
    return group


def skin_control_joints_to_surface(
    control_joints: Sequence[str],
    surface: str,
    side: str = defaults.DEFAULT_SIDE,
    part: str = defaults.DEFAULT_NAME,
    max_influences: int = 3,
    dropoff_rate: float = 4.0,
) -> str:
    """Bind ``control_joints`` to ``surface`` with a standard skinCluster.

    Returns the skinCluster node name. Uses ``-toSelectedBones`` so only
    those joints (not any ancestors) are used as influences.
    """
    from maya import cmds  # type: ignore

    if len(control_joints) < 2:
        raise ValueError(
            f"Need at least 2 control joints to skin, got {len(control_joints)}"
        )
    skin = cmds.skinCluster(
        list(control_joints),
        surface,
        toSelectedBones=True,
        maximumInfluences=int(max_influences),
        dropoffRate=float(dropoff_rate),
        name=ribbon_name(side, part, "skin"),
    )
    return skin[0] if isinstance(skin, list) else skin


def wrap_control_for_joint(
    joint: str,
    side: str,
    part: str,
    index: int,
    shape: str = defaults.DEFAULT_CONTROL_SHAPE,
    size: float = defaults.DEFAULT_CONTROL_RADIUS,
    color: Optional[int] = None,
) -> tuple[str, str]:
    """Build a control curve + offset group that drives ``joint``.

    Returns ``(control, offset_group)``. After this call the joint lives under
    the control, and the control lives under the offset group.
    """
    from maya import cmds  # type: ignore

    ctrl_name = ribbon_name(side, part, "ctrl", index)
    control = create_control_curve(
        name=ctrl_name, shape=shape, size=size, color=color
    )
    # Snap control onto the joint (world space), then make an offset group.
    cmds.matchTransform(control, joint, position=True, rotation=True)
    offset = create_offset_group(control, suffix="grp")
    # Move the joint under the control so rotating/translating the control
    # moves the joint directly (antCGi pattern).
    safe_parent(joint, control)
    return control, offset


def attach_controls_to_ribbon(
    surface: str,
    control_joints: Sequence[str],
    side: str = defaults.DEFAULT_SIDE,
    part: str = defaults.DEFAULT_NAME,
    shape: str = defaults.DEFAULT_CONTROL_SHAPE,
    size: float = defaults.DEFAULT_CONTROL_RADIUS,
    controls_group: Optional[str] = None,
) -> tuple[list[str], list[str], str]:
    """Build controls + offset groups for every control joint, and skin-bind.

    Returns ``(controls, offset_groups, skin_cluster)``.
    """
    from maya import cmds  # type: ignore

    colors = pick_control_colors(len(control_joints))
    controls: list[str] = []
    offsets: list[str] = []

    for i, (joint, color) in enumerate(zip(control_joints, colors)):
        control, offset = wrap_control_for_joint(
            joint=joint,
            side=side,
            part=part,
            index=i,
            shape=shape,
            size=size,
            color=color,
        )
        controls.append(control)
        offsets.append(offset)
        if controls_group and cmds.objExists(controls_group):
            safe_parent(offset, controls_group)

    skin = skin_control_joints_to_surface(
        control_joints=control_joints,
        surface=surface,
        side=side,
        part=part,
    )
    # Tint the skin cluster's default colour off — purely cosmetic.
    for ctrl, color in zip(controls, colors):
        set_display_color(ctrl, color)
    return controls, offsets, skin
