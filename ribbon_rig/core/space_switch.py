"""Space switching for ribbon controls.

Given a list of ``(label, target_transform)`` pairs, we:

1. Add an ``enum`` attribute on the control whose options are the labels.
2. Parent-constraint the control's offset group to every target (in maintain-offset mode).
3. Drive each constraint's weight from the enum via a :func:`_attr_matches_index` condition node, so only one target is active at a time.

The offset group must already exist; :func:`ribbon_rig.core.control_system`
creates one per control.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SpaceSwitch:
    attribute: str
    constraint: str
    targets: list[str]


def build_space_switch(
    control: str,
    offset_group: str,
    targets: list[tuple[str, str]],
    attr_name: str = "space",
    default_index: int = 0,
) -> SpaceSwitch:
    """Add a space-switch enum to ``control`` driving the parent constraint.

    ``targets`` is a list of ``(label, transform)`` pairs. The first target
    is the default when the enum is 0.
    """
    from maya import cmds  # type: ignore

    if not targets:
        raise ValueError("targets must contain at least one entry")
    if default_index < 0 or default_index >= len(targets):
        raise ValueError(
            f"default_index must be within [0, {len(targets) - 1}], got {default_index!r}"
        )

    labels = [label for label, _ in targets]
    if len(set(labels)) != len(labels):
        raise ValueError(f"duplicate target labels: {labels}")

    if not cmds.attributeQuery(attr_name, node=control, exists=True):
        cmds.addAttr(
            control,
            longName=attr_name,
            attributeType="enum",
            enumName=":".join(labels),
            defaultValue=default_index,
            keyable=True,
        )

    target_transforms = [t for _, t in targets]
    constraint = cmds.parentConstraint(
        *target_transforms,
        offset_group,
        maintainOffset=True,
    )[0]

    weight_attrs = cmds.parentConstraint(constraint, query=True, weightAliasList=True)
    for i, weight in enumerate(weight_attrs):
        cond = cmds.createNode(
            "condition", name=f"{control}_space_{labels[i]}_cond"
        )
        cmds.connectAttr(f"{control}.{attr_name}", f"{cond}.firstTerm")
        cmds.setAttr(f"{cond}.secondTerm", i)
        cmds.setAttr(f"{cond}.operation", 0)  # equal
        cmds.setAttr(f"{cond}.colorIfTrueR", 1.0)
        cmds.setAttr(f"{cond}.colorIfFalseR", 0.0)
        cmds.connectAttr(f"{cond}.outColorR", f"{constraint}.{weight}")

    return SpaceSwitch(
        attribute=f"{control}.{attr_name}",
        constraint=constraint,
        targets=target_transforms,
    )
