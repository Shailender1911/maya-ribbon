"""Pytest harness.

When tests run under plain ``python3`` (no Maya), we stub ``maya.cmds`` with a
``MagicMock`` so that pure-Python modules that merely reference Maya at import
time can still load. Tests that actually need a live Maya scene are marked
``@pytest.mark.maya`` and gated with ``pytest.importorskip("maya.standalone")``
so they only execute under ``mayapy``.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Make the package importable without installing it.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _maya_is_live() -> bool:
    """True when we're actually running inside ``mayapy`` with cmds available."""
    try:
        import maya.cmds  # type: ignore
        import maya.standalone  # type: ignore  # noqa: F401
    except Exception:
        return False
    try:
        maya.standalone.initialize(name="python")  # idempotent
    except Exception:  # pragma: no cover - already initialised
        pass
    return True


MAYA_LIVE = _maya_is_live()


if not MAYA_LIVE:
    # Provide a stub so `from maya import cmds` succeeds at import time.
    sys.modules.setdefault("maya", MagicMock(name="maya"))
    sys.modules.setdefault("maya.cmds", MagicMock(name="maya.cmds"))


def pytest_configure(config: "pytest.Config") -> None:
    config.addinivalue_line(
        "markers", "maya: integration test requiring a live Maya/mayapy session"
    )


def pytest_collection_modifyitems(
    config: "pytest.Config", items: list["pytest.Item"]
) -> None:
    """Skip ``@pytest.mark.maya`` tests when running without mayapy."""
    if MAYA_LIVE:
        return
    skip_marker = pytest.mark.skip(reason="Requires Maya/mayapy (run with `mayapy -m pytest`)")
    for item in items:
        if "maya" in item.keywords:
            item.add_marker(skip_marker)


@pytest.fixture
def clean_scene():
    """Open a new Maya scene. Only available when Maya is live."""
    if not MAYA_LIVE:
        pytest.skip("Requires Maya/mayapy")
    from maya import cmds  # type: ignore

    cmds.file(new=True, force=True)
    yield cmds
    cmds.file(new=True, force=True)
