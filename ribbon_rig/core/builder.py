"""High-level ribbon rig orchestrator.

Ties together surface + follicles + bind joints + control joints + controls
in one deterministic flow and returns a :class:`RibbonRig` result that later
phases (stretch/twist/volume/edit) can extend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from ribbon_rig.config import defaults
from ribbon_rig.core.control_system import attach_controls_to_ribbon
from ribbon_rig.core.follicle_system import create_follicles
from ribbon_rig.core.joint_chain import (
    create_bind_joints,
    create_control_joints_on_surface,
)
from ribbon_rig.core.ribbon_surface import build_parametric_surface
from ribbon_rig.utils.maya_utils import ensure_group, safe_parent, undo_chunk
from ribbon_rig.utils.naming import ribbon_name


@dataclass
class RibbonRig:
    """Handles to every node in a completed ribbon rig.

    This is the return value of :func:`build_ribbon` and the input to
    :func:`ribbon_rig.core.stretch_squash.attach` etc. Kept as a plain
    dataclass so it's importable from contexts without Maya.
    """

    name: str
    side: str
    rig_group: str
    surface: str
    follicles: list[str] = field(default_factory=list)
    bind_joints: list[str] = field(default_factory=list)
    control_joints: list[str] = field(default_factory=list)
    controls: list[str] = field(default_factory=list)
    control_offsets: list[str] = field(default_factory=list)
    skin_cluster: Optional[str] = None
    stretch_handles: Optional[Any] = None  # populated by attach_stretch
    twist_handles: Optional[Any] = None    # populated by attach_twist
    volume_handles: Optional[Any] = None   # populated by attach_volume_preservation
    fk_ik_handles: Optional[Any] = None    # populated by attach_fk_ik_blend

    @property
    def divisions(self) -> int:
        return len(self.follicles)

    @property
    def master_control(self) -> Optional[str]:
        """The first control — used as the host of global attributes."""
        return self.controls[0] if self.controls else None


def _create_rig_group(name: str, side: str) -> tuple[str, str, str, str]:
    """Create the top-level ``*_rig`` transform and its four child groups.

    Returns ``(rig, surface_grp, follicle_grp, controls_grp)``.
    """
    rig = ensure_group(ribbon_name(side, name, "rig"))
    surface_grp = ensure_group(f"{rig}|{ribbon_name(side, name, 'surface')}_grp", parent=rig)
    follicle_grp = ensure_group(f"{rig}|{ribbon_name(side, name, 'foll')}_grp", parent=rig)
    controls_grp = ensure_group(f"{rig}|{ribbon_name(side, name, 'ctrl')}_grp", parent=rig)
    return rig, surface_grp, follicle_grp, controls_grp


def build_ribbon(
    name: str = defaults.DEFAULT_NAME,
    side: str = defaults.DEFAULT_SIDE,
    width: float = defaults.DEFAULT_WIDTH,
    length_ratio: float = defaults.DEFAULT_LENGTH_RATIO,
    divisions: int = defaults.DEFAULT_DIVISIONS,
    degree: int = defaults.DEFAULT_DEGREE,
    axis: str = defaults.DEFAULT_AXIS,
    control_joint_count: int = defaults.DEFAULT_CONTROL_JOINT_COUNT,
    control_shape: str = defaults.DEFAULT_CONTROL_SHAPE,
    control_size: Optional[float] = None,
    enable_stretch: bool = True,
    enable_twist: bool = True,
    twist_mode: str = defaults.DEFAULT_TWIST_MODE,
    enable_volume: bool = True,
    volume_intensity: float = defaults.DEFAULT_VOLUME,
    enable_fk_ik: bool = False,
    surface: Optional[str] = None,
) -> RibbonRig:
    """Build a complete parametric ribbon rig and return a :class:`RibbonRig`.

    Wraps the whole operation in a single undo chunk so the animator gets a
    clean ``Ctrl+Z``. ``enable_stretch`` and ``enable_twist`` append the
    corresponding global attributes onto the master control.

    Passing ``surface`` lets Phase 7 (selection-driven builds) hand us a
    lofted NURBS surface instead of generating a straight plane. All other
    parameters (``width``, ``axis``, ``length_ratio``) are ignored when
    ``surface`` is supplied because the surface already encodes its geometry.
    """
    # Sensible default control size is proportional to ribbon width.
    resolved_control_size = control_size if control_size is not None else max(width * 0.25, 0.1)

    with undo_chunk(f"build_ribbon[{name}]"):
        rig, surface_grp, follicle_grp, controls_grp = _create_rig_group(name, side)

        if surface is None:
            surface = build_parametric_surface(
                name=name,
                side=side,
                width=width,
                length_ratio=length_ratio,
                divisions=divisions,
                degree=degree,
                axis=axis,
            )
        safe_parent(surface, surface_grp)

        follicles = create_follicles(
            surface=surface,
            count=divisions,
            side=side,
            part=name,
            parent=follicle_grp,
        )
        bind_joints = create_bind_joints(follicles, side=side, part=name)

        control_joints = create_control_joints_on_surface(
            surface=surface,
            count=control_joint_count,
            side=side,
            part=name,
        )

        controls, offsets, skin = attach_controls_to_ribbon(
            surface=surface,
            control_joints=control_joints,
            side=side,
            part=name,
            shape=control_shape,
            size=resolved_control_size,
            controls_group=controls_grp,
        )

        ribbon = RibbonRig(
            name=name,
            side=side,
            rig_group=rig,
            surface=surface,
            follicles=follicles,
            bind_joints=bind_joints,
            control_joints=control_joints,
            controls=controls,
            control_offsets=offsets,
            skin_cluster=skin,
        )

        if enable_stretch:
            from ribbon_rig.core.stretch_squash import attach_stretch
            ribbon.stretch_handles = attach_stretch(ribbon)

        if enable_twist:
            from ribbon_rig.core.twist_system import attach_twist
            ribbon.twist_handles = attach_twist(ribbon, default_mode=twist_mode)

        if enable_volume and ribbon.stretch_handles is not None:
            from ribbon_rig.core.volume_preservation import attach_volume_preservation
            ribbon.volume_handles = attach_volume_preservation(
                ribbon,
                default_intensity=volume_intensity,
            )

        if enable_fk_ik:
            from ribbon_rig.core.fk_ik_blend import attach_fk_ik_blend
            ribbon.fk_ik_handles = attach_fk_ik_blend(ribbon)

        return ribbon
