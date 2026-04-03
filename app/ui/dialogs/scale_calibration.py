"""ScaleCalibrationDialog — interactive scale reference picker."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QLabel,
    QVBoxLayout,
)

from app.ui.widgets.image_preview import ImagePreviewWidget


class ScaleCalibrationDialog(QDialog):
    """Two-click scale calibration dialog.

    The user clicks two points on the sketch image and enters the known
    real-world distance between them. The dialog returns the calibrated
    scale reference via the accepted signal / result.

    Usage:
        dialog = ScaleCalibrationDialog(image_path, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            start, end, length_mm = dialog.get_result()
    """

    def __init__(self, image_path: Path, parent: object = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self.setWindowTitle("Scale Calibration")
        self.setMinimumSize(700, 550)

        self._points: list[tuple[float, float]] = []
        self._image_path = image_path

        layout = QVBoxLayout(self)

        self._instruction = QLabel(
            "Click two points on the image that represent a known distance."
        )
        self._instruction.setWordWrap(True)
        layout.addWidget(self._instruction)

        self._preview = ImagePreviewWidget()
        self._preview.pixel_clicked.connect(self._on_pixel_clicked)
        self._preview.load_image(image_path)
        layout.addWidget(self._preview)

        self._length_label = QLabel("Known real-world distance (mm):")
        self._length_spin = QDoubleSpinBox()
        self._length_spin.setRange(1.0, 100_000.0)
        self._length_spin.setValue(4000.0)
        self._length_spin.setSuffix(" mm")
        layout.addWidget(self._length_label)
        layout.addWidget(self._length_spin)

        self._status = QLabel("Points selected: 0 / 2")
        layout.addWidget(self._status)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)
        layout.addWidget(self._buttons)

    def _on_pixel_clicked(self, x: float, y: float) -> None:
        if len(self._points) < 2:
            self._points.append((x, y))
            self._status.setText(f"Points selected: {len(self._points)} / 2")

        if len(self._points) == 2:
            self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(True)
            self._instruction.setText(
                f"Points: ({self._points[0][0]:.0f}, {self._points[0][1]:.0f}) → "
                f"({self._points[1][0]:.0f}, {self._points[1][1]:.0f}). "
                "Set the distance and click OK."
            )

    def get_result(self) -> tuple[tuple[float, float], tuple[float, float], float] | None:
        """Return (pixel_start, pixel_end, real_length_mm) or None if incomplete."""
        if len(self._points) < 2:
            return None
        return (self._points[0], self._points[1], self._length_spin.value())

    def reset_points(self) -> None:
        """Clear selected points and re-enable clicking."""
        self._points.clear()
        self._status.setText("Points selected: 0 / 2")
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        self._instruction.setText(
            "Click two points on the image that represent a known distance."
        )
