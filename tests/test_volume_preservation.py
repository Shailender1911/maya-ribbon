"""Unit tests for ribbon_rig.core.volume_preservation."""

from __future__ import annotations

import pytest

from ribbon_rig.core.volume_preservation import expected_volume_scale


class TestExpectedVolumeScale:
    def test_rest_is_one(self):
        assert expected_volume_scale(1.0) == pytest.approx(1.0)

    def test_stretched_contracts(self):
        # 4x longer -> half-width
        assert expected_volume_scale(4.0) == pytest.approx(0.5)
        # 9x longer -> 1/3 width
        assert expected_volume_scale(9.0) == pytest.approx(1.0 / 3.0)

    def test_squashed_expands(self):
        # 0.25x length -> 2x width
        assert expected_volume_scale(0.25) == pytest.approx(2.0)

    def test_monotonic_decreasing(self):
        ratios = [0.25, 0.5, 1.0, 2.0, 4.0, 9.0]
        volumes = [expected_volume_scale(r) for r in ratios]
        assert volumes == sorted(volumes, reverse=True)

    def test_zero_ratio_rejected(self):
        with pytest.raises(ValueError, match="must be positive"):
            expected_volume_scale(0.0)
        with pytest.raises(ValueError, match="must be positive"):
            expected_volume_scale(-1.0)


@pytest.mark.maya
class TestAttachVolumeInMaya:
    def test_requires_stretch_handles_first(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.volume_preservation import attach_volume_preservation

        rig = build_ribbon(
            name="spine",
            divisions=5,
            control_joint_count=3,
            enable_stretch=False,
        )
        with pytest.raises(ValueError, match="attach_stretch"):
            attach_volume_preservation(rig)

    def test_volume_attribute_added_to_master(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.volume_preservation import attach_volume_preservation

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        attach_volume_preservation(rig)
        assert clean_scene.attributeQuery("volume", node=rig.master_control, exists=True)

    def test_volume_scale_contracts_when_stretched(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.volume_preservation import attach_volume_preservation

        rig = build_ribbon(name="spine", divisions=7, control_joint_count=3)
        attach_volume_preservation(rig)

        clean_scene.move(5, 0, 0, rig.controls[-1], relative=True)

        mid_joint = rig.bind_joints[len(rig.bind_joints) // 2]
        scale_y = clean_scene.getAttr(f"{mid_joint}.scaleY")
        scale_z = clean_scene.getAttr(f"{mid_joint}.scaleZ")
        assert scale_y < 1.0
        assert scale_z < 1.0
        # Full-intensity volume compensation should keep scaleY == scaleZ
        assert scale_y == pytest.approx(scale_z)

    def test_volume_can_be_disabled(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.volume_preservation import attach_volume_preservation

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        attach_volume_preservation(rig)
        clean_scene.move(5, 0, 0, rig.controls[-1], relative=True)

        clean_scene.setAttr(f"{rig.master_control}.volume", 0.0)
        for joint in rig.bind_joints:
            assert clean_scene.getAttr(f"{joint}.scaleY") == pytest.approx(1.0)
            assert clean_scene.getAttr(f"{joint}.scaleZ") == pytest.approx(1.0)
