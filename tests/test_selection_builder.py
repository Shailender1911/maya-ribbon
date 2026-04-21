"""Unit tests for ribbon_rig.core.selection_builder."""

from __future__ import annotations

import pytest

from ribbon_rig.core.selection_builder import (
    grouped_edges_by_mesh,
    offset_vector_for_axis,
)
from ribbon_rig.utils.selection_utils import SelectionError


class TestGroupedEdgesByMesh:
    def test_single_mesh(self):
        edges = ["pCube1.e[0]", "pCube1.e[1]", "pCube1.e[4:7]"]
        groups = grouped_edges_by_mesh(edges)
        assert list(groups) == ["pCube1"]
        assert groups["pCube1"] == edges

    def test_multiple_meshes_preserve_order(self):
        edges = ["a.e[0]", "b.e[5]", "a.e[1]", "c.e[2]"]
        groups = grouped_edges_by_mesh(edges)
        assert list(groups) == ["a", "b", "c"]
        assert groups["a"] == ["a.e[0]", "a.e[1]"]
        assert groups["b"] == ["b.e[5]"]
        assert groups["c"] == ["c.e[2]"]

    def test_long_path_strings(self):
        edges = ["|foo|bar|pPlane1.e[0]", "|foo|bar|pPlane1.e[3]"]
        groups = grouped_edges_by_mesh(edges)
        assert list(groups.keys()) == ["|foo|bar|pPlane1"]

    def test_rejects_non_edge(self):
        with pytest.raises(SelectionError, match="is not a mesh edge"):
            grouped_edges_by_mesh(["pCube1", "pCube1.f[0]"])

    def test_empty_input(self):
        assert grouped_edges_by_mesh([]) == {}


class TestOffsetVectorForAxis:
    @pytest.mark.parametrize(
        "axis,width,expected",
        [
            ("X", 2.5, (2.5, 0.0, 0.0)),
            ("y", 1.0, (0.0, 1.0, 0.0)),
            ("Z", 5.0, (0.0, 0.0, 5.0)),
        ],
    )
    def test_axis_resolves_to_vector(self, axis, width, expected):
        assert offset_vector_for_axis(axis, width) == expected

    def test_invalid_axis(self):
        with pytest.raises(ValueError, match="axis must be X/Y/Z"):
            offset_vector_for_axis("W", 1.0)

    def test_zero_or_negative_width_rejected(self):
        with pytest.raises(ValueError, match="width must be > 0"):
            offset_vector_for_axis("Z", 0.0)
        with pytest.raises(ValueError, match="width must be > 0"):
            offset_vector_for_axis("Z", -2.0)


# ---------------------------------------------------------------------------
# Integration (require Maya)
# ---------------------------------------------------------------------------


@pytest.mark.maya
class TestBuildFromSelectionInMaya:
    def test_build_ribbon_from_edge_loop(self, clean_scene):
        from ribbon_rig.core.selection_builder import build_ribbon_from_selection

        plane = clean_scene.polyPlane(w=10, h=2, sx=10, sy=1, ch=False)[0]
        edges = clean_scene.ls(f"{plane}.e[0:9]", flatten=True)  # one long edge loop

        rig = build_ribbon_from_selection(
            edges=edges,
            name="spine",
            divisions=6,
            control_joint_count=3,
            width=2.0,
            offset_axis="Z",
        )

        assert clean_scene.objExists(rig.surface)
        assert len(rig.follicles) == 6
        assert len(rig.bind_joints) == 6
        assert len(rig.controls) == 3
        assert rig.stretch_handles is not None
        assert rig.twist_handles is not None
        assert rig.volume_handles is not None
