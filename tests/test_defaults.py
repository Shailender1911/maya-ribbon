"""Unit tests for ribbon_rig.config.defaults."""

from __future__ import annotations

from ribbon_rig.config import defaults


def test_axis_default_is_valid():
    assert defaults.DEFAULT_AXIS in defaults.VALID_AXES


def test_orientation_default_is_valid():
    assert defaults.DEFAULT_ORIENTATION in defaults.VALID_ORIENTATIONS


def test_control_shape_default_is_valid():
    assert defaults.DEFAULT_CONTROL_SHAPE in defaults.VALID_CONTROL_SHAPES


def test_twist_mode_default_is_valid():
    assert defaults.DEFAULT_TWIST_MODE in defaults.VALID_TWIST_MODES


def test_divisions_is_positive():
    assert defaults.DEFAULT_DIVISIONS > 0


def test_control_joint_count_at_least_two():
    # root + tip are the minimum meaningful control count
    assert defaults.DEFAULT_CONTROL_JOINT_COUNT >= 2


def test_colour_indices_are_valid_maya_range():
    for idx in (
        defaults.DEFAULT_CONTROL_COLOR_ROOT,
        defaults.DEFAULT_CONTROL_COLOR_MID,
        defaults.DEFAULT_CONTROL_COLOR_TIP,
    ):
        assert 0 <= idx <= 31
