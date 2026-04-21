"""Unit tests for ribbon_rig.core.twist_system."""

from __future__ import annotations

import pytest

from ribbon_rig.core.twist_system import twist_falloffs


class TestTwistFalloffs:
    def test_single_joint_gets_full(self):
        assert twist_falloffs(1, "uniform") == [1.0]
        assert twist_falloffs(1, "root") == [1.0]
        assert twist_falloffs(1, "tip") == [1.0]

    def test_uniform_is_linear(self):
        assert twist_falloffs(5, "uniform") == pytest.approx([0.0, 0.25, 0.5, 0.75, 1.0])

    def test_root_mode_uses_sqrt(self):
        vals = twist_falloffs(5, "root")
        assert vals[0] == pytest.approx(0.0)
        assert vals[-1] == pytest.approx(1.0)
        assert vals[1] == pytest.approx(0.5)       # sqrt(0.25)
        assert vals[2] == pytest.approx(2 ** -0.5) # sqrt(0.5)
        assert vals[3] == pytest.approx(0.75 ** 0.5)

    def test_tip_mode_uses_square(self):
        vals = twist_falloffs(5, "tip")
        assert vals[0] == pytest.approx(0.0)
        assert vals[-1] == pytest.approx(1.0)
        assert vals[1] == pytest.approx(0.0625)  # 0.25^2
        assert vals[2] == pytest.approx(0.25)    # 0.5^2

    def test_root_biased_concentrates_rotation_near_root(self):
        """A root-biased falloff must rise faster than uniform early on."""
        u = twist_falloffs(9, "uniform")
        r = twist_falloffs(9, "root")
        # Every interior falloff should be >= uniform (and strictly > at most)
        for u_v, r_v in zip(u, r):
            assert r_v >= u_v - 1e-9
        # At least one interior joint must show clearly more root twist than uniform
        assert any(r_v > u_v + 0.01 for u_v, r_v in zip(u, r))

    def test_tip_biased_concentrates_rotation_near_tip(self):
        """A tip-biased falloff must rise slower than uniform early on."""
        u = twist_falloffs(9, "uniform")
        t = twist_falloffs(9, "tip")
        for u_v, t_v in zip(u, t):
            assert t_v <= u_v + 1e-9
        assert any(t_v < u_v - 0.01 for u_v, t_v in zip(u, t))

    def test_endpoints_always_anchored(self):
        for mode in ("uniform", "root", "tip"):
            for n in (2, 3, 5, 9, 32):
                vals = twist_falloffs(n, mode)
                assert vals[0] == pytest.approx(0.0)
                assert vals[-1] == pytest.approx(1.0)

    def test_monotonic(self):
        for mode in ("uniform", "root", "tip"):
            vals = twist_falloffs(8, mode)
            assert vals == sorted(vals)

    def test_invalid_mode_rejected(self):
        with pytest.raises(ValueError, match="mode must be"):
            twist_falloffs(5, "wiggle")

    def test_invalid_count_rejected(self):
        with pytest.raises(ValueError, match="count must be"):
            twist_falloffs(0, "uniform")


# ---------------------------------------------------------------------------
# Integration (require Maya)
# ---------------------------------------------------------------------------


@pytest.mark.maya
class TestAttachTwistInMaya:
    def test_twist_attrs_added_to_master(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.twist_system import attach_twist

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        attach_twist(rig)

        master = rig.master_control
        assert clean_scene.attributeQuery("twist", node=master, exists=True)
        assert clean_scene.attributeQuery("twistMode", node=master, exists=True)

    def test_twist_drives_bind_joint_rotation_in_uniform_mode(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.twist_system import attach_twist

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        attach_twist(rig, default_mode="uniform")
        master = rig.master_control

        clean_scene.setAttr(f"{master}.twist", 90.0)
        tip_rot = clean_scene.getAttr(f"{rig.bind_joints[-1]}.rotateX")
        root_rot = clean_scene.getAttr(f"{rig.bind_joints[0]}.rotateX")
        assert tip_rot == pytest.approx(90.0, rel=1e-2)
        assert root_rot == pytest.approx(0.0, abs=1e-2)

    def test_tip_biased_mode_keeps_root_still_and_twists_tip(self, clean_scene):
        from ribbon_rig.core.builder import build_ribbon
        from ribbon_rig.core.twist_system import attach_twist

        rig = build_ribbon(name="spine", divisions=5, control_joint_count=3)
        attach_twist(rig, default_mode="uniform")
        master = rig.master_control

        clean_scene.setAttr(f"{master}.twist", 90.0)
        clean_scene.setAttr(f"{master}.twistMode", 2)  # tip
        mid_rot = clean_scene.getAttr(f"{rig.bind_joints[2]}.rotateX")
        # mid joint should have 0.5^2 * 90 = 22.5° of twist
        assert mid_rot == pytest.approx(22.5, rel=1e-2)
