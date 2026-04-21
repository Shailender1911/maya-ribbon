"""Unit tests for Phase 8 — space switching, FK/IK blend, and the edit tab."""

from __future__ import annotations

import pytest

from ribbon_rig.core.fk_ik_blend import FkIkHandles
from ribbon_rig.core.space_switch import SpaceSwitch


class TestDataclasses:
    """Smoke-level — fail loudly if the dataclass contract drifts."""

    def test_space_switch_fields(self):
        fields = SpaceSwitch.__dataclass_fields__
        assert set(fields) == {"attribute", "constraint", "targets"}

    def test_fk_ik_fields(self):
        fields = FkIkHandles.__dataclass_fields__
        assert set(fields) == {"blend_attr", "ik_target", "constraint", "reverse_node"}


@pytest.mark.maya
class TestSpaceSwitchInMaya:
    def test_enum_attribute_added(self, clean_scene):
        from ribbon_rig.core.space_switch import build_space_switch

        ctrl = clean_scene.circle(name="root_ctrl", ch=False)[0]
        off = clean_scene.group(ctrl, name="root_offset")
        world = clean_scene.spaceLocator(name="world_target")[0]
        hips = clean_scene.spaceLocator(name="hips_target")[0]

        switch = build_space_switch(
            control=ctrl,
            offset_group=off,
            targets=[("world", world), ("hips", hips)],
            default_index=0,
        )

        assert clean_scene.attributeQuery("space", node=ctrl, exists=True)
        assert switch.attribute == f"{ctrl}.space"
        assert clean_scene.objExists(switch.constraint)

    def test_duplicate_labels_rejected(self, clean_scene):
        from ribbon_rig.core.space_switch import build_space_switch

        ctrl = clean_scene.circle(name="root_ctrl", ch=False)[0]
        off = clean_scene.group(ctrl, name="root_offset")
        a = clean_scene.spaceLocator(name="a")[0]
        b = clean_scene.spaceLocator(name="b")[0]
        with pytest.raises(ValueError, match="duplicate target labels"):
            build_space_switch(ctrl, off, [("world", a), ("world", b)])


@pytest.mark.maya
class TestFkIkBlendInMaya:
    def test_noop_on_two_control_rig(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.fk_ik_blend import attach_fk_ik_blend

        rig = build_ribbon(name="spine", divisions=4, control_joint_count=2)
        handles = attach_fk_ik_blend(rig)
        assert handles is None

    def test_attach_on_three_control_rig(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.fk_ik_blend import attach_fk_ik_blend

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        handles = attach_fk_ik_blend(rig)
        assert handles is not None
        assert clean_scene.attributeQuery("fkIk", node=rig.master_control, exists=True)
        assert clean_scene.getAttr(f"{rig.master_control}.fkIk") == 0.0
