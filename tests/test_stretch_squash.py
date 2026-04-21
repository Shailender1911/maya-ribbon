"""Unit tests for ribbon_rig.core.stretch_squash."""

from __future__ import annotations

import pytest

from ribbon_rig.core.stretch_squash import StretchHandles


def test_stretch_handles_dataclass_fields():
    """Smoke test that the dataclass fields we advertise actually exist."""
    fields = StretchHandles.__dataclass_fields__
    assert {"surface_iso", "curve_info", "ratio_node", "blend_node", "rest_length"} <= set(fields)


@pytest.mark.maya
class TestAttachStretchInMaya:
    def test_stretch_attribute_added_to_master(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.stretch_squash import attach_stretch

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        attach_stretch(rig)
        assert clean_scene.attributeQuery("stretch", node=rig.master_control, exists=True)
        assert clean_scene.getAttr(f"{rig.master_control}.stretch") == 1.0

    def test_stretch_ratio_is_one_at_rest(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.stretch_squash import attach_stretch

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        handles = attach_stretch(rig)
        rest = handles.rest_length
        current = clean_scene.getAttr(f"{handles.curve_info}.arcLength")
        assert current == pytest.approx(rest, rel=1e-3)

        for joint in rig.bind_joints:
            scale_x = clean_scene.getAttr(f"{joint}.scaleX")
            assert scale_x == pytest.approx(1.0, rel=1e-3)

    def test_moving_tip_stretches_bind_joint_scale(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.stretch_squash import attach_stretch

        rig = build_ribbon(name="spine", divisions=7, control_joint_count=3)
        attach_stretch(rig)

        tip = rig.controls[-1]
        clean_scene.move(5, 0, 0, tip, relative=True)

        mid_joint = rig.bind_joints[len(rig.bind_joints) // 2]
        assert clean_scene.getAttr(f"{mid_joint}.scaleX") > 1.0

    def test_stretch_can_be_disabled(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.stretch_squash import attach_stretch

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        attach_stretch(rig)
        clean_scene.move(5, 0, 0, rig.controls[-1], relative=True)

        clean_scene.setAttr(f"{rig.master_control}.stretch", 0.0)
        for joint in rig.bind_joints:
            assert clean_scene.getAttr(f"{joint}.scaleX") == pytest.approx(1.0, rel=1e-3)
