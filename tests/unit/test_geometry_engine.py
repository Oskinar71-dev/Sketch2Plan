"""Unit tests for the Geometry Engine infrastructure."""

from __future__ import annotations

import math

import pytest

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.wall import Wall, WallType
from app.domain.value_objects.coordinates import Point2D, Segment2D
from app.infrastructure.ai.base import Ok
from app.infrastructure.ai.schemas.ai_response import AIResponse, WallHypothesis
from app.infrastructure.geometry.constraint_solver import (
    _angle_between_walls,
    apply_constraints,
)
from app.infrastructure.geometry.engine import GeometryEngine
from app.infrastructure.geometry.room_detector import detect_rooms
from app.infrastructure.geometry.snapper import snap_endpoints


# ── helpers ───────────────────────────────────────────────────────────────────

def _wall(x1: float, y1: float, x2: float, y2: float, wid: str = "w") -> Wall:
    return Wall(
        id=wid,
        axis=Segment2D(
            id=f"axis_{wid}",
            start=Point2D(x=x1, y=y1),
            end=Point2D(x=x2, y=y2),
        ),
        thickness_mm=120,
    )


def _rectangle_graph(w: float = 4000.0, h: float = 3000.0) -> PlanGraph:
    graph = PlanGraph()
    graph.add_wall(_wall(0, 0, w, 0, "w1"))
    graph.add_wall(_wall(w, 0, w, h, "w2"))
    graph.add_wall(_wall(w, h, 0, h, "w3"))
    graph.add_wall(_wall(0, h, 0, 0, "w4"))
    return graph


# ── snapper ───────────────────────────────────────────────────────────────────

class TestSnapper:
    def test_snaps_nearby_endpoints(self) -> None:
        graph = PlanGraph()
        # Two walls whose endpoints are 40mm apart (within default 50mm tolerance)
        graph.add_wall(_wall(0, 0, 1000, 0, "w1"))
        # Second wall starts 40mm away from first wall's end
        graph.add_wall(_wall(1040, 0, 2000, 0, "w2"))

        snapped = snap_endpoints(graph, tolerance_mm=50.0)
        walls = {w.id: w for w in snapped.walls()}

        # The endpoint at x=1040 should snap to x=1000 (or centroid ≈1020)
        assert walls["w1"].axis.end.x == pytest.approx(walls["w2"].axis.start.x, abs=1.0)

    def test_no_snap_when_too_far(self) -> None:
        graph = PlanGraph()
        graph.add_wall(_wall(0, 0, 1000, 0, "w1"))
        graph.add_wall(_wall(1200, 0, 2000, 0, "w2"))  # 200mm gap > 50mm tolerance

        snapped = snap_endpoints(graph, tolerance_mm=50.0)
        walls = {w.id: w for w in snapped.walls()}

        assert walls["w1"].axis.end.x == pytest.approx(1000.0, abs=1.0)
        assert walls["w2"].axis.start.x == pytest.approx(1200.0, abs=1.0)

    def test_empty_graph_unchanged(self) -> None:
        graph = PlanGraph()
        result = snap_endpoints(graph)
        assert result.wall_count() == 0


# ── room_detector ─────────────────────────────────────────────────────────────

class TestRoomDetector:
    def test_detects_rectangle_as_one_room(self) -> None:
        graph = _rectangle_graph()
        rooms = detect_rooms(graph, min_area_mm2=100_000.0)
        assert len(rooms) == 1

    def test_room_area_correct(self) -> None:
        graph = _rectangle_graph(w=4000.0, h=3000.0)
        rooms = detect_rooms(graph, min_area_mm2=100_000.0)
        assert len(rooms) == 1
        area = rooms[0].area_m2
        assert area == pytest.approx(12.0, rel=0.05)

    def test_l_shape_has_no_room(self) -> None:
        graph = PlanGraph()
        graph.add_wall(_wall(0, 0, 4000, 0, "w1"))
        graph.add_wall(_wall(4000, 0, 4000, 3000, "w2"))
        graph.add_wall(_wall(4000, 3000, 2000, 3000, "w3"))
        rooms = detect_rooms(graph, min_area_mm2=100_000.0)
        assert len(rooms) == 0

    def test_too_small_area_filtered(self) -> None:
        graph = _rectangle_graph(w=100.0, h=100.0)  # 0.01 m² < 1 m² default
        rooms = detect_rooms(graph)  # default min = 1 m²
        assert len(rooms) == 0


# ── constraint_solver ─────────────────────────────────────────────────────────

class TestConstraintSolver:
    def test_angle_between_perpendicular_walls(self) -> None:
        wa = _wall(0, 0, 1000, 0, "wa")
        wb = _wall(0, 0, 0, 1000, "wb")
        angle = _angle_between_walls(wa, wb)
        assert angle == pytest.approx(90.0, abs=0.1)

    def test_angle_between_parallel_walls(self) -> None:
        wa = _wall(0, 0, 1000, 0, "wa")
        wb = _wall(0, 500, 1000, 500, "wb")
        angle = _angle_between_walls(wa, wb)
        assert angle == pytest.approx(0.0, abs=0.1)

    def test_near_perpendicular_corrected(self) -> None:
        """A wall at 87° from horizontal should be corrected to 90°."""
        angle_rad = math.radians(87.0)
        graph = PlanGraph()
        # Horizontal reference wall
        graph.add_wall(_wall(0, 0, 4000, 0, "w1"))
        # Near-perpendicular wall (87° from horizontal)
        dx = math.cos(angle_rad) * 3000
        dy = math.sin(angle_rad) * 3000
        graph.add_wall(_wall(0, 0, dx, dy, "w2"))

        corrected = apply_constraints(graph)
        walls = {w.id: w for w in corrected.walls()}
        w2 = walls["w2"]

        # The corrected wall should be exactly perpendicular
        angle = _angle_between_walls(walls["w1"], w2)
        assert angle == pytest.approx(90.0, abs=1.0)


# ── full engine ───────────────────────────────────────────────────────────────

class TestGeometryEngine:
    def test_build_plan_returns_ok_for_valid_input(
        self,
        simple_ai_response: AIResponse,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
    ) -> None:
        engine = GeometryEngine()
        result = engine.build_plan(simple_ai_response, rectangle_primitive_set)
        assert isinstance(result, Ok)
        assert result.value.wall_count() == 4

    def test_build_plan_detects_room(
        self,
        simple_ai_response: AIResponse,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
    ) -> None:
        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        result = engine.build_plan(simple_ai_response, rectangle_primitive_set)
        assert isinstance(result, Ok)
        assert len(result.value.rooms()) >= 1

    def test_build_plan_empty_ai_response_returns_err(
        self,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
    ) -> None:
        from app.infrastructure.ai.base import Err

        engine = GeometryEngine()
        empty_response = AIResponse()
        result = engine.build_plan(empty_response, rectangle_primitive_set)
        assert isinstance(result, Err)

    def test_validate_runs_all_rules(
        self,
        simple_ai_response: AIResponse,
        rectangle_primitive_set: "PrimitiveSet",  # noqa: F821
    ) -> None:
        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        ok = engine.build_plan(simple_ai_response, rectangle_primitive_set)
        assert isinstance(ok, Ok)
        report = engine.validate(ok.value)
        # The report should be attached to the graph
        assert ok.value.get_validation_report() is report
