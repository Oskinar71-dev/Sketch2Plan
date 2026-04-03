"""Unit tests for plan exporters."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.room import Room
from app.domain.entities.validation_report import ValidationReport
from app.domain.entities.wall import Wall, WallType
from app.domain.value_objects.coordinates import Point2D, Segment2D
from app.infrastructure.ai.base import Ok
from app.infrastructure.exporters.dxf_exporter import DXFExporter
from app.infrastructure.exporters.exporter_factory import get_exporter
from app.infrastructure.exporters.json_exporter import JSONExporter
from app.infrastructure.exporters.pdf_exporter import PDFExporter
from app.infrastructure.exporters.svg_exporter import SVGExporter


# ── fixture helpers ───────────────────────────────────────────────────────────

def _four_wall_graph() -> PlanGraph:
    graph = PlanGraph()
    for x1, y1, x2, y2, wid in [
        (0, 0, 4000, 0, "w1"),
        (4000, 0, 4000, 3000, "w2"),
        (4000, 3000, 0, 3000, "w3"),
        (0, 3000, 0, 0, "w4"),
    ]:
        graph.add_wall(Wall(
            id=wid,
            axis=Segment2D(start=Point2D(x=x1, y=y1), end=Point2D(x=x2, y=y2)),
            thickness_mm=120,
            wall_type=WallType.PARTITION,
        ))
    graph.add_room(Room(
        name="Sala",
        contour=[
            Point2D(x=0, y=0), Point2D(x=4000, y=0),
            Point2D(x=4000, y=3000), Point2D(x=0, y=3000),
        ],
    ))
    graph.set_validation_report(ValidationReport(is_closed=True))
    return graph


# ── DXF ──────────────────────────────────────────────────────────────────────

class TestDXFExporter:
    def test_creates_file(self, tmp_path: Path) -> None:
        graph = _four_wall_graph()
        out = tmp_path / "plan.dxf"
        result = DXFExporter().export(graph, out)
        assert isinstance(result, Ok)
        assert out.exists()

    def test_dxf_has_wall_entities(self, tmp_path: Path) -> None:
        import ezdxf  # type: ignore[import-untyped]

        graph = _four_wall_graph()
        out = tmp_path / "plan.dxf"
        DXFExporter().export(graph, out)

        doc = ezdxf.readfile(str(out))
        msp = doc.modelspace()
        lines = [e for e in msp if e.dxftype() == "LINE"]
        assert len(lines) == 4  # 4 walls

    def test_dxf_correct_layers(self, tmp_path: Path) -> None:
        import ezdxf  # type: ignore[import-untyped]

        graph = _four_wall_graph()
        out = tmp_path / "plan.dxf"
        DXFExporter().export(graph, out)

        doc = ezdxf.readfile(str(out))
        layer_names = {layer.dxf.name for layer in doc.layers}
        assert "WALLS" in layer_names


# ── SVG ──────────────────────────────────────────────────────────────────────

class TestSVGExporter:
    def test_creates_file(self, tmp_path: Path) -> None:
        graph = _four_wall_graph()
        out = tmp_path / "plan.svg"
        result = SVGExporter().export(graph, out)
        assert isinstance(result, Ok)
        assert out.exists()

    def test_svg_has_wall_lines(self, tmp_path: Path) -> None:
        graph = _four_wall_graph()
        out = tmp_path / "plan.svg"
        SVGExporter().export(graph, out)

        tree = ET.parse(str(out))
        root = tree.getroot()
        ns = {"svg": "http://www.w3.org/2000/svg"}
        lines = root.findall(".//svg:line", ns) or root.findall(".//line")
        assert len(lines) == 4

    def test_svg_empty_graph_returns_err(self, tmp_path: Path) -> None:
        from app.infrastructure.ai.base import Err

        graph = PlanGraph()
        out = tmp_path / "plan.svg"
        result = SVGExporter().export(graph, out)
        assert isinstance(result, Err)


# ── PDF ──────────────────────────────────────────────────────────────────────

class TestPDFExporter:
    def test_creates_file(self, tmp_path: Path) -> None:
        graph = _four_wall_graph()
        out = tmp_path / "plan.pdf"
        result = PDFExporter().export(graph, out)
        assert isinstance(result, Ok)
        assert out.exists()
        # Check PDF header
        header = out.read_bytes()[:4]
        assert header == b"%PDF"

    def test_pdf_empty_graph_returns_err(self, tmp_path: Path) -> None:
        from app.infrastructure.ai.base import Err

        graph = PlanGraph()
        out = tmp_path / "plan.pdf"
        result = PDFExporter().export(graph, out)
        assert isinstance(result, Err)


# ── JSON ─────────────────────────────────────────────────────────────────────

class TestJSONExporter:
    def test_creates_valid_json(self, tmp_path: Path) -> None:
        graph = _four_wall_graph()
        out = tmp_path / "plan.json"
        result = JSONExporter().export(graph, out)
        assert isinstance(result, Ok)
        data = json.loads(out.read_text())
        assert data["units"] == "mm"
        assert len(data["walls"]) == 4
        assert len(data["rooms"]) == 1

    def test_json_has_validation_section(self, tmp_path: Path) -> None:
        graph = _four_wall_graph()
        out = tmp_path / "plan.json"
        JSONExporter().export(graph, out)
        data = json.loads(out.read_text())
        assert "validation" in data
        assert data["validation"]["is_closed"] is True


# ── factory ───────────────────────────────────────────────────────────────────

class TestExporterFactory:
    def test_get_dxf_exporter(self) -> None:
        exporter = get_exporter("dxf")
        assert isinstance(exporter, DXFExporter)

    def test_get_svg_exporter(self) -> None:
        assert isinstance(get_exporter("svg"), SVGExporter)

    def test_get_pdf_exporter(self) -> None:
        assert isinstance(get_exporter("pdf"), PDFExporter)

    def test_get_json_exporter(self) -> None:
        assert isinstance(get_exporter("json"), JSONExporter)

    def test_unknown_format_raises(self) -> None:
        with pytest.raises(ValueError, match="Unsupported"):
            get_exporter("docx")
