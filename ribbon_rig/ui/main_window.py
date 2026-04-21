"""Dockable main window for the Ribbon Rig Tool.

Launched via :func:`show`::

    from ribbon_rig.ui import main_window
    main_window.show()

In Phase 4 only the first tab (Custom Ribbon) is populated. Tabs for
"From Selection" (Phase 7) and "Edit" (Phase 8) are stubbed with a message.
"""

from __future__ import annotations

from ribbon_rig import __version__
from ribbon_rig.ui.qt_compat import QtCore, QtWidgets
from ribbon_rig.ui.widgets.custom_ribbon_tab import CustomRibbonTab
from ribbon_rig.ui.widgets.edit_tab import EditTab
from ribbon_rig.ui.widgets.from_selection_tab import FromSelectionTab

_WINDOW_OBJECT_NAME = "RibbonRigToolMainWindow"
_window: "RibbonRigWindow | None" = None


def _stub_tab(message: str) -> QtWidgets.QWidget:
    widget = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(widget)
    layout.setAlignment(QtCore.Qt.AlignCenter)
    label = QtWidgets.QLabel(message)
    label.setAlignment(QtCore.Qt.AlignCenter)
    label.setStyleSheet("color: #888; font-style: italic; padding: 40px;")
    layout.addWidget(label)
    return widget


def _build_window_class():
    """Lazy factory — avoids importing Maya mixin at module load time."""
    try:
        from maya.app.general.mayaMixin import MayaQWidgetDockableMixin  # type: ignore

        base_bases = (MayaQWidgetDockableMixin, QtWidgets.QMainWindow)
    except ImportError:  # pragma: no cover - running outside Maya
        base_bases = (QtWidgets.QMainWindow,)

    class RibbonRigWindow(*base_bases):  # type: ignore[misc]
        def __init__(self, parent=None):
            super().__init__(parent=parent)
            self.setObjectName(_WINDOW_OBJECT_NAME)
            self.setWindowTitle(f"Ribbon Rig Tool v{__version__}")
            self.resize(480, 620)

            tabs = QtWidgets.QTabWidget()
            tabs.addTab(CustomRibbonTab(), "Custom Ribbon")
            tabs.addTab(FromSelectionTab(), "From Selection")
            tabs.addTab(EditTab(), "Edit")

            self.setCentralWidget(tabs)
            self._build_status_bar()

        def _build_status_bar(self) -> None:
            status = self.statusBar()
            status.showMessage(
                "Ready. Select a tab and Build — you can Ctrl+Z the whole rig.", 0
            )

    return RibbonRigWindow


RibbonRigWindow = _build_window_class()


def show():
    """Show (or re-show) the tool as a dockable Maya window.

    Closes any previous instance first so hot-reloading after code edits
    doesn't leave orphaned windows cluttering the workspace.
    """
    global _window
    if _window is not None:
        try:
            _window.close()
            _window.deleteLater()
        except Exception:  # pragma: no cover - best-effort cleanup
            pass
        _window = None

    _window = RibbonRigWindow()
    _show_kwargs = {}
    # MayaQWidgetDockableMixin.show accepts dockable=; plain QMainWindow doesn't.
    try:
        _window.show(dockable=True)
    except TypeError:
        _window.show(**_show_kwargs)
    return _window


def current_window():
    """Return the live window instance, or ``None`` if closed."""
    return _window
