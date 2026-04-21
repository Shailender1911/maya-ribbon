"""Unit tests for ribbon_rig.utils.selection_utils.

The ``classify_selection`` function is pure-Python and is covered fully here.
Live-Maya validators (``validate_edge_loop`` etc.) are covered by Phase 7
integration tests.
"""

from __future__ import annotations

from ribbon_rig.utils.selection_utils import classify_selection


class TestClassifySelection:
    def test_empty_input(self):
        result = classify_selection([])
        assert result == {"edges": [], "faces": [], "vertices": [], "transforms": []}

    def test_edges_only(self):
        result = classify_selection(["pCube1.e[3]", "pCube1.e[4]"])
        assert result["edges"] == ["pCube1.e[3]", "pCube1.e[4]"]
        assert result["faces"] == []
        assert result["vertices"] == []
        assert result["transforms"] == []

    def test_faces_only(self):
        result = classify_selection(["pSphere1.f[12]"])
        assert result["faces"] == ["pSphere1.f[12]"]

    def test_vertices_only(self):
        result = classify_selection(["pPlane1.vtx[0]", "pPlane1.vtx[1]"])
        assert result["vertices"] == ["pPlane1.vtx[0]", "pPlane1.vtx[1]"]

    def test_transforms_only(self):
        result = classify_selection(["joint1", "joint2", "locator1"])
        assert result["transforms"] == ["joint1", "joint2", "locator1"]

    def test_mixed_selection(self):
        result = classify_selection([
            "joint1",
            "pCube1.e[0]",
            "pCube1.f[3]",
            "pCube1.vtx[5]",
            "locator1",
        ])
        assert result["edges"] == ["pCube1.e[0]"]
        assert result["faces"] == ["pCube1.f[3]"]
        assert result["vertices"] == ["pCube1.vtx[5]"]
        assert result["transforms"] == ["joint1", "locator1"]

    def test_ignores_unknown_components(self):
        """Attribute-style items (e.g. .tx) shouldn't end up in any bucket."""
        result = classify_selection(["joint1.tx", "joint1.ry"])
        assert result["edges"] == []
        assert result["faces"] == []
        assert result["vertices"] == []
        assert result["transforms"] == []  # attributes are dotted → excluded
