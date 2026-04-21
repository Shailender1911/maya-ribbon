"""FK/IK blending for 3-control ribbons.

For a classic three-control ribbon (root, mid, tip):

- **FK mode** (``fkIk = 0``): the mid control is fully animator-driven.
- **IK mode** (``fkIk = 1``): the mid control's offset group is driven to
  the midpoint of root and tip, and aim-constrained along the root→tip
  vector. The animator still keys the mid control in local space for
  offsets on top of the automatic middle pose.

Implementation:

1. Create an ``ik_mid_target`` locator that's point-constrained to the
   midpoint of root and tip and aim-constrained toward tip with root as
   up-vector reference.
2. Parent-constrain the mid control's offset group to both its original
   parent (FK) and the ``ik_mid_target`` (IK), using a single constraint
   with two weighted targets.
3. Drive the two weights from a ``fkIk`` 0–1 slider via a
   ``reverse`` node: weight_fk = 1 - fkIk, weight_ik = fkIk.

Graceful no-op when the rig has fewer than 3 controls.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ribbon_rig.core.builder import RibbonRig
from ribbon_rig.utils.naming import ribbon_name


@dataclass
class FkIkHandles:
    blend_attr: str
    ik_target: str
    constraint: str
    reverse_node: str


def attach_fk_ik_blend(
    rig: RibbonRig,
    blend_attr: str = "fkIk",
) -> Optional[FkIkHandles]:
    """Wire an FK/IK blender onto ``rig``. Returns ``None`` if the rig has
    fewer than 3 controls (FK/IK only makes sense with a mid control).
    """
    from maya import cmds  # type: ignore

    if len(rig.controls) < 3 or len(rig.control_offsets) < 3:
        return None

    root_ctrl = rig.controls[0]
    tip_ctrl = rig.controls[-1]
    mid_ctrl = rig.controls[len(rig.controls) // 2]
    mid_offset = rig.control_offsets[len(rig.control_offsets) // 2]

    master = rig.master_control
    if master is None:  # pragma: no cover - defensive
        return None

    if not cmds.attributeQuery(blend_attr, node=master, exists=True):
        cmds.addAttr(
            master,
            longName=blend_attr,
            attributeType="double",
            minValue=0.0,
            maxValue=1.0,
            defaultValue=0.0,
            keyable=True,
        )

    # IK target locator — parented under the rig, not the mid control.
    target_name = ribbon_name(rig.side, rig.name, "loc") + "_ikMid"
    ik_target = cmds.spaceLocator(name=target_name)[0]
    cmds.parent(ik_target, rig.rig_group)
    cmds.pointConstraint(root_ctrl, tip_ctrl, ik_target, maintainOffset=False)
    cmds.aimConstraint(
        tip_ctrl,
        ik_target,
        worldUpType="object",
        worldUpObject=root_ctrl,
        aimVector=(1, 0, 0),
        upVector=(0, 1, 0),
        maintainOffset=False,
    )

    # Parent constraint w/ two targets: FK (the current parent) and IK target.
    current_parent = cmds.listRelatives(mid_offset, parent=True, fullPath=False)
    fk_parent = current_parent[0] if current_parent else None
    if fk_parent is None:
        # Nothing to constrain back to; use rig_group as a fallback.
        fk_parent = rig.rig_group

    # Make a zero-group that represents the FK rest pose so we don't double-
    # constrain the original parent hierarchy.
    fk_rest = cmds.group(empty=True, name=f"{mid_ctrl}_fkRest")
    cmds.matchTransform(fk_rest, mid_offset)
    cmds.parent(fk_rest, fk_parent)

    constraint = cmds.parentConstraint(
        fk_rest,
        ik_target,
        mid_offset,
        maintainOffset=True,
    )[0]
    weight_attrs = cmds.parentConstraint(constraint, query=True, weightAliasList=True)

    reverse_node = cmds.createNode("reverse", name=f"{mid_ctrl}_fkIk_rev")
    cmds.connectAttr(f"{master}.{blend_attr}", f"{reverse_node}.inputX")
    cmds.connectAttr(f"{reverse_node}.outputX", f"{constraint}.{weight_attrs[0]}")
    cmds.connectAttr(f"{master}.{blend_attr}", f"{constraint}.{weight_attrs[1]}")

    return FkIkHandles(
        blend_attr=f"{master}.{blend_attr}",
        ik_target=ik_target,
        constraint=constraint,
        reverse_node=reverse_node,
    )
