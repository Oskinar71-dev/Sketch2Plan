"""CanvasWidget — QGraphicsView for rendering and editing the plan."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPen, QWheelEvent
from PySide6.QtWidgets import (
    QGraphicsLineItem,
    QGraphicsScene,
    QGraphicsView,
)

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.wall import Wall

_WALL_PEN_COLOR = QColor(0, 0, 0)
_WALL_PEN_WIDTH_BASE = 2.0
_SELECTION_COLOR = QColor(0, 120, 200)
_ZOOM_FACTOR = 1.15


class WallGraphicsItem(QGraphicsLineItem):
    """Visual representation of a single Wall entity."""

    def __init__(self, wall: Wall, scale_px_per_mm: float = 0.1) -> None:
        sx = wall.axis.start.x * scale_px_per_mm
        sy = wall.axis.start.y * scale_px_per_mm
        ex = wall.axis.end.x * scale_px_per_mm
        ey = wall.axis.end.y * scale_px_per_mm
        super().__init__(sx, sy, ex, ey)
        self._wall = wall
        pen_width = max(1.0, wall.thickness_mm * scale_px_per_mm * 0.5)
        pen = QPen(_WALL_PEN_COLOR, pen_width)
        pen.setCapStyle(Qt.PenCapStyle.SquareCap)
        self.setPen(pen)
        self.setFlag(self.GraphicsItemFlag.ItemIsSelectable, True)
        self.setToolTip(f"Wall {wall.id} — {wall.wall_type.value}, {wall.thickness_mm:.0f} mm")

    @property
    def wall(self) -> Wall:
        return self._wall


class CanvasWidget(QGraphicsView):
    """Interactive canvas for displaying and selecting plan entities.

    Supports:
        - Pan (middle-mouse drag)
        - Zoom (scroll wheel)
        - Wall selection (click)

    Signals:
        wall_selected(str): Wall ID when a wall is clicked.
    """

    wall_selected = Signal(str)

    def __init__(self, parent: object = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self._scale_px_per_mm: float = 0.1

        from PySide6.QtGui import QPainter
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setBackgroundBrush(QColor(245, 245, 245))

    def load_plan(self, graph: PlanGraph) -> None:
        """Render a PlanGraph on the canvas.

        Args:
            graph: The PlanGraph to display.
        """
        self._scene.clear()

        for wall in graph.walls():
            item = WallGraphicsItem(wall, self._scale_px_per_mm)
            self._scene.addItem(item)

        self.fitInView(self._scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def wall_item_count(self) -> int:
        """Number of WallGraphicsItem objects currently on the canvas."""
        return sum(
            1 for item in self._scene.items()
            if isinstance(item, WallGraphicsItem)
        )

    def wheelEvent(self, event: QWheelEvent) -> None:
        """Zoom in/out with the scroll wheel."""
        if event.angleDelta().y() > 0:
            self.scale(_ZOOM_FACTOR, _ZOOM_FACTOR)
        else:
            self.scale(1.0 / _ZOOM_FACTOR, 1.0 / _ZOOM_FACTOR)

    def mousePressEvent(self, event: object) -> None:
        """Emit wall_selected when a WallGraphicsItem is clicked."""
        super().mousePressEvent(event)  # type: ignore[arg-type]
        items = self._scene.selectedItems()
        for item in items:
            if isinstance(item, WallGraphicsItem):
                self.wall_selected.emit(item.wall.id)
                break
