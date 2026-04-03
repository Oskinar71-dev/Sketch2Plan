"""Integration tests: image → PlanGraph end-to-end (AI mocked)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.domain.entities.plan_graph import PlanGraph
from app.domain.value_objects.coordinates import Point2D
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.ai.base import Ok
from app.infrastructure.ai.schemas.ai_response import (
    AIResponse,
    OpeningHypothesis,
    WallHypothesis,
)
from app.infrastructure.cv.pipeline import CVPipeline
from app.infrastructure.geometry.engine import GeometryEngine


@pytest.fixture()
def scale_ref() -> ScaleReference:
    return ScaleReference(
        pixel_start=Point2D(x=100.0, y=220.0),
        pixel_end=Point2D(x=300.0, y=220.0),
        real_length_mm=4000.0,
    )


@pytest.fixture()
def mock_ai_provider_local(simple_ai_response: AIResponse) -> AsyncMock:
    provider = AsyncMock()
    provider.interpret.return_value = Ok(value=simple_ai_response)
    return provider


class TestFullPipeline:
    def test_cv_produces_primitives(
        self, tmp_image_path: Path, scale_ref: ScaleReference
    ) -> None:
        """CV pipeline produces a non-empty PrimitiveSet from the synthetic sketch."""
        pipeline = CVPipeline()
        result = pipeline.process(tmp_image_path, scale_ref)
        assert result.primitives is not None
        # Synthetic sketch has 4 walls → should detect at least 1 segment
        assert len(result.primitives.segments) >= 1

    def test_geometry_engine_builds_plan_from_ai(
        self,
        simple_ai_response: AIResponse,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
    ) -> None:
        """Geometry engine produces a valid PlanGraph from a known AI response."""
        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        result = engine.build_plan(simple_ai_response, rectangle_primitive_set)
        assert isinstance(result, Ok)
        graph = result.value
        assert graph.wall_count() == 4
        assert graph.is_connected()

    def test_validation_passes_for_good_graph(
        self,
        simple_ai_response: AIResponse,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
    ) -> None:
        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        ok = engine.build_plan(simple_ai_response, rectangle_primitive_set)
        assert isinstance(ok, Ok)
        report = engine.validate(ok.value)
        # No disconnection errors; room exists
        assert not report.has_blocking_errors or report.is_closed

    def test_json_export_roundtrip(
        self,
        simple_ai_response: AIResponse,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
        tmp_path: Path,
    ) -> None:
        """PlanGraph → JSON → reload preserves wall count."""
        import json

        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        ok = engine.build_plan(simple_ai_response, rectangle_primitive_set)
        assert isinstance(ok, Ok)
        graph = ok.value
        engine.validate(graph)

        from app.infrastructure.exporters.json_exporter import JSONExporter

        out = tmp_path / "plan.json"
        JSONExporter().export(graph, out)

        data = json.loads(out.read_text())
        assert len(data["walls"]) == graph.wall_count()
        assert data["units"] == "mm"

    def test_dxf_export_produces_readable_file(
        self,
        simple_ai_response: AIResponse,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
        tmp_path: Path,
    ) -> None:
        import ezdxf  # type: ignore[import-untyped]

        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        ok = engine.build_plan(simple_ai_response, rectangle_primitive_set)
        assert isinstance(ok, Ok)
        graph = ok.value
        engine.validate(graph)

        from app.infrastructure.exporters.dxf_exporter import DXFExporter

        out = tmp_path / "plan.dxf"
        DXFExporter().export(graph, out)

        doc = ezdxf.readfile(str(out))
        lines = [e for e in doc.modelspace() if e.dxftype() == "LINE"]
        assert len(lines) == graph.wall_count()
