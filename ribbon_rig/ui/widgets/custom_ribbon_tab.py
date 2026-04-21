"""Custom Ribbon tab — parametric build driven entirely by the form below.

Lets the animator punch in a name, divisions, axis, etc. and hit Build. Uses
:func:`ribbon_rig.core.builder.build_ribbon` under the hood.
"""

from __future__ import annotations

from ribbon_rig.config import defaults
from ribbon_rig.ui.qt_compat import QtCore, QtWidgets


class CustomRibbonTab(QtWidgets.QWidget):
    """Form + Build button for parametric ribbon creation."""

    built = QtCore.Signal(object)  # emits a RibbonRig when a build succeeds

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_widgets()
        self._connect_signals()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_widgets(self) -> None:
        layout = QtWidgets.QFormLayout(self)
        layout.setLabelAlignment(QtCore.Qt.AlignRight)

        self.name_edit = QtWidgets.QLineEdit(defaults.DEFAULT_NAME)
        layout.addRow("Name:", self.name_edit)

        self.side_combo = QtWidgets.QComboBox()
        self.side_combo.addItems(["L", "R", "C"])
        self.side_combo.setCurrentText(defaults.DEFAULT_SIDE)
        layout.addRow("Side:", self.side_combo)

        self.divisions_spin = QtWidgets.QSpinBox()
        self.divisions_spin.setRange(2, 64)
        self.divisions_spin.setValue(defaults.DEFAULT_DIVISIONS)
        layout.addRow("Divisions:", self.divisions_spin)

        self.control_joint_spin = QtWidgets.QSpinBox()
        self.control_joint_spin.setRange(2, 16)
        self.control_joint_spin.setValue(defaults.DEFAULT_CONTROL_JOINT_COUNT)
        layout.addRow("Control joints:", self.control_joint_spin)

        self.axis_combo = QtWidgets.QComboBox()
        self.axis_combo.addItems(list(defaults.VALID_AXES))
        self.axis_combo.setCurrentText(defaults.DEFAULT_AXIS)
        layout.addRow("Facing axis:", self.axis_combo)

        self.width_spin = QtWidgets.QDoubleSpinBox()
        self.width_spin.setRange(0.01, 1000.0)
        self.width_spin.setDecimals(2)
        self.width_spin.setValue(defaults.DEFAULT_WIDTH)
        layout.addRow("Width:", self.width_spin)

        self.length_ratio_spin = QtWidgets.QDoubleSpinBox()
        self.length_ratio_spin.setRange(0.01, 10.0)
        self.length_ratio_spin.setDecimals(3)
        self.length_ratio_spin.setSingleStep(0.05)
        self.length_ratio_spin.setValue(defaults.DEFAULT_LENGTH_RATIO)
        layout.addRow("Length ratio:", self.length_ratio_spin)

        self.control_shape_combo = QtWidgets.QComboBox()
        self.control_shape_combo.addItems(list(defaults.VALID_CONTROL_SHAPES))
        self.control_shape_combo.setCurrentText(defaults.DEFAULT_CONTROL_SHAPE)
        layout.addRow("Control shape:", self.control_shape_combo)

        self.control_size_spin = QtWidgets.QDoubleSpinBox()
        self.control_size_spin.setRange(0.01, 100.0)
        self.control_size_spin.setDecimals(2)
        self.control_size_spin.setValue(defaults.DEFAULT_CONTROL_RADIUS)
        layout.addRow("Control size:", self.control_size_spin)

        self.stretch_check = QtWidgets.QCheckBox("Enable stretch / squash")
        self.stretch_check.setChecked(True)
        layout.addRow("", self.stretch_check)

        self.twist_check = QtWidgets.QCheckBox("Enable twist")
        self.twist_check.setChecked(True)
        layout.addRow("", self.twist_check)

        self.twist_mode_combo = QtWidgets.QComboBox()
        self.twist_mode_combo.addItems(list(defaults.VALID_TWIST_MODES))
        self.twist_mode_combo.setCurrentText(defaults.DEFAULT_TWIST_MODE)
        layout.addRow("Twist distribution:", self.twist_mode_combo)
        self.twist_check.toggled.connect(self.twist_mode_combo.setEnabled)

        self.volume_check = QtWidgets.QCheckBox("Preserve cross-section volume")
        self.volume_check.setChecked(True)
        layout.addRow("", self.volume_check)
        self.stretch_check.toggled.connect(self.volume_check.setEnabled)

        self.volume_intensity_spin = QtWidgets.QDoubleSpinBox()
        self.volume_intensity_spin.setRange(0.0, 1.0)
        self.volume_intensity_spin.setSingleStep(0.05)
        self.volume_intensity_spin.setDecimals(2)
        self.volume_intensity_spin.setValue(defaults.DEFAULT_VOLUME)
        layout.addRow("Volume intensity:", self.volume_intensity_spin)
        self.volume_check.toggled.connect(self.volume_intensity_spin.setEnabled)

        self.fk_ik_check = QtWidgets.QCheckBox("Enable FK/IK blend (3+ controls)")
        self.fk_ik_check.setChecked(False)
        layout.addRow("", self.fk_ik_check)

        self.build_button = QtWidgets.QPushButton("Build ribbon")
        self.build_button.setMinimumHeight(36)
        layout.addRow(self.build_button)

        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #888; font-style: italic;")
        layout.addRow(self.status_label)

    def _connect_signals(self) -> None:
        self.build_button.clicked.connect(self._on_build_clicked)

    # ------------------------------------------------------------------
    # Behaviour
    # ------------------------------------------------------------------

    def current_params(self) -> dict:
        """Snapshot the form into a dict ready for ``build_ribbon(**kwargs)``."""
        return {
            "name": self.name_edit.text().strip() or defaults.DEFAULT_NAME,
            "side": self.side_combo.currentText(),
            "divisions": self.divisions_spin.value(),
            "control_joint_count": self.control_joint_spin.value(),
            "axis": self.axis_combo.currentText(),
            "width": self.width_spin.value(),
            "length_ratio": self.length_ratio_spin.value(),
            "control_shape": self.control_shape_combo.currentText(),
            "control_size": self.control_size_spin.value(),
            "enable_stretch": self.stretch_check.isChecked(),
            "enable_twist": self.twist_check.isChecked(),
            "twist_mode": self.twist_mode_combo.currentText(),
            "enable_volume": self.volume_check.isChecked(),
            "volume_intensity": self.volume_intensity_spin.value(),
            "enable_fk_ik": self.fk_ik_check.isChecked(),
        }

    def _on_build_clicked(self) -> None:
        params = self.current_params()
        self.status_label.setText("Building…")
        self.repaint()
        try:
            # Imported lazily so unit tests can import the tab without Maya.
            from ribbon_rig.core.builder import build_ribbon

            rig = build_ribbon(**params)
        except Exception as exc:  # noqa: BLE001 - surface to UI
            self.status_label.setStyleSheet("color: #c0392b; font-weight: bold;")
            self.status_label.setText(f"Build failed: {exc}")
            return

        self.status_label.setStyleSheet("color: #27ae60; font-weight: bold;")
        self.status_label.setText(
            f"Built {rig.rig_group} — {rig.divisions} bind joints, {len(rig.controls)} controls."
        )
        self.built.emit(rig)
