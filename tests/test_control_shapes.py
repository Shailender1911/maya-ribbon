"""Unit tests for ribbon_rig.utils.control_shapes CV data.

These tests only exercise the pure-Python CV generation. The Maya build call
``create_control_curve`` is covered by the integration tests in Phase 3.
"""

from __future__ import annotations

import math

import pytest

from ribbon_rig.config.defaults import VALID_CONTROL_SHAPES
from ribbon_rig.utils.control_shapes import shape_points


class TestShapePoints:
    @pytest.mark.parametrize("shape", VALID_CONTROL_SHAPES)
    def test_every_valid_shape_has_points(self, shape: str):
        pts = shape_points(shape)
        assert len(pts) > 0
        for p in pts:
            assert isinstance(p, tuple) and len(p) == 3
            assert all(isinstance(c, (int, float)) for c in p)

    def test_unknown_shape_raises(self):
        with pytest.raises(ValueError, match="shape must be one of"):
            shape_points("hexagon")

    def test_zero_size_rejected(self):
        with pytest.raises(ValueError, match="size must be"):
            shape_points("circle", size=0)

    def test_negative_size_rejected(self):
        with pytest.raises(ValueError, match="size must be"):
            shape_points("circle", size=-1)

    def test_circle_is_closed(self):
        """First and last points should coincide so the curve closes."""
        pts = shape_points("circle")
        assert pts[0] == pts[-1]

    def test_circle_unit_radius(self):
        """All points should sit on a unit circle in the XZ plane (Y axis)."""
        pts = shape_points("circle", size=1.0)
        for x, y, z in pts:
            assert y == pytest.approx(0.0)
            assert math.hypot(x, z) == pytest.approx(1.0)

    def test_circle_scales_with_size(self):
        pts = shape_points("circle", size=3.5)
        for x, _, z in pts:
            assert math.hypot(x, z) == pytest.approx(3.5)

    def test_square_is_flat_in_XZ(self):
        for x, y, z in shape_points("square"):
            assert y == 0.0

    def test_square_is_closed(self):
        pts = shape_points("square")
        assert pts[0] == pts[-1]

    def test_cube_covers_8_corners(self):
        """The cube polyline must visit every ±1 corner at least once."""
        pts = set(shape_points("cube", size=1.0))
        for x in (-1.0, 1.0):
            for y in (-1.0, 1.0):
                for z in (-1.0, 1.0):
                    assert (x, y, z) in pts, f"missing corner {(x, y, z)}"

    def test_sphere_has_three_axes(self):
        """Sphere = three orthogonal circles concatenated."""
        pts = shape_points("sphere", size=1.0)
        segs = 16
        expected_per_circle = segs + 1
        assert len(pts) == expected_per_circle * 3

    def test_arrow_tip_at_positive_z(self):
        pts = shape_points("arrow", size=1.0)
        max_z = max(p[2] for p in pts)
        assert max_z == pytest.approx(1.2)
