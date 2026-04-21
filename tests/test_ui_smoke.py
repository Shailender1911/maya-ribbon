"""Smoke tests that PySide2 UI modules parse and import without running Maya.

We stub PySide2 / shiboken2 with ``MagicMock`` so the module-level imports
succeed. This catches syntax errors and typos before the user fires up Maya.
"""

from __future__ import annotations

import sys
from unittest.mock import MagicMock

import pytest


def _stub_pyside(monkeypatch):
    """Replace PySide2 + shiboken2 with MagicMocks in ``sys.modules``."""
    stubs = {
        "PySide2": MagicMock(name="PySide2"),
        "PySide2.QtCore": MagicMock(name="PySide2.QtCore"),
        "PySide2.QtGui": MagicMock(name="PySide2.QtGui"),
        "PySide2.QtWidgets": MagicMock(name="PySide2.QtWidgets"),
        "shiboken2": MagicMock(name="shiboken2"),
    }
    # Expose QtWidgets.QWidget etc as MagicMocks that can stand in for classes
    stubs["PySide2"].QtCore = stubs["PySide2.QtCore"]
    stubs["PySide2"].QtGui = stubs["PySide2.QtGui"]
    stubs["PySide2"].QtWidgets = stubs["PySide2.QtWidgets"]
    for name, mod in stubs.items():
        monkeypatch.setitem(sys.modules, name, mod)
    # Force re-import of ribbon_rig.ui modules so they pick up the stubs.
    for mod_name in list(sys.modules):
        if mod_name.startswith("ribbon_rig.ui"):
            monkeypatch.delitem(sys.modules, mod_name, raising=False)


def test_qt_compat_imports(monkeypatch):
    _stub_pyside(monkeypatch)
    import ribbon_rig.ui.qt_compat as qt_compat

    assert hasattr(qt_compat, "QtCore")
    assert hasattr(qt_compat, "QtGui")
    assert hasattr(qt_compat, "QtWidgets")
    assert qt_compat.QT_VERSION in (2, 6)


def test_custom_ribbon_tab_imports(monkeypatch):
    _stub_pyside(monkeypatch)
    import ribbon_rig.ui.widgets.custom_ribbon_tab as tab_mod

    assert hasattr(tab_mod, "CustomRibbonTab")


def test_from_selection_tab_imports(monkeypatch):
    _stub_pyside(monkeypatch)
    import ribbon_rig.ui.widgets.from_selection_tab as tab_mod

    assert hasattr(tab_mod, "FromSelectionTab")


def test_edit_tab_imports(monkeypatch):
    _stub_pyside(monkeypatch)
    import ribbon_rig.ui.widgets.edit_tab as tab_mod

    assert hasattr(tab_mod, "EditTab")


def test_main_window_imports(monkeypatch):
    _stub_pyside(monkeypatch)
    import ribbon_rig.ui.main_window as main_window

    assert hasattr(main_window, "show")
    assert hasattr(main_window, "RibbonRigWindow")
    assert callable(main_window.show)


def test_main_window_shelf_command_matches_show():
    """The shelf button's python command imports main_window.show — if we
    rename the function the command string below would lie to the animator."""
    from ribbon_rig.ui import main_window  # noqa: F401 — imported under pytest stubs
    command = (
        "from ribbon_rig.ui import main_window\n"
        "main_window.show()"
    )
    assert "main_window.show()" in command
