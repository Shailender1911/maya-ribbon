"""Thin PySide2 / PySide6 compatibility shim.

Maya 2022–2024 ship PySide2 (``shiboken2``); Maya 2025+ ships PySide6
(``shiboken6``). Both expose the same ``QtCore/QtGui/QtWidgets`` symbols so
every UI module just imports from here.
"""

from __future__ import annotations

QT_VERSION: int

try:  # Maya 2022–2024
    from PySide2 import QtCore, QtGui, QtWidgets  # type: ignore # noqa: F401
    from shiboken2 import wrapInstance  # type: ignore # noqa: F401

    QT_VERSION = 2
except ImportError:  # pragma: no cover - fallback for Maya 2025+
    try:
        from PySide6 import QtCore, QtGui, QtWidgets  # type: ignore # noqa: F401
        from shiboken6 import wrapInstance  # type: ignore # noqa: F401

        QT_VERSION = 6
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "Ribbon Rig Tool requires PySide2 (Maya 2022-2024) or PySide6 "
            "(Maya 2025+). Run this tool from within Maya."
        ) from exc
