"""Unit tests for ribbon_rig.core.joint_chain."""

from __future__ import annotations

import pytest

from ribbon_rig.core.joint_chain import _evenly_spaced


class TestEvenlySpaced:
    def test_three_joints_are_root_mid_tip(self):
        assert _evenly_spaced(3) == [0.0, 0.5, 1.0]

    def test_five_joints(self):
        assert _evenly_spaced(5) == [0.0, 0.25, 0.5, 0.75, 1.0]

    def test_two_joints_are_endpoints(self):
        assert _evenly_spaced(2) == [0.0, 1.0]

    def test_one_joint_rejected(self):
        with pytest.raises(ValueError, match="count must be"):
            _evenly_spaced(1)

    def test_zero_joints_rejected(self):
        with pytest.raises(ValueError, match="count must be"):
            _evenly_spaced(0)


# ---------------------------------------------------------------------------
# Integration tests (require Maya)
# ---------------------------------------------------------------------------


@pytest.mark.maya
class TestCreateBindJointsInMaya:
    def test_one_joint_per_follicle(self, clean_scene):
        from ribbon_rig.core.ribbon_surface import build_parametric_surface
        from ribbon_rig.core.follicle_system import create_follicles
        from ribbon_rig.core.joint_chain import create_bind_joints

        surface = build_parametric_surface(name="spine", divisions=5)
        follicles = create_follicles(surface, count=5)
        joints = create_bind_joints(follicles, part="spine")
        assert len(joints) == 5
        for j, f in zip(joints, follicles):
            assert clean_scene.objExists(j)
            parent = clean_scene.listRelatives(j, parent=True)[0]
            assert parent == f

    def test_joint_translations_are_zeroed(self, clean_scene):
        from ribbon_rig.core.ribbon_surface import build_parametric_surface
        from ribbon_rig.core.follicle_system import create_follicles
        from ribbon_rig.core.joint_chain import create_bind_joints

        surface = build_parametric_surface(name="spine", divisions=3)
        follicles = create_follicles(surface, count=3)
        joints = create_bind_joints(follicles, part="spine")
        for j in joints:
            t = clean_scene.getAttr(f"{j}.translate")[0]
            assert t == pytest.approx((0, 0, 0))


@pytest.mark.maya
class TestCreateControlJointsOnSurface:
    def test_three_control_joints_span_surface(self, clean_scene):
        from ribbon_rig.core.ribbon_surface import build_parametric_surface
        from ribbon_rig.core.joint_chain import create_control_joints_on_surface

        surface = build_parametric_surface(name="spine", divisions=5)
        joints = create_control_joints_on_surface(surface, count=3, part="spine")
        assert len(joints) == 3
        positions = [
            clean_scene.xform(j, query=True, worldSpace=True, translation=True)
            for j in joints
        ]
        # Root and tip should be at opposite ends of the surface width
        assert positions[0] != positions[-1]
