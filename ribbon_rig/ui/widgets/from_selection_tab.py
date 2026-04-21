"""From-Selection tab — build a ribbon that follows a picked edge loop.

Workflow from the animator's side:

1. In the Maya viewport, pick an edge loop on the driving mesh. The loop
   marks the spine of the soon-to-be ribbon — i.e. "the area that should be
   controllable."
2. Hit **Use current selection**. We snapshot the edges so subsequent edits
   in the viewport don't corrupt the build.
3. (Optional) Hit **Preview guide curve** to see a NURBS curve along the
   spine before committing to a full rig.
4. Tune the width / axis / divisions / twist / volume fields.
5. Hit **Build ribbon from selection** to run the full pipeline.
"""

from __future__ import annotations

from ribbon_rig.config import defaults
from ribbon_rig.ui.qt_compat import QtCore, QtWidgets


class FromSelectionTab(QtWidgets.QWidget):
    """Edge-loop-driven ribbon builder."""

    built = QtCore.Signal(object)

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._captured_edges: list[str] = []
        self._preview_curve: str | None = None
        self._build_widgets()
        self._connect_signals()

    def _build_widgets(self) -> None:
        root = QtWidgets.QVBoxLayout(self)

        intro = QtWidgets.QLabel(
            "Pick an edge loop on your mesh (it will become the ribbon's spine), "
            "then snapshot it below."
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #888; font-style: italic;")
        root.addWidget(intro)

        capture_row = QtWidgets.QHBoxLayout()
        self.capture_button = QtWidgets.QPushButton("Use current selection")
        self.preview_button = QtWidgets.QPushButton("Preview guide curve")
        self.preview_button.setEnabled(False)
        capture_row.addWidget(self.capture_button)
        capture_row.addWidget(self.preview_button)
        root.addLayout(capture_row)

        self.capture_label = QtWidgets.QLabel("No edges captured yet.")
        self.capture_label.setWordWrap(True)
        self.capture_label.setStyleSheet("color: #aaa;")
        root.addWidget(self.capture_label)

        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignRight)
        root.addLayout(form)

        self.name_edit = QtWidgets.QLineEdit(defaults.DEFAULT_NAME)
        form.addRow("Name:", self.name_edit)

        self.side_combo = QtWidgets.QComboBox()
        self.side_combo.addItems(["L", "R", "C"])
        self.side_combo.setCurrentText(defaults.DEFAULT_SIDE)
        form.addRow("Side:", self.side_combo)

        self.divisions_spin = QtWidgets.QSpinBox()
        self.divisions_spin.setRange(2, 64)
        self.divisions_spin.setValue(defaults.DEFAULT_DIVISIONS)
        form.addRow("Bind divisions:", self.divisions_spin)

        self.control_joint_spin = QtWidgets.QSpinBox()
        self.control_joint_spin.setRange(2, 16)
        self.control_joint_spin.setValue(defaults.DEFAULT_CONTROL_JOINT_COUNT)
        form.addRow("Control joints:", self.control_joint_spin)

        self.width_spin = QtWidgets.QDoubleSpinBox()
        self.width_spin.setRange(0.001, 1000.0)
        self.width_spin.setDecimals(3)
        self.width_spin.setValue(defaults.DEFAULT_WIDTH)
        form.addRow("Ribbon width:", self.width_spin)

        self.axis_combo = QtWidgets.QComboBox()
        self.axis_combo.addItems(list(defaults.VALID_AXES))
        self.axis_combo.setCurrentText(defaults.DEFAULT_AXIS)
        form.addRow("Offset axis:", self.axis_combo)

        self.control_shape_combo = QtWidgets.QComboBox()
        self.control_shape_combo.addItems(list(defaults.VALID_CONTROL_SHAPES))
        self.control_shape_combo.setCurrentText(defaults.DEFAULT_CONTROL_SHAPE)
        form.addRow("Control shape:", self.control_shape_combo)

        self.control_size_spin = QtWidgets.QDoubleSpinBox()
        self.control_size_spin.setRange(0.01, 100.0)
        self.control_size_spin.setValue(defaults.DEFAULT_CONTROL_RADIUS)
        form.addRow("Control size:", self.control_size_spin)

        self.stretch_check = QtWidgets.QCheckBox("Enable stretch / squash")
        self.stretch_check.setChecked(True)
        form.addRow("", self.stretch_check)

        self.twist_check = QtWidgets.QCheckBox("Enable twist")
        self.twist_check.setChecked(True)
        form.addRow("", self.twist_check)

        self.twist_mode_combo = QtWidgets.QComboBox()
        self.twist_mode_combo.addItems(list(defaults.VALID_TWIST_MODES))
        self.twist_mode_combo.setCurrentText(defaults.DEFAULT_TWIST_MODE)
        form.addRow("Twist distribution:", self.twist_mode_combo)

        self.volume_check = QtWidgets.QCheckBox("Preserve volume")
        self.volume_check.setChecked(True)
        form.addRow("", self.volume_check)

        self.build_button = QtWidgets.QPushButton("Build ribbon from selection")
        self.build_button.setMinimumHeight(36)
        self.build_button.setEnabled(False)
        root.addWidget(self.build_button)

        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        root.addStretch(1)

    def _connect_signals(self) -> None:
        self.capture_button.clicked.connect(self._on_capture_clicked)
        self.preview_button.clicked.connect(self._on_preview_clicked)
        self.build_button.clicked.connect(self._on_build_clicked)
        self.twist_check.toggled.connect(self.twist_mode_combo.setEnabled)

    def _on_capture_clicked(self) -> None:
        try:
            from ribbon_rig.utils.selection_utils import (
                classify_selection,
                current_selection,
            )
        except Exception as exc:  # pragma: no cover - requires maya at runtime
            self._set_status(f"Selection capture unavailable: {exc}", error=True)
            return

        try:
            sel = current_selection()
        except Exception as exc:  # pragma: no cover - requires maya at runtime
            self._set_status(f"Could not read Maya selection: {exc}", error=True)
            return

        buckets = classify_selection(sel)
        edges = buckets["edges"]
        if not edges:
            self._captured_edges = []
            self.preview_button.setEnabled(False)
            self.build_button.setEnabled(False)
            self.capture_label.setText("No edges in current selection. Pick an edge loop.")
            return

        self._captured_edges = edges
        meshes = {e.split(".e[", 1)[0] for e in edges}
        mesh_label = next(iter(meshes)) if len(meshes) == 1 else f"{len(meshes)} meshes"
        self.capture_label.setText(
            f"Captured {len(edges)} edge(s) on {mesh_label}."
        )
        self.preview_button.setEnabled(True)
        self.build_button.setEnabled(True)

    def _on_preview_clicked(self) -> None:
        if not self._captured_edges:
            return
        try:
            from maya import cmds  # type: ignore

            from ribbon_rig.core.selection_builder import curve_from_edges
        except Exception as exc:  # pragma: no cover
            self._set_status(f"Preview unavailable: {exc}", error=True)
            return

        if self._preview_curve and cmds.objExists(self._preview_curve):
            cmds.delete(self._preview_curve)
            self._preview_curve = None

        try:
            curve = curve_from_edges(
                self._captured_edges,
                name=self.name_edit.text().strip() + "Preview",
                side=self.side_combo.currentText(),
            )
        except Exception as exc:  # noqa: BLE001
            self._set_status(f"Preview failed: {exc}", error=True)
            return

        try:
            shape = cmds.listRelatives(curve, shapes=True, fullPath=False)
            if shape:
                cmds.setAttr(f"{shape[0]}.overrideEnabled", 1)
                cmds.setAttr(f"{shape[0]}.overrideColor", 6)  # blue
        except Exception:  # pragma: no cover - cosmetic only
            pass

        self._preview_curve = curve
        self._set_status(f"Preview curve: {curve}", error=False)

    def _on_build_clicked(self) -> None:
        if not self._captured_edges:
            self._set_status("Capture an edge selection first.", error=True)
            return

        if self._preview_curve:
            try:
                from maya import cmds  # type: ignore

                if cmds.objExists(self._preview_curve):
                    cmds.delete(self._preview_curve)
            except Exception:  # pragma: no cover
                pass
            self._preview_curve = None

        self._set_status("Building…", error=False)
        self.repaint()

        try:
            from ribbon_rig.core.selection_builder import build_ribbon_from_selection

            rig = build_ribbon_from_selection(
                edges=self._captured_edges,
                name=self.name_edit.text().strip() or defaults.DEFAULT_NAME,
                side=self.side_combo.currentText(),
                width=self.width_spin.value(),
                offset_axis=self.axis_combo.currentText(),
                divisions=self.divisions_spin.value(),
                control_joint_count=self.control_joint_spin.value(),
                control_shape=self.control_shape_combo.currentText(),
                control_size=self.control_size_spin.value(),
                enable_stretch=self.stretch_check.isChecked(),
                enable_twist=self.twist_check.isChecked(),
                twist_mode=self.twist_mode_combo.currentText(),
                enable_volume=self.volume_check.isChecked(),
            )
        except Exception as exc:  # noqa: BLE001
            self._set_status(f"Build failed: {exc}", error=True)
            return

        self._set_status(
            f"Built {rig.rig_group} — {rig.divisions} bind joints, "
            f"{len(rig.controls)} controls.",
            error=False,
        )
        self.built.emit(rig)

    def _set_status(self, text: str, error: bool) -> None:
        color = "#c0392b" if error else "#27ae60"
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")
        self.status_label.setText(text)
