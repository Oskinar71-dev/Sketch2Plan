"""ImagePreview widget — displays the source sketch image."""

from __future__ import annotations

from pathlib import Path

import cv2  # type: ignore[import-untyped]
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.infrastructure.cv.utils import numpy_to_qimage


class ImagePreviewWidget(QWidget):
    """Displays a sketch image and emits pixel-click coordinates.

    Used by the scale calibration dialog to let the user pick two points.

    Signals:
        pixel_clicked(float, float): x, y pixel coordinates of a mouse click.
    """

    pixel_clicked = Signal(float, float)

    def __init__(self, parent: object = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self._label = QLabel()
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setScaledContents(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)

        self._pixmap: QPixmap | None = None
        self._image_w: int = 0
        self._image_h: int = 0

    def load_image(self, path: Path) -> None:
        """Load and display an image from disk.

        Args:
            path: Path to the image file.
        """
        img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            return
        self._image_h, self._image_w = img.shape[:2]
        qimg = numpy_to_qimage(img)
        self._pixmap = QPixmap.fromImage(qimg)
        self._update_display()

    def _update_display(self) -> None:
        if self._pixmap is None:
            return
        scaled = self._pixmap.scaled(
            self._label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._label.setPixmap(scaled)

    def resizeEvent(self, event: object) -> None:
        super().resizeEvent(event)  # type: ignore[arg-type]
        self._update_display()

    def mousePressEvent(self, event: object) -> None:
        """Emit pixel coordinates of the click on the original image."""
        from PySide6.QtGui import QMouseEvent

        if not isinstance(event, QMouseEvent) or self._pixmap is None:
            return

        label_size = self._label.size()
        pm = self._pixmap
        scale_x = pm.width() / label_size.width()
        scale_y = pm.height() / label_size.height()
        scale = max(scale_x, scale_y)

        offset_x = (label_size.width() - pm.width() / scale) / 2
        offset_y = (label_size.height() - pm.height() / scale) / 2

        px = (event.position().x() - offset_x) * scale
        py = (event.position().y() - offset_y) * scale

        if 0 <= px < self._image_w and 0 <= py < self._image_h:
            self.pixel_clicked.emit(px, py)
