"""PDF exporter using ReportLab."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4  # type: ignore[import-untyped]
from reportlab.lib.units import mm  # type: ignore[import-untyped]
from reportlab.pdfgen import canvas as rl_canvas  # type: ignore[import-untyped]

from app.domain.entities.plan_graph import PlanGraph
from app.infrastructure.ai.base import Err, Ok
from app.infrastructure.exporters.base import ExportError, ExportOptions

_PAGE_MARGIN_MM = 20.0
_TITLE_BLOCK_HEIGHT_MM = 25.0


class PDFExporter:
    """Exports a PlanGraph to a vector PDF using ReportLab.

    The plan is scaled to fit the printable area. A title block at the
    bottom records the project name, scale, and export date.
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
                return Err(ExportError(message="No walls to export.", format="pdf"))

            # Plan bounding box in mm
            xs = [p for w in walls for p in (w.axis.start.x, w.axis.end.x)]
            ys = [p for w in walls for p in (w.axis.start.y, w.axis.end.y)]
            plan_min_x, plan_max_x = min(xs), max(xs)
            plan_min_y, plan_max_y = min(ys), max(ys)
            plan_w = plan_max_x - plan_min_x
            plan_h = plan_max_y - plan_min_y

            if plan_w == 0 or plan_h == 0:
                return Err(ExportError(message="Plan has zero width or height.", format="pdf"))

            # Page setup
            page_w, page_h = A4
            margin = _PAGE_MARGIN_MM * mm
            title_block = _TITLE_BLOCK_HEIGHT_MM * mm
            draw_w = page_w - 2 * margin
            draw_h = page_h - 2 * margin - title_block

            # Scale to fit
            scale = min(draw_w / (plan_w * mm), draw_h / (plan_h * mm))

            # Origin offset (centre the plan in the drawing area)
            offset_x = margin + (draw_w - plan_w * mm * scale) / 2
            offset_y = margin + title_block + (draw_h - plan_h * mm * scale) / 2

            def to_pt(x_mm: float, y_mm: float) -> tuple[float, float]:
                """Convert plan mm coords to PDF points."""
                px = offset_x + (x_mm - plan_min_x) * mm * scale
                # PDF y-axis is bottom-up; plan y-axis is top-down
                py = offset_y + (plan_h - (y_mm - plan_min_y)) * mm * scale
                return px, py

            output_path.parent.mkdir(parents=True, exist_ok=True)
            c = rl_canvas.Canvas(str(output_path), pagesize=A4)

            # Draw walls
            c.setStrokeColorRGB(0, 0, 0)
            for wall in walls:
                sx, sy = to_pt(wall.axis.start.x, wall.axis.start.y)
                ex, ey = to_pt(wall.axis.end.x, wall.axis.end.y)
                lw = max(0.5, wall.thickness_mm * mm * scale * 0.5)
                c.setLineWidth(lw)
                c.line(sx, sy, ex, ey)

            # Room labels
            if opts.include_room_labels:
                c.setFillColorRGB(0, 0.5, 0)
                c.setFont("Helvetica", 8)
                for room in plan_graph.rooms():
                    if room.name and room.contour:
                        cx = sum(p.x for p in room.contour) / len(room.contour)
                        cy = sum(p.y for p in room.contour) / len(room.contour)
                        tx, ty = to_pt(cx, cy)
                        c.drawCentredString(tx, ty, room.name)

            # Title block
            c.setStrokeColorRGB(0, 0, 0)
            c.setFillColorRGB(0, 0, 0)
            c.setLineWidth(0.5)
            c.rect(margin, margin, draw_w, title_block)
            c.setFont("Helvetica-Bold", 10)
            c.drawString(margin + 5, margin + title_block * 0.6, opts.project_name)
            c.setFont("Helvetica", 8)
            c.drawString(margin + 5, margin + title_block * 0.25, f"Scale {opts.scale_label}")

            from datetime import date
            date_str = date.today().isoformat()
            c.drawRightString(page_w - margin - 5, margin + title_block * 0.4, date_str)

            c.save()
            return Ok(value=output_path)

        except Exception as exc:  # noqa: BLE001
            return Err(ExportError(message=str(exc), format="pdf"))
