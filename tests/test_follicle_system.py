"""Unit tests for ribbon_rig.core.follicle_system.

Parameter calculations are pure and testable; follicle creation is Maya-gated.
"""

from __future__ import annotations

import pytest

from ribbon_rig.core.follicle_system import follicle_parameter_values


class TestFollicleParameterValues:
    def test_single_follicle_sits_at_centre(self):
        assert follicle_parameter_values(1) == [0.5]

    def test_edge_bounded_starts_at_zero_ends_at_one(self):
        values = follicle_parameter_values(5, edge_bounded=True)
        assert values[0] == 0.0
        assert values[-1] == 1.0
        assert len(values) == 5

    def test_edge_bounded_is_evenly_spaced(self):
        values = follicle_parameter_values(5, edge_bounded=True)
        assert values == [0.0, 0.25, 0.5, 0.75, 1.0]

    def test_not_edge_bounded_places_at_patch_centres(self):
        values = follicle_parameter_values(5, edge_bounded=False)
        assert values == pytest.approx([0.1, 0.3, 0.5, 0.7, 0.9])

    @pytest.mark.parametrize("count", [2, 3, 4, 8, 16])
    def test_count_produces_requested_number(self, count: int):
        assert len(follicle_parameter_values(count)) == count

    def test_values_are_monotonic(self):
        values = follicle_parameter_values(12)
        assert values == sorted(values)

    def test_values_are_within_unit_interval(self):
        for v in follicle_parameter_values(8, edge_bounded=True):
            assert 0.0 <= v <= 1.0
        for v in follicle_parameter_values(8, edge_bounded=False):
            assert 0.0 <= v <= 1.0

    def test_invalid_count_rejected(self):
        with pytest.raises(ValueError, match="count must be"):
            follicle_parameter_values(0)
        with pytest.raises(ValueError, match="count must be"):
            follicle_parameter_values(-3)


# ---------------------------------------------------------------------------
# Integration tests (require Maya)
# ---------------------------------------------------------------------------


@pytest.mark.maya
class TestCreateFolliclesInMaya:
    def test_follicle_count_matches_request(self, clean_scene):
        from ribbon_rig.core.ribbon_surface import build_parametric_surface
        from ribbon_rig.core.follicle_system import create_follicles

        surface = build_parametric_surface(name="spine", divisions=8)
        follicles = create_follicles(surface, count=8)
        assert len(follicles) == 8
        for f in follicles:
            assert clean_scene.objExists(f)
            shapes = clean_scene.listRelatives(f, shapes=True) or []
            assert any(clean_scene.nodeType(s) == "follicle" for s in shapes)

    def test_follicle_u_values_are_edge_bounded(self, clean_scene):
        from ribbon_rig.core.ribbon_surface import build_parametric_surface
        from ribbon_rig.core.follicle_system import create_follicles, parameter_u_of

        surface = build_parametric_surface(name="spine", divisions=5)
        follicles = create_follicles(surface, count=5, edge_bounded=True)
        u_values = [parameter_u_of(f) for f in follicles]
        assert u_values[0] == pytest.approx(0.0)
        assert u_values[-1] == pytest.approx(1.0)
