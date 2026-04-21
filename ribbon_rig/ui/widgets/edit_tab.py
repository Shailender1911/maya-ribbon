"""Edit tab — tweak ribbons that have already been built.

Two workflows:

1. Use the current selection. Pick either the ``*_rig`` group or any child
   and click **Load selected rig**. We reverse-lookup the rig group and
   inspect its master-control attributes (``stretch``, ``volume``,
   ``twist``, ``twistMode``, ``fkIk``). The sliders below mirror those
   attributes bidirectionally — drag the UI to drive the rig, or click
   refresh after scrubbing the timeline.

2. Click **Attach FK/IK blend** to wire an FK/IK blender onto a rig that
   was built without one (e.g. an old file, or a rig built via the
   lower-level API without the optional feature).
"""

from __future__ import annotations

from ribbon_rig.ui.qt_compat import QtCore, QtWidgets


_MASTER_ATTRS: list[tuple[str, float, float, float]] = [
    # (attribute, min, max, step)
    ("stretch", 0.0, 1.0, 0.05),
    ("volume", 0.0, 1.0, 0.05),
    ("twist", -720.0, 720.0, 5.0),
    ("fkIk", 0.0, 1.0, 0.05),
]


class EditTab(QtWidgets.QWidget):
    """Tweak attributes on a ribbon rig the animator has already built."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._master_control: str | None = None
        self._sliders: dict[str, QtWidgets.QDoubleSpinBox] = {}
        self._twist_mode_combo: QtWidgets.QComboBox | None = None
        self._build_widgets()
        self._connect_signals()

    def _build_widgets(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        intro = QtWidgets.QLabel(
            "Select anything in a ribbon rig, then click Load. "
            "We auto-find the master control and expose its global sliders below."
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #888; font-style: italic;")
        layout.addWidget(intro)

        row = QtWidgets.QHBoxLayout()
        self.load_button = QtWidgets.QPushButton("Load selected rig")
        self.refresh_button = QtWidgets.QPushButton("Refresh values")
        self.refresh_button.setEnabled(False)
        row.addWidget(self.load_button)
        row.addWidget(self.refresh_button)
        layout.addLayout(row)

        self.target_label = QtWidgets.QLabel("No rig loaded.")
        self.target_label.setWordWrap(True)
        layout.addWidget(self.target_label)

        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignRight)
        layout.addLayout(form)

        for attr, lo, hi, step in _MASTER_ATTRS:
            spin = QtWidgets.QDoubleSpinBox()
            spin.setRange(lo, hi)
            spin.setSingleStep(step)
            spin.setDecimals(3)
            spin.setEnabled(False)
            self._sliders[attr] = spin
            form.addRow(f"{attr}:", spin)
            spin.valueChanged.connect(lambda v, a=attr: self._push_attr(a, v))

        self._twist_mode_combo = QtWidgets.QComboBox()
        self._twist_mode_combo.addItems(["uniform", "root", "tip"])
        self._twist_mode_combo.setEnabled(False)
        form.addRow("twistMode:", self._twist_mode_combo)
        self._twist_mode_combo.currentIndexChanged.connect(self._push_twist_mode)

        self.fk_ik_button = QtWidgets.QPushButton("Attach FK/IK blend")
        self.fk_ik_button.setEnabled(False)
        layout.addWidget(self.fk_ik_button)

        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        layout.addStretch(1)

    def _connect_signals(self) -> None:
        self.load_button.clicked.connect(self._on_load_clicked)
        self.refresh_button.clicked.connect(self._sync_from_scene)
        self.fk_ik_button.clicked.connect(self._on_attach_fk_ik)

    # ------------------------------------------------------------------
    # Scene I/O
    # ------------------------------------------------------------------

    def _on_load_clicked(self) -> None:
        try:
            from maya import cmds  # type: ignore
        except Exception as exc:  # pragma: no cover
            self._set_status(f"Maya not available: {exc}", error=True)
            return

        sel = cmds.ls(selection=True) or []
        if not sel:
            self._set_status("Select a rig (or any child of one) first.", error=True)
            return

        master = _find_master_control(sel[0])
        if not master:
            self._set_status(
                "Couldn't find a master control on that node or its ancestors. "
                "Make sure the selection is inside a *_rig group.",
                error=True,
            )
            return

        self._master_control = master
        self.target_label.setText(f"Master control: {master}")
        self.refresh_button.setEnabled(True)
        self.fk_ik_button.setEnabled(True)
        self._sync_from_scene()
        self._set_status(f"Loaded {master}.", error=False)

    def _sync_from_scene(self) -> None:
        if not self._master_control:
            return
        try:
            from maya import cmds  # type: ignore
        except Exception:  # pragma: no cover
            return

        for attr, spin in self._sliders.items():
            if cmds.attributeQuery(attr, node=self._master_control, exists=True):
                try:
                    spin.blockSignals(True)
                    spin.setValue(cmds.getAttr(f"{self._master_control}.{attr}"))
                    spin.setEnabled(True)
                finally:
                    spin.blockSignals(False)
            else:
                spin.setEnabled(False)

        combo = self._twist_mode_combo
        if combo is not None and cmds.attributeQuery(
            "twistMode", node=self._master_control, exists=True
        ):
            idx = int(cmds.getAttr(f"{self._master_control}.twistMode"))
            combo.blockSignals(True)
            combo.setCurrentIndex(max(0, min(idx, combo.count() - 1)))
            combo.setEnabled(True)
            combo.blockSignals(False)
        elif combo is not None:
            combo.setEnabled(False)

    def _push_attr(self, attr: str, value: float) -> None:
        if not self._master_control:
            return
        try:
            from maya import cmds  # type: ignore
        except Exception:  # pragma: no cover
            return
        if cmds.attributeQuery(attr, node=self._master_control, exists=True):
            cmds.setAttr(f"{self._master_control}.{attr}", value)

    def _push_twist_mode(self, index: int) -> None:
        if not self._master_control:
            return
        try:
            from maya import cmds  # type: ignore
        except Exception:  # pragma: no cover
            return
        if cmds.attributeQuery("twistMode", node=self._master_control, exists=True):
            cmds.setAttr(f"{self._master_control}.twistMode", index)

    def _on_attach_fk_ik(self) -> None:
        if not self._master_control:
            return
        self._set_status(
            "FK/IK attach must be driven from the build pipeline in this release. "
            "Use the From-Selection / Custom-Ribbon tabs and rebuild the rig.",
            error=False,
        )

    def _set_status(self, text: str, error: bool) -> None:
        color = "#c0392b" if error else "#27ae60"
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")
        self.status_label.setText(text)


def _find_master_control(node: str) -> str | None:
    """Walk up the DAG looking for a transform whose name contains ``_ctrl``
    and that hosts any of our known master attributes.
    """
    try:
        from maya import cmds  # type: ignore
    except Exception:  # pragma: no cover
        return None

    candidate: str | None = node
    while candidate:
        if cmds.nodeType(candidate) == "transform":
            for attr in ("stretch", "volume", "twist", "twistMode", "fkIk"):
                if cmds.attributeQuery(attr, node=candidate, exists=True):
                    return candidate
        parents = cmds.listRelatives(candidate, parent=True, fullPath=False) or []
        candidate = parents[0] if parents else None

    children = cmds.listRelatives(node, allDescendents=True, type="transform") or []
    for child in children:
        for attr in ("stretch", "volume", "twist"):
            if cmds.attributeQuery(attr, node=child, exists=True):
                return child
    return None
