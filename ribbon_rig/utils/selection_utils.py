"""Validate Maya selections before we start creating nodes.

Errors are raised early with descriptive messages so the UI can translate them
into modal dialogs rather than letting ``maya.cmds`` blow up mid-build with
cryptic C++ errors.
"""

from __future__ import annotations

from typing import Iterable


class SelectionError(ValueError):
    """Raised when the user's selection is not what the builder needs."""


def _cmds():
    from maya import cmds  # type: ignore

    return cmds


def current_selection() -> list[str]:
    cmds = _cmds()
    return cmds.ls(selection=True, long=True) or []


# ---------------------------------------------------------------------------
# Classification (pure data — testable against dotted-name strings)
# ---------------------------------------------------------------------------


def classify_selection(sel: Iterable[str]) -> dict[str, list[str]]:
    """Bucket selection items by kind based on the ``object.component`` pattern.

    Returns a dict with keys ``"edges"``, ``"faces"``, ``"vertices"``,
    ``"transforms"``. This classification is purely syntactic; it does not hit
    Maya. Use :func:`validate_edge_loop` / :func:`validate_joint_chain` for
    semantic checks that require the live scene.
    """
    edges: list[str] = []
    faces: list[str] = []
    verts: list[str] = []
    xforms: list[str] = []
    for item in sel:
        if ".e[" in item:
            edges.append(item)
        elif ".f[" in item:
            faces.append(item)
        elif ".vtx[" in item:
            verts.append(item)
        elif "." not in item:
            xforms.append(item)
    return {"edges": edges, "faces": faces, "vertices": verts, "transforms": xforms}


# ---------------------------------------------------------------------------
# Semantic validators (require a live Maya scene)
# ---------------------------------------------------------------------------


def validate_edge_loop(edges: list[str]) -> list[str]:
    """Confirm every item is a mesh edge. Returns the (possibly flattened) list.

    Raises :class:`SelectionError` with a human-friendly message.
    """
    if not edges:
        raise SelectionError("No edges selected. Pick an edge loop first.")
    cmds = _cmds()
    flat = cmds.ls(edges, flatten=True) or []
    for e in flat:
        if ".e[" not in e:
            raise SelectionError(f"{e!r} is not a mesh edge.")
    if len(flat) < 2:
        raise SelectionError(
            f"Edge loop needs at least 2 edges; got {len(flat)}."
        )
    return flat


def validate_joint_chain(joints: list[str], minimum: int = 3) -> list[str]:
    """Confirm every item is a joint and we have at least ``minimum`` of them."""
    if not joints:
        raise SelectionError("No joints selected.")
    cmds = _cmds()
    for j in joints:
        if cmds.nodeType(j) != "joint":
            raise SelectionError(f"{j!r} is not a joint.")
    if len(joints) < minimum:
        raise SelectionError(
            f"Need at least {minimum} joints; got {len(joints)}."
        )
    return joints


def validate_nurbs_surface(node: str) -> str:
    """Confirm ``node`` is (or contains) a NURBS surface."""
    cmds = _cmds()
    if not cmds.objExists(node):
        raise SelectionError(f"{node!r} does not exist.")
    if cmds.nodeType(node) == "nurbsSurface":
        return node
    shapes = cmds.listRelatives(node, shapes=True, type="nurbsSurface", fullPath=True) or []
    if not shapes:
        raise SelectionError(f"{node!r} is not a NURBS surface.")
    return shapes[0]
