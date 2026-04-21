"""Thin helpers on top of ``maya.cmds``.

The module imports ``maya.cmds`` lazily (inside each function) so that it can
still be imported by the test harness when Maya is not installed — the harness
stubs ``maya.cmds`` with a mock via ``tests/conftest.py``.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterable, Iterator, Optional


def _cmds():
    """Return the live ``maya.cmds`` module (import inside function on purpose)."""
    from maya import cmds  # type: ignore

    return cmds


@contextmanager
def undo_chunk(name: str = "ribbonRigAction") -> Iterator[None]:
    """Group every Maya operation inside the ``with`` block into one undo step.

    Usage::

        with undo_chunk("build_ribbon"):
            build_ribbon(...)
    """
    cmds = _cmds()
    cmds.undoInfo(openChunk=True, chunkName=name)
    try:
        yield
    finally:
        cmds.undoInfo(closeChunk=True)


def safe_parent(child: str, parent: Optional[str]) -> str:
    """Parent ``child`` under ``parent`` (world if ``None``) without erroring if already parented."""
    cmds = _cmds()
    if parent is None:
        current_parents = cmds.listRelatives(child, parent=True) or []
        if current_parents:
            return cmds.parent(child, world=True)[0]
        return child

    current_parents = cmds.listRelatives(child, parent=True) or []
    if current_parents and current_parents[0] == parent:
        return child
    return cmds.parent(child, parent)[0]


def ensure_group(name: str, parent: Optional[str] = None) -> str:
    """Create an empty transform called ``name`` if it doesn't exist; return its full name."""
    cmds = _cmds()
    if cmds.objExists(name):
        node = name
    else:
        node = cmds.createNode("transform", name=name)
    if parent is not None and cmds.objExists(parent):
        safe_parent(node, parent)
    return node


def lock_and_hide(node: str, attrs: Iterable[str]) -> None:
    """Lock and hide the given channel-box attributes on ``node``."""
    cmds = _cmds()
    for attr in attrs:
        full = f"{node}.{attr}"
        if not cmds.objExists(full):
            continue
        cmds.setAttr(full, lock=True, keyable=False, channelBox=False)


def set_display_color(node: str, color_index: int) -> None:
    """Set a node's drawing-override colour using a Maya colour index (1-31)."""
    cmds = _cmds()
    shapes = cmds.listRelatives(node, shapes=True, fullPath=True) or [node]
    for shape in shapes:
        cmds.setAttr(f"{shape}.overrideEnabled", True)
        cmds.setAttr(f"{shape}.overrideColor", int(color_index))


def delete_if_exists(*nodes: str) -> None:
    """Delete any of the given nodes that exist. No-op for those that don't."""
    cmds = _cmds()
    targets = [n for n in nodes if n and cmds.objExists(n)]
    if targets:
        cmds.delete(targets)


def freeze_transforms(node: str) -> None:
    """Freeze translate/rotate/scale to identity on ``node``."""
    cmds = _cmds()
    cmds.makeIdentity(node, apply=True, translate=True, rotate=True, scale=True, normal=False)


def ensure_attribute(
    node: str,
    long_name: str,
    attribute_type: str = "double",
    default: float = 0.0,
    minimum: Optional[float] = None,
    maximum: Optional[float] = None,
    keyable: bool = True,
) -> str:
    """Add ``long_name`` to ``node`` if missing. Return the ``node.attr`` string."""
    cmds = _cmds()
    plug = f"{node}.{long_name}"
    if cmds.attributeQuery(long_name, node=node, exists=True):
        return plug

    add_kwargs = {"longName": long_name, "attributeType": attribute_type, "keyable": keyable}
    if attribute_type in ("double", "float", "long", "short"):
        add_kwargs["defaultValue"] = default
        if minimum is not None:
            add_kwargs["minValue"] = minimum
        if maximum is not None:
            add_kwargs["maxValue"] = maximum
    cmds.addAttr(node, **add_kwargs)
    return plug
