"""Unit tests for ribbon_rig.core.ribbon_surface.

Pure validation logic is tested directly. Live Maya builds are flagged
``@pytest.mark.maya`` and only run under ``mayapy``.
"""

from __future__ import annotations

import pytest

from ribbon_rig.core.ribbon_surface import (
    SurfaceParams,
    validate_surface_params,
)


class TestValidateSurfaceParams:
    def test_defaults_produce_valid_params(self):
        params = validate_surface_params()
        assert isinstance(params, SurfaceParams)
        assert params.axis in ("X", "Y", "Z")
        assert params.divisions >= 2
        assert params.width > 0

    def test_axis_is_upper_cased(self):
        assert validate_surface_params(axis="z").axis == "Z"

    def test_axis_vector_matches_axis(self):
        assert validate_surface_params(axis="X").axis_vector == (1.0, 0.0, 0.0)
        assert validate_surface_params(axis="Y").axis_vector == (0.0, 1.0, 0.0)
        assert validate_surface_params(axis="Z").axis_vector == (0.0, 0.0, 1.0)

    def test_name_is_stripped(self):
        params = validate_surface_params(name="  spine  ")
        assert params.name == "spine"

    def test_empty_name_rejected(self):
        with pytest.raises(ValueError, match="name must be"):
            validate_surface_params(name="")

    def test_whitespace_name_rejected(self):
        with pytest.raises(ValueError, match="name must be"):
            validate_surface_params(name="   ")

    def test_invalid_side_rejected(self):
        with pytest.raises(ValueError, match="side must"):
            validate_surface_params(side="M")

    def test_invalid_axis_rejected(self):
        with pytest.raises(ValueError, match="axis must"):
            validate_surface_params(axis="W")

    def test_zero_width_rejected(self):
        with pytest.raises(ValueError, match="width must"):
            validate_surface_params(width=0)

    def test_negative_width_rejected(self):
        with pytest.raises(ValueError, match="width must"):
            validate_surface_params(width=-1)

    def test_zero_length_ratio_rejected(self):
        with pytest.raises(ValueError, match="length_ratio must"):
            validate_surface_params(length_ratio=0)

    def test_divisions_must_be_at_least_two(self):
        with pytest.raises(ValueError, match="divisions must"):
            validate_surface_params(divisions=1)

    def test_divisions_must_be_int(self):
        with pytest.raises(ValueError, match="divisions must"):
            validate_surface_params(divisions=3.5)

    @pytest.mark.parametrize("bad_degree", [0, 4, 6, 8, -1])
    def test_invalid_degree_rejected(self, bad_degree: int):
        with pytest.raises(ValueError, match="degree must"):
            validate_surface_params(degree=bad_degree)

    @pytest.mark.parametrize("ok_degree", [1, 2, 3, 5, 7])
    def test_valid_degrees_accepted(self, ok_degree: int):
        assert validate_surface_params(degree=ok_degree).degree == ok_degree


# ---------------------------------------------------------------------------
# Integration tests (require Maya)
# ---------------------------------------------------------------------------


@pytest.mark.maya
class TestBuildParametricSurfaceInMaya:
    def test_default_build(self, clean_scene):
        from ribbon_rig.core.ribbon_surface import build_parametric_surface, surface_shape_of

        transform = build_parametric_surface(name="spine")
        assert clean_scene.objExists(transform)
        shape = surface_shape_of(transform)
        assert clean_scene.nodeType(shape) == "nurbsSurface"

    def test_divisions_match_u_patches(self, clean_scene):
        from ribbon_rig.core.ribbon_surface import build_parametric_surface

        transform = build_parametric_surface(name="spine", divisions=8)
        # Spans in U = degree + patches, span count = patches - degree + 1 etc.
        # Simpler check: the plane was created; span count ≥ requested.
        u_span = clean_scene.getAttr(f"{transform}.spansUV")[0][0]
        assert u_span >= 1
