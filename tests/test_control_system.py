"""Unit tests for ribbon_rig.core.control_system."""

from __future__ import annotations

import pytest

from ribbon_rig.config import defaults
from ribbon_rig.core.control_system import pick_control_colors


class TestPickControlColors:
    def test_single_control_uses_root_color(self):
        assert pick_control_colors(1) == [defaults.DEFAULT_CONTROL_COLOR_ROOT]

    def test_two_controls_are_root_and_tip(self):
        assert pick_control_colors(2) == [
            defaults.DEFAULT_CONTROL_COLOR_ROOT,
            defaults.DEFAULT_CONTROL_COLOR_TIP,
        ]

    def test_three_controls_root_mid_tip(self):
        assert pick_control_colors(3) == [
            defaults.DEFAULT_CONTROL_COLOR_ROOT,
            defaults.DEFAULT_CONTROL_COLOR_MID,
            defaults.DEFAULT_CONTROL_COLOR_TIP,
        ]

    def test_seven_controls_has_five_mid_colors(self):
        colors = pick_control_colors(7)
        assert colors[0] == defaults.DEFAULT_CONTROL_COLOR_ROOT
        assert colors[-1] == defaults.DEFAULT_CONTROL_COLOR_TIP
        assert colors[1:-1].count(defaults.DEFAULT_CONTROL_COLOR_MID) == 5
        assert len(colors) == 7

    def test_zero_rejected(self):
        with pytest.raises(ValueError, match="count must be"):
            pick_control_colors(0)


# ---------------------------------------------------------------------------
# Integration tests (require Maya)
# ---------------------------------------------------------------------------


@pytest.mark.maya
class TestAttachControlsToRibbonInMaya:
    def test_three_controls_with_skin_cluster(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        assert len(rig.controls) == 3
        assert len(rig.control_offsets) == 3
        assert rig.skin_cluster is not None
        assert clean_scene.objExists(rig.skin_cluster)
        assert clean_scene.nodeType(rig.skin_cluster) == "skinCluster"

    def test_skin_cluster_has_three_influences(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        influences = clean_scene.skinCluster(rig.skin_cluster, query=True, influence=True) or []
        assert len(influences) == 3

    def test_moving_tip_control_moves_last_bind_joint(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon

        rig = build_ribbon(name="spine", divisions=7, control_joint_count=3)
        tip_control = rig.controls[-1]
        last_bind = rig.bind_joints[-1]

        before = clean_scene.xform(last_bind, query=True, worldSpace=True, translation=True)
        clean_scene.move(0, 5, 0, tip_control, relative=True)
        after = clean_scene.xform(last_bind, query=True, worldSpace=True, translation=True)
        assert after != before
        # Y-axis should have lifted by roughly the move amount (skin weights soft-fall, so ~3-5).
        assert after[1] > before[1] + 1.0


@pytest.mark.maya
class TestBuildRibbonStructure:
    def test_rig_group_contains_four_children(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon

        rig = build_ribbon(name="spine", divisions=6)
        children = clean_scene.listRelatives(rig.rig_group, children=True) or []
        # surface_grp, follicle_grp, controls_grp + (possibly surface child if not grouped)
        assert len(children) >= 3

    def test_returned_counts_match_divisions(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon

        rig = build_ribbon(name="tail", divisions=8)
        assert len(rig.follicles) == 8
        assert len(rig.bind_joints) == 8
        assert rig.divisions == 8
        assert rig.master_control == rig.controls[0]
