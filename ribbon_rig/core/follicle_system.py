"""Distribute follicles along a NURBS surface.

Follicles are the glue: each one locks to a (U, V) point on the surface and
exposes ``outTranslate`` + ``outRotate`` plugs that track the surface as it
deforms. We parent a bind joint under each follicle so the joints follow the
ribbon's shape automatically.

The antCGi tutorial creates follicles via the nHair menu (which also creates
``pfxHair``, ``nucleus``, curves, ``hairSystem`` — all of which we immediately
delete). Since that dance is slow and error-prone for a tool, we build
follicle nodes directly with ``cmds.createNode("follicle", ...)`` — the node
graph is identical afterwards, but we never create the cruft to begin with.
"""

from __future__ import annotations

from typing import Sequence

from ribbon_rig.config import defaults
from ribbon_rig.utils.naming import ribbon_name


def follicle_parameter_values(
    count: int,
    edge_bounded: bool = True,
) -> list[float]:
    """Return the list of U (or V) parameter values for ``count`` follicles.

    When ``edge_bounded=True`` (antCGi's default: "Edge Bound" checked) the
    first follicle sits at parameter 0 and the last at parameter 1, spread
    evenly::

        count=5, edge_bounded=True  -> [0.0, 0.25, 0.5, 0.75, 1.0]

    When ``edge_bounded=False`` follicles sit at the centre of each patch::

        count=5, edge_bounded=False -> [0.1, 0.3, 0.5, 0.7, 0.9]
    """
    if count < 1:
        raise ValueError(f"count must be >= 1, got {count!r}")
    if count == 1:
        return [0.5]
    if edge_bounded:
        return [i / (count - 1) for i in range(count)]
    step = 1.0 / count
    return [step * (i + 0.5) for i in range(count)]


def create_follicles(
    surface: str,
    count: int = defaults.DEFAULT_DIVISIONS,
    side: str = defaults.DEFAULT_SIDE,
    part: str = defaults.DEFAULT_NAME,
    v_parameter: float = 0.5,
    edge_bounded: bool = True,
    parent: str | None = None,
) -> list[str]:
    """Create ``count`` follicles on ``surface``. Returns follicle transform names.

    The V parameter is fixed at the centre of the ribbon (``0.5`` by default)
    — we want the follicles riding the spine of the strip, not the edges.

    If ``parent`` is supplied, every follicle transform is grouped under it
    for a tidy outliner.
    """
    from maya import cmds  # type: ignore

    if count < 1:
        raise ValueError(f"count must be >= 1, got {count!r}")
    if not cmds.objExists(surface):
        raise ValueError(f"surface {surface!r} does not exist")

    surface_shape = _resolve_surface_shape(surface)
    u_values = follicle_parameter_values(count, edge_bounded=edge_bounded)

    follicle_transforms: list[str] = []
    for i, u in enumerate(u_values):
        transform = _create_single_follicle(
            surface_shape=surface_shape,
            u=u,
            v=v_parameter,
            name=ribbon_name(side, part, "foll", i),
        )
        if parent and cmds.objExists(parent):
            cmds.parent(transform, parent)
        follicle_transforms.append(transform)
    return follicle_transforms


def _resolve_surface_shape(surface: str) -> str:
    """Return the ``nurbsSurface`` shape for a transform or the surface itself."""
    from maya import cmds  # type: ignore

    if cmds.nodeType(surface) == "nurbsSurface":
        return surface
    shapes = cmds.listRelatives(
        surface, shapes=True, type="nurbsSurface", fullPath=False
    ) or []
    if not shapes:
        raise ValueError(f"{surface!r} has no nurbsSurface shape child.")
    return shapes[0]


def _create_single_follicle(
    surface_shape: str,
    u: float,
    v: float,
    name: str,
) -> str:
    """Create a follicle shape + parent transform wired to ``surface_shape``.

    Returns the transform name. The shape is renamed to ``{name}Shape``.
    """
    from maya import cmds  # type: ignore

    shape = cmds.createNode("follicle", name=f"{name}Shape")
    transform = cmds.listRelatives(shape, parent=True)[0]
    transform = cmds.rename(transform, name)
    # listRelatives after rename to refresh the shape full-name
    shape = cmds.listRelatives(transform, shapes=True)[0]

    cmds.connectAttr(f"{surface_shape}.local", f"{shape}.inputSurface")
    cmds.connectAttr(f"{surface_shape}.worldMatrix[0]", f"{shape}.inputWorldMatrix")
    cmds.connectAttr(f"{shape}.outTranslate", f"{transform}.translate")
    cmds.connectAttr(f"{shape}.outRotate", f"{transform}.rotate")

    cmds.setAttr(f"{shape}.parameterU", float(u))
    cmds.setAttr(f"{shape}.parameterV", float(v))
    return transform


def parameter_u_of(follicle_transform: str) -> float:
    """Read back a follicle's ``parameterU``. Handy in tests and the UI."""
    from maya import cmds  # type: ignore

    shape = cmds.listRelatives(follicle_transform, shapes=True)[0]
    return float(cmds.getAttr(f"{shape}.parameterU"))


def delete_nhair_cruft(nodes: Sequence[str] = ()) -> None:
    """Delete pfxHair / nucleus / hairSystem / output curves.

    Safety net for rigs built with Maya's native nHair menu — we simply nuke
    everything that isn't a follicle. Pass a list of node names or leave
    empty to scan the whole scene for the usual suspects.
    """
    from maya import cmds  # type: ignore

    targets: list[str] = list(nodes) if nodes else []
    if not targets:
        for node_type in ("pfxHair", "nucleus", "hairSystem"):
            targets.extend(cmds.ls(type=node_type) or [])
        # Auto-generated curve groups from nHair
        targets.extend(cmds.ls("hairSystem*OutputCurves", type="transform") or [])

    to_delete = [t for t in targets if cmds.objExists(t)]
    if to_delete:
        cmds.delete(to_delete)
