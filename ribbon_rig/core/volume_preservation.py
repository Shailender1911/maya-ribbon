"""Cross-section volume preservation driven by the stretch network.

A rubber hose that gets longer should get thinner (and vice versa). We fake
that with a classic squash-and-stretch compensation:

::

    stretchRatio = currentLength / restLength        (from attach_stretch)
    volumeScale  = 1 / sqrt(stretchRatio)
    scaleY = mix(1.0, volumeScale, master.volume)
    scaleZ = mix(1.0, volumeScale, master.volume)

``master.volume`` is a 0–1 slider that controls intensity (0 = no
compensation, 1 = physically plausible). Setting it to 0 is the fastest way
to toggle volume off without touching any node connections.

**Must be called after** :func:`ribbon_rig.core.stretch_squash.attach_stretch`
so we can tap into the existing ``stretchRatio`` multiply-divide node — no
point measuring arc length twice.
"""

from __future__ import annotations

from dataclasses import dataclass

from ribbon_rig.core.builder import RibbonRig
from ribbon_rig.utils.naming import ribbon_name


@dataclass
class VolumeHandles:
    """References to the nodes Phase 6 created, for later tear-down."""

    sqrt_node: str
    inverse_node: str
    blend_node: str


def attach_volume_preservation(
    rig: RibbonRig,
    intensity_attr: str = "volume",
    default_intensity: float = 1.0,
) -> VolumeHandles:
    """Wire cross-section volume preservation onto an already-stretched rig."""
    from maya import cmds  # type: ignore

    if rig.stretch_handles is None:
        raise ValueError(
            "attach_volume_preservation requires attach_stretch to have run first"
        )
    if not rig.bind_joints:
        raise ValueError("rig has no bind_joints — cannot attach volume")
    if rig.master_control is None:
        raise ValueError("rig has no master_control — cannot attach volume")

    ratio_node = rig.stretch_handles.ratio_node  # outputX is stretchRatio
    base_name = ribbon_name(rig.side, rig.name, "md") + "_vol"

    # sqrtStretch = stretchRatio ** 0.5      (Maya multiplyDivide op=3 is Power)
    sqrt_node = cmds.createNode("multiplyDivide", name=f"{base_name}_sqrt")
    cmds.setAttr(f"{sqrt_node}.operation", 3)
    cmds.connectAttr(f"{ratio_node}.outputX", f"{sqrt_node}.input1X")
    cmds.setAttr(f"{sqrt_node}.input2X", 0.5)

    # volumeScale = 1 / sqrtStretch          (Maya multiplyDivide op=2 is Divide)
    inverse_node = cmds.createNode("multiplyDivide", name=f"{base_name}_inv")
    cmds.setAttr(f"{inverse_node}.operation", 2)
    cmds.setAttr(f"{inverse_node}.input1X", 1.0)
    cmds.connectAttr(f"{sqrt_node}.outputX", f"{inverse_node}.input2X")

    _ensure_float(rig.master_control, intensity_attr, 0.0, 1.0, default_intensity)

    # blended = mix(1.0, volumeScale, master.volume)
    blend_node = cmds.createNode("blendTwoAttr", name=f"{base_name}_blend")
    cmds.setAttr(f"{blend_node}.input[0]", 1.0)
    cmds.connectAttr(f"{inverse_node}.outputX", f"{blend_node}.input[1]")
    cmds.connectAttr(
        f"{rig.master_control}.{intensity_attr}",
        f"{blend_node}.attributesBlender",
    )

    for joint in rig.bind_joints:
        cmds.connectAttr(f"{blend_node}.output", f"{joint}.scaleY", force=True)
        cmds.connectAttr(f"{blend_node}.output", f"{joint}.scaleZ", force=True)

    return VolumeHandles(
        sqrt_node=sqrt_node,
        inverse_node=inverse_node,
        blend_node=blend_node,
    )


def expected_volume_scale(stretch_ratio: float) -> float:
    """Return the cross-section scale factor that preserves rubber-hose volume.

    Pure helper so unit tests (and docs) can assert the math without touching
    Maya.

    - stretch_ratio=1 (at rest)   -> 1.0
    - stretch_ratio=4 (4x longer) -> 0.5   (half-width)
    - stretch_ratio=0.25 (squashed) -> 2.0 (double-width)
    """
    if stretch_ratio <= 0:
        raise ValueError(f"stretch_ratio must be positive, got {stretch_ratio!r}")
    return stretch_ratio ** -0.5


def _ensure_float(
    node: str,
    attr: str,
    minimum: float,
    maximum: float,
    default: float,
) -> None:
    from maya import cmds  # type: ignore

    if not cmds.attributeQuery(attr, node=node, exists=True):
        cmds.addAttr(
            node,
            longName=attr,
            attributeType="double",
            minValue=minimum,
            maxValue=maximum,
            defaultValue=default,
            keyable=True,
        )
