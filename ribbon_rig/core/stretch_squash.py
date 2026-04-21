"""Drive bind-joint ``scaleX`` from the ribbon's measured arc length.

Node graph::

    ribbon NURBS ── curveFromSurfaceIso (U isoparm, V=0.5)
                           │
                           ▼
                      curveInfo.arcLength ── current length
                                            │
                                            ▼
                 multiplyDivide(op=2, divide, input2=restLength)
                                            │
                                            ▼
                                     stretchRatio
                                            │
                                            ▼
                 blendTwoAttr(0=1.0, 1=ratio, blender=master.stretch)
                                            │
                                            ▼
                              each bindJoint.scaleX

``master.stretch`` is a 0–1 attribute: 0 disables stretch, 1 enables it fully.
"""

from __future__ import annotations

from dataclasses import dataclass

from ribbon_rig.core.builder import RibbonRig
from ribbon_rig.utils.naming import ribbon_name


@dataclass
class StretchHandles:
    """Key node names created when stretch is attached. Handy for tear-down."""

    surface_iso: str
    curve_info: str
    ratio_node: str
    blend_node: str
    rest_length: float


def attach_stretch(
    rig: RibbonRig,
    stretch_attr: str = "stretch",
    iso_v_parameter: float = 0.5,
) -> StretchHandles:
    """Wire stretch/squash onto an already-built ribbon.

    The ``stretch`` slider sits on the master control. Set it to 1.0 to enable
    per-joint along-axis stretch, 0.0 to freeze the joints at rest length.

    Returns a :class:`StretchHandles` with the node names we created, so
    Phase 8's edit tab can remove or re-tune the network later.
    """
    from maya import cmds  # type: ignore

    if rig.master_control is None:
        raise ValueError("rig has no master_control — cannot attach stretch")
    if not rig.bind_joints:
        raise ValueError("rig has no bind_joints — cannot attach stretch")

    # 1. curveFromSurfaceIso — isoparmDirection=0 (U isoparm: V fixed, sweep U)
    iso_name = ribbon_name(rig.side, rig.name, "curveinfo")
    iso = cmds.createNode("curveFromSurfaceIso", name=f"{iso_name}_iso")
    cmds.setAttr(f"{iso}.isoparmDirection", 0)
    cmds.setAttr(f"{iso}.isoparmValue", float(iso_v_parameter))
    cmds.connectAttr(f"{rig.surface}.worldSpace[0]", f"{iso}.inputSurface")

    # 2. curveInfo — read arcLength
    info = cmds.createNode("curveInfo", name=f"{iso_name}_info")
    cmds.connectAttr(f"{iso}.outputCurve", f"{info}.inputCurve")

    rest_length = float(cmds.getAttr(f"{info}.arcLength"))
    if rest_length <= 0:
        raise RuntimeError(
            f"measured rest arcLength={rest_length}; cannot attach stretch"
        )

    # 3. stretchRatio = currentLength / restLength
    ratio = cmds.createNode("multiplyDivide", name=f"{iso_name}_md_ratio")
    cmds.setAttr(f"{ratio}.operation", 2)  # divide
    cmds.connectAttr(f"{info}.arcLength", f"{ratio}.input1X")
    cmds.setAttr(f"{ratio}.input2X", rest_length)

    # 4. Master control attribute (add if missing)
    _ensure_slider(rig.master_control, stretch_attr, 0.0, 1.0, 1.0)

    # 5. blendTwoAttr(0=1.0, 1=ratio, blender=master.stretch)
    blend = cmds.createNode("blendTwoAttr", name=f"{iso_name}_blend_stretch")
    cmds.setAttr(f"{blend}.input[0]", 1.0)
    cmds.connectAttr(f"{ratio}.outputX", f"{blend}.input[1]")
    cmds.connectAttr(f"{rig.master_control}.{stretch_attr}", f"{blend}.attributesBlender")

    # 6. Drive every bind joint's scaleX (along-ribbon axis in local space)
    for joint in rig.bind_joints:
        cmds.connectAttr(f"{blend}.output", f"{joint}.scaleX", force=True)

    return StretchHandles(
        surface_iso=iso,
        curve_info=info,
        ratio_node=ratio,
        blend_node=blend,
        rest_length=rest_length,
    )


def _ensure_slider(
    node: str,
    attr: str,
    minimum: float,
    maximum: float,
    default: float,
) -> str:
    """Add a clamped float attribute to ``node`` if missing."""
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
    return f"{node}.{attr}"
