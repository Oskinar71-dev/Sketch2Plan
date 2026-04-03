"""SVG exporter using svgwrite."""

from __future__ import annotations

from pathlib import Path

import svgwrite  # type: ignore[import-untyped]

from app.domain.entities.plan_graph import PlanGraph
from app.infrastructure.ai.base import Err, Ok
from app.infrastructure.exporters.base import ExportError, ExportOptions

_MARGIN_RATIO = 0.05  # 5% margin around the plan
_SCALE_MM_TO_PX = 0.1  # 1 mm → 0.1 px  (1:10 at 72 dpi ≈ screen)


class SVGExporter:
    """Exports a PlanGraph to an SVG vector file.

    Each entity type gets a CSS class:
        .wall, .opening, .room-label, .dimension
    """

    def export(
        self,
        plan_graph: PlanGraph,
        output_path: Path,
        options: ExportOptions | None = None,
    ) -> Ok[Path] | Err[ExportError]:
        opts = options or ExportOptions()
        try:
            walls = plan_graph.walls()
            if not walls:
                return Err(ExportError(message="No walls to export.", format="svg"))

            # Compute bounding box
            xs = [p for w in walls for p in (w.axis.start.x, w.axis.end.x)]
            ys = [p for w in walls for p in (w.axis.start.y, w.axis.end.y)]
            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)
            plan_w = max_x - min_x
            plan_h = max_y - min_y
            margin = max(plan_w, plan_h) * _MARGIN_RATIO

            vb_x = (min_x - margin) * _SCALE_MM_TO_PX
            vb_y = (min_y - margin) * _SCALE_MM_TO_PX
            vb_w = (plan_w + 2 * margin) * _SCALE_MM_TO_PX
            vb_h = (plan_h + 2 * margin) * _SCALE_MM_TO_PX

            output_path.parent.mkdir(parents=True, exist_ok=True)
            dwg = svgwrite.Drawing(
                str(output_path),
                size=(f"{vb_w:.1f}px", f"{vb_h:.1f}px"),
                viewBox=f"{vb_x:.2f} {vb_y:.2f} {vb_w:.2f} {vb_h:.2f}",
            )

            # CSS
            dwg.defs.add(dwg.style(_CSS))

            # Walls
            for wall in walls:
                sx = wall.axis.start.x * _SCALE_MM_TO_PX
                sy = wall.axis.start.y * _SCALE_MM_TO_PX
                ex = wall.axis.end.x * _SCALE_MM_TO_PX
                ey = wall.axis.end.y * _SCALE_MM_TO_PX
                stroke_w = max(0.5, wall.thickness_mm * _SCALE_MM_TO_PX)
                dwg.add(dwg.line(
                    (sx, sy), (ex, ey),
                    stroke_width=stroke_w,
                    class_="wall",
                ))

            # Openings
            for opening in plan_graph.openings():
                if opening.position:
                    cx = opening.position.x * _SCALE_MM_TO_PX
                    cy = opening.position.y * _SCALE_MM_TO_PX
                    r = (opening.width_mm / 2) * _SCALE_MM_TO_PX
                    dwg.add(dwg.circle(
                        center=(cx, cy),
                        r=r,
                        class_="opening",
                    ))

            # Room labels
            if opts.include_room_labels:
                for room in plan_graph.rooms():
                    if room.name and room.contour:
                        cx = sum(p.x for p in room.contour) / len(room.contour) * _SCALE_MM_TO_PX
                        cy = sum(p.y for p in room.contour) / len(room.contour) * _SCALE_MM_TO_PX
                        dwg.add(dwg.text(
                            room.name,
                            insert=(cx, cy),
                            class_="room-label",
                        ))

            dwg.save()
            return Ok(value=output_path)

        except Exception as exc:  # noqa: BLE001
            return Err(ExportError(message=str(exc), format="svg"))


_CSS = """
.wall { stroke: #000; fill: none; stroke-linecap: square; }
.opening { stroke: #cc0000; fill: rgba(204,0,0,0.1); }
.room-label { fill: #006600; font-family: sans-serif; font-size: 14px; text-anchor: middle; }
.dimension { stroke: #0000cc; fill: none; }
"""
