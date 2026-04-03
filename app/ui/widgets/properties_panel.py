"""PropertiesPanel — shows attributes of the selected entity."""

from __future__ import annotations

from PySide6.QtWidgets import QFormLayout, QLabel, QWidget

from app.domain.entities.wall import Wall


class PropertiesPanel(QWidget):
    """Displays properties of the currently selected plan entity.

    Currently supports Wall entities; extensible to Opening, Room, etc.
    """

    def __init__(self, parent: object = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self._layout = QFormLayout(self)
        self._labels: dict[str, QLabel] = {}
        self._init_wall_fields()

    def _init_wall_fields(self) -> None:
        fields = {
            "id": "ID",
            "type": "Type",
            "length": "Length (mm)",
            "thickness": "Thickness (mm)",
            "confidence": "Confidence",
        }
        for key, label in fields.items():
            value_label = QLabel("—")
            self._labels[key] = value_label
            self._layout.addRow(label + ":", value_label)

    def show_wall(self, wall: Wall) -> None:
        """Populate the panel with wall properties.

        Args:
            wall: The Wall entity to display.
        """
        self._labels["id"].setText(wall.id[:8] + "…")
        self._labels["type"].setText(wall.wall_type.value)
        self._labels["length"].setText(f"{wall.length_mm:.0f}")
        self._labels["thickness"].setText(f"{wall.thickness_mm:.0f}")
        self._labels["confidence"].setText(f"{wall.confidence:.2f}")

    def clear(self) -> None:
        """Clear all displayed values."""
        for label in self._labels.values():
            label.setText("—")
