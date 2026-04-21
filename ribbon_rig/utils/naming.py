"""Naming conventions for ribbon rig nodes.

Every node we create is named ``{side}_{part}_{type}[_{index:02d}]`` so an
animator (or a re-running of the tool) can unambiguously identify what each
node is for.

Pure Python — no Maya dependency — so this module is fully unit-testable
without ``mayapy``.
"""

from __future__ import annotations

from typing import Optional

VALID_SIDES: frozenset[str] = frozenset({"L", "R", "C"})
"""L = left, R = right, C = center."""

VALID_TYPES: frozenset[str] = frozenset({
    # Top-level containers
    "grp",
    "rig",
    # Geometry
    "surface", "ribbon",
    # Sampling
    "follicle", "foll",
    # Joints
    "bind", "ctrljnt", "jnt",
    # Controls
    "ctrl", "offset",
    # Deformers / math nodes
    "skin", "cluster", "blend", "wire",
    "curveinfo", "md", "pma", "clamp", "bta", "cnd",
    "dcmp", "cmpm", "mm",
    # Curves
    "crv", "curve",
})


def ribbon_name(
    side: str,
    part: str,
    node_type: str,
    index: Optional[int] = None,
) -> str:
    """Build a standardized node name.

    Args:
        side: ``"L"`` / ``"R"`` / ``"C"``.
        part: Anatomy tag like ``"spine"``, ``"tail"``, ``"upperLip"``.
        node_type: One of :data:`VALID_TYPES`.
        index: Optional zero-padded index appended with an underscore.

    Returns:
        A string like ``"C_spine_bind_03"``.

    Raises:
        ValueError: If any component is invalid.
    """
    if side not in VALID_SIDES:
        raise ValueError(
            f"side must be one of {sorted(VALID_SIDES)}, got {side!r}"
        )
    if not part or "_" in part or part != part.strip():
        raise ValueError(
            f"part must be a non-empty token without underscores or whitespace, got {part!r}"
        )
    if node_type not in VALID_TYPES:
        raise ValueError(
            f"node_type must be one of {sorted(VALID_TYPES)}, got {node_type!r}"
        )
    if index is not None and (not isinstance(index, int) or index < 0):
        raise ValueError(f"index must be a non-negative int or None, got {index!r}")

    base = f"{side}_{part}_{node_type}"
    if index is None:
        return base
    return f"{base}_{index:02d}"


def unique_name(base: str, existing: set[str]) -> str:
    """Return ``base`` or ``base_##`` such that the result is not in ``existing``.

    Useful when the caller needs to guarantee uniqueness against a set of
    already-known names (e.g. names the tool has just scheduled to create).
    """
    if base not in existing:
        return base
    i = 1
    while True:
        candidate = f"{base}_{i:02d}"
        if candidate not in existing:
            return candidate
        i += 1


def indexed_names(
    side: str,
    part: str,
    node_type: str,
    count: int,
    start: int = 0,
) -> list[str]:
    """Return a list of ``count`` indexed names."""
    if count < 0:
        raise ValueError(f"count must be >= 0, got {count}")
    return [ribbon_name(side, part, node_type, i) for i in range(start, start + count)]
