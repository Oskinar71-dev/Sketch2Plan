"""DXF exporter using ezdxf."""

from __future__ import annotations

from pathlib import Path

import ezdxf  # type: ignore[import-untyped]

from app.domain.entities.plan_graph import PlanGraph
from app.infrastructure.ai.base import Err, Ok
from app.infrastructure.exporters.base import ExportError, ExportOptions

_LAYER_WALLS = "WALLS"
_LAYER_OPENINGS = "OPENINGS"
_LAYER_ROOMS = "ANNOTATIONS"
_LAYER_DIMENSIONS = "DIMENSIONS"


class DXFExporter:
    """Exports a PlanGraph to a DXF file using ezdxf.

    DXF layers:
        WALLS       — wall centreline polylines with lineweight
        OPENINGS    — door/window markers
        ANNOTATIONS — room name text
        DIMENSIONS  — linear dimension annotations
    """

    def export(
        self,
        plan_graph: PlanGraph,
        output_path: Path,
        options: ExportOptions | None = None,
    ) -> Ok[Path] | Err[ExportError]:
        """Write the plan to a DXF file.

        Args:
            plan_graph:  The PlanGraph to export.
            output_path: Destination .dxf file path.
            options:     Export options.

        Returns:
            Ok(output_path) on success, Err(ExportError) on failure.
        """
        opts = options or ExportOptions()
        try:
            doc = ezdxf.new("R2010")
            msp = doc.modelspace()

            _setup_layers(doc)

            # Walls
            for wall in plan_graph.walls():
                sx, sy = wall.axis.start.x, wall.axis.start.y
                ex, ey = wall.axis.end.x, wall.axis.end.y
                line = msp.add_line(
                    (sx, sy), (ex, ey),
                    dxfattribs={"layer": _LAYER_WALLS},
                )
                line.dxf.lineweight = _thickness_to_lineweight(wall.thickness_mm)

            # Openings
            for opening in plan_graph.openings():
                if opening.position:
                    x, y = opening.position.x, opening.position.y
                    w = opening.width_mm / 2
                    msp.add_circle(
                        center=(x, y),
                        radius=w,
                        dxfattribs={"layer": _LAYER_OPENINGS},
                    )

            # Room labels
            if opts.include_room_labels:
                for room in plan_graph.rooms():
                    if room.name and room.contour:
                        cx = sum(p.x for p in room.contour) / len(room.contour)
                        cy = sum(p.y for p in room.contour) / len(room.contour)
                        msp.add_text(
                            room.name,
                            dxfattribs={
                                "layer": _LAYER_ROOMS,
                                "height": 150.0,
                                "insert": (cx, cy),
                            },
                        )

            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc.saveas(str(output_path))
            return Ok(value=output_path)

        except Exception as exc:  # noqa: BLE001
            return Err(ExportError(message=str(exc), format="dxf"))


def _setup_layers(doc: ezdxf.document.Drawing) -> None:  # type: ignore[name-defined]
    layers = doc.layers
    for name, color in [
        (_LAYER_WALLS, 7),       # white/black
        (_LAYER_OPENINGS, 1),    # red
        (_LAYER_ROOMS, 3),       # green
        (_LAYER_DIMENSIONS, 2),  # yellow
    ]:
        if name not in layers:
            layer = layers.new(name)
            layer.dxf.color = color


def _thickness_to_lineweight(thickness_mm: float) -> int:
    """Map wall thickness to a DXF lineweight integer (hundredths of mm)."""
    # DXF lineweights: 13 = 0.13mm, 25 = 0.25mm, 50 = 0.50mm, 100 = 1.00mm
    if thickness_mm <= 100:
        return 25
    if thickness_mm <= 200:
        return 50
    return 100
