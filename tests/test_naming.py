"""Unit tests for ribbon_rig.utils.naming (pure Python — no Maya required)."""

from __future__ import annotations

import pytest

from ribbon_rig.utils.naming import (
    VALID_SIDES,
    VALID_TYPES,
    indexed_names,
    ribbon_name,
    unique_name,
)


class TestRibbonName:
    def test_basic(self):
        assert ribbon_name("C", "spine", "bind") == "C_spine_bind"

    def test_with_index(self):
        assert ribbon_name("L", "upperArm", "bind", 3) == "L_upperArm_bind_03"

    def test_index_zero_padded_two_digits(self):
        assert ribbon_name("C", "tail", "foll", 0).endswith("_00")
        assert ribbon_name("C", "tail", "foll", 99).endswith("_99")

    def test_invalid_side(self):
        with pytest.raises(ValueError, match="side must be one of"):
            ribbon_name("Z", "spine", "bind")

    def test_invalid_type(self):
        with pytest.raises(ValueError, match="node_type must be one of"):
            ribbon_name("C", "spine", "nonsense")

    def test_empty_part(self):
        with pytest.raises(ValueError, match="part must be"):
            ribbon_name("C", "", "bind")

    def test_part_with_underscore_rejected(self):
        with pytest.raises(ValueError, match="part must be"):
            ribbon_name("C", "upper_arm", "bind")

    def test_part_with_whitespace_rejected(self):
        with pytest.raises(ValueError, match="part must be"):
            ribbon_name("C", " spine ", "bind")

    def test_negative_index_rejected(self):
        with pytest.raises(ValueError, match="index must be"):
            ribbon_name("C", "spine", "bind", -1)

    @pytest.mark.parametrize("side", sorted(VALID_SIDES))
    def test_all_sides_accepted(self, side: str):
        assert ribbon_name(side, "spine", "bind").startswith(f"{side}_")

    def test_contains_some_expected_types(self):
        # Sanity check that the list stays sensible during refactors
        expected = {"ribbon", "surface", "follicle", "bind", "ctrl", "skin"}
        assert expected <= VALID_TYPES


class TestUniqueName:
    def test_returns_base_when_free(self):
        assert unique_name("C_spine_ribbon", set()) == "C_spine_ribbon"

    def test_appends_suffix_when_taken(self):
        existing = {"C_spine_ribbon"}
        assert unique_name("C_spine_ribbon", existing) == "C_spine_ribbon_01"

    def test_increments_until_free(self):
        existing = {
            "C_spine_ribbon",
            "C_spine_ribbon_01",
            "C_spine_ribbon_02",
        }
        assert unique_name("C_spine_ribbon", existing) == "C_spine_ribbon_03"


class TestIndexedNames:
    def test_count_zero_returns_empty(self):
        assert indexed_names("C", "spine", "bind", 0) == []

    def test_default_start(self):
        names = indexed_names("C", "tail", "bind", 3)
        assert names == ["C_tail_bind_00", "C_tail_bind_01", "C_tail_bind_02"]

    def test_custom_start(self):
        names = indexed_names("L", "finger", "bind", 2, start=5)
        assert names == ["L_finger_bind_05", "L_finger_bind_06"]

    def test_negative_count_rejected(self):
        with pytest.raises(ValueError, match="count must be"):
            indexed_names("C", "spine", "bind", -1)
