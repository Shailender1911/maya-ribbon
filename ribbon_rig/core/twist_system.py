"""Distribute a single master ``twist`` angle across the bind joints.

Per-joint node graph::

    master.twistMode (enum: uniform=0 / root=1 / tip=2)
                 │
                 ▼
           choice.input[0..2]          <- falloff lookup per joint
                 │
                 ▼
        multiplyDivide (choice.output * master.twist)
                                            │
                                            ▼
                              bindJoint.rotateX  (along-ribbon axis)

Falloff curves (``t`` = joint's normalised position root→tip in ``[0, 1]``):

=====================  =================================
Mode                   Falloff formula
=====================  =================================
``uniform``            ``t``           (linear)
``root`` (root-biased) ``sqrt(t)``    (concave — root turns fast)
``tip``  (tip-biased)  ``t ** 2``     (convex — tip whips)
=====================  =================================

Root-biased: rotation is concentrated near the root; the tip follows. Good
for slow, heavy-base twist like a trunk.

Tip-biased: the root stays almost straight; the tip spins fast. Good for
whip-like tails or tentacles.
"""

from __future__ import annotations

from dataclasses import dataclass

from ribbon_rig.config import defaults
from ribbon_rig.core.builder import RibbonRig
from ribbon_rig.utils.naming import ribbon_name


_MODE_INDEX: dict[str, int] = {"uniform": 0, "root": 1, "tip": 2}


def twist_falloffs(count: int, mode: str) -> list[float]:
    """Return the per-joint falloff weights for ``mode``. Pure function.

    - ``uniform`` -> linear ramp ``[0, ..., 1]``
    - ``root`` -> ``sqrt(t)`` (rotation concentrated near root)
    - ``tip`` -> ``t**2`` (rotation concentrated near tip)
    """
    if count < 1:
        raise ValueError(f"count must be >= 1, got {count!r}")
    if mode not in defaults.VALID_TWIST_MODES:
        raise ValueError(
            f"mode must be one of {defaults.VALID_TWIST_MODES}, got {mode!r}"
        )
    if count == 1:
        return [1.0]

    ts = [i / (count - 1) for i in range(count)]
    if mode == "uniform":
        return ts
    if mode == "root":
        return [t ** 0.5 for t in ts]
    # tip
    return [t ** 2 for t in ts]


@dataclass
class TwistHandles:
    twist_attr: str
    mode_attr: str
    choice_nodes: list[str]
    multiply_nodes: list[str]


def attach_twist(
    rig: RibbonRig,
    twist_attr: str = "twist",
    mode_attr: str = "twistMode",
    default_mode: str = defaults.DEFAULT_TWIST_MODE,
) -> TwistHandles:
    """Wire a live twist-distribution network onto an existing ribbon rig."""
    from maya import cmds  # type: ignore

    if rig.master_control is None:
        raise ValueError("rig has no master_control — cannot attach twist")
    if not rig.bind_joints:
        raise ValueError("rig has no bind_joints — cannot attach twist")
    if default_mode not in _MODE_INDEX:
        raise ValueError(f"default_mode must be a valid twist mode, got {default_mode!r}")

    master = rig.master_control
    _ensure_float(master, twist_attr, default=0.0)
    _ensure_enum(master, mode_attr, enum_names=list(_MODE_INDEX), default=_MODE_INDEX[default_mode])

    n = len(rig.bind_joints)
    falloffs = {m: twist_falloffs(n, m) for m in _MODE_INDEX}

    choice_nodes: list[str] = []
    md_nodes: list[str] = []
    for i, joint in enumerate(rig.bind_joints):
        choice_name = ribbon_name(rig.side, rig.name, "cnd", i) + "_twistCh"
        choice = cmds.createNode("choice", name=choice_name)
        for mode, idx in _MODE_INDEX.items():
            cmds.setAttr(f"{choice}.input[{idx}]", float(falloffs[mode][i]))
        cmds.connectAttr(f"{master}.{mode_attr}", f"{choice}.selector")

        md_name = ribbon_name(rig.side, rig.name, "md", i) + "_twist"
        md = cmds.createNode("multiplyDivide", name=md_name)
        cmds.setAttr(f"{md}.operation", 1)  # multiply
        cmds.connectAttr(f"{master}.{twist_attr}", f"{md}.input1X")
        cmds.connectAttr(f"{choice}.output", f"{md}.input2X")
        cmds.connectAttr(f"{md}.outputX", f"{joint}.rotateX", force=True)

        choice_nodes.append(choice)
        md_nodes.append(md)

    return TwistHandles(
        twist_attr=f"{master}.{twist_attr}",
        mode_attr=f"{master}.{mode_attr}",
        choice_nodes=choice_nodes,
        multiply_nodes=md_nodes,
    )


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _ensure_float(node: str, attr: str, default: float = 0.0) -> None:
    from maya import cmds  # type: ignore

    if not cmds.attributeQuery(attr, node=node, exists=True):
        cmds.addAttr(node, longName=attr, attributeType="double", defaultValue=default, keyable=True)


def _ensure_enum(node: str, attr: str, enum_names: list[str], default: int = 0) -> None:
    from maya import cmds  # type: ignore

    if not cmds.attributeQuery(attr, node=node, exists=True):
        cmds.addAttr(
            node,
            longName=attr,
            attributeType="enum",
            enumName=":".join(enum_names),
            defaultValue=default,
            keyable=True,
        )
