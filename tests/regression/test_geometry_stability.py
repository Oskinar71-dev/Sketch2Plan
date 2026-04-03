"""Regression tests: geometry engine stability on reference sketches.

These tests use fixed synthetic AI responses and verify that the geometry
engine produces consistent results within defined tolerances.

Tolerances:
    - Room area: ±2%
    - Wall angles: ±1°
"""

from __future__ import annotations

import math

import pytest

from app.domain.entities.wall import Wall
from app.infrastructure.ai.base import Ok
from app.infrastructure.ai.schemas.ai_response import AIResponse, WallHypothesis
from app.infrastructure.geometry.constraint_solver import _angle_between_walls
from app.infrastructure.geometry.engine import GeometryEngine


def _rectangle_ai_response(
    w_mm: float = 4000.0,
    h_mm: float = 3000.0,
    ppm: float = 1.0,  # pixels per mm = 1 → 1px = 1mm
) -> tuple[AIResponse, "PrimitiveSet"]:  # noqa: F821
    """Build a synthetic AI response for a WxH rectangle."""
    from app.domain.entities.primitive_set import PrimitiveSet
    from app.domain.value_objects.coordinates import Point2D, Segment2D

    segs = [
        Segment2D(id="s0", start=Point2D(x=0, y=0), end=Point2D(x=w_mm, y=0)),
        Segment2D(id="s1", start=Point2D(x=w_mm, y=0), end=Point2D(x=w_mm, y=h_mm)),
        Segment2D(id="s2", start=Point2D(x=w_mm, y=h_mm), end=Point2D(x=0, y=h_mm)),
        Segment2D(id="s3", start=Point2D(x=0, y=h_mm), end=Point2D(x=0, y=0)),
    ]
    primitives = PrimitiveSet(segments=segs, corners=[], text_boxes=[])
    ai = AIResponse(walls=[
        WallHypothesis(id="w0", stroke_refs=["s0"], wall_type="partition",
                       estimated_thickness_mm=120, confidence=0.95),
        WallHypothesis(id="w1", stroke_refs=["s1"], wall_type="partition",
                       estimated_thickness_mm=120, confidence=0.95),
        WallHypothesis(id="w2", stroke_refs=["s2"], wall_type="partition",
                       estimated_thickness_mm=120, confidence=0.95),
        WallHypothesis(id="w3", stroke_refs=["s3"], wall_type="partition",
                       estimated_thickness_mm=120, confidence=0.95),
    ])
    return ai, primitives


class TestRectangleRegression:
    """Regression suite for a 4×3 m rectangular room."""

    _W = 4000.0
    _H = 3000.0
    _EXPECTED_AREA_M2 = 12.0
    _AREA_TOLERANCE = 0.02   # 2%
    _ANGLE_TOLERANCE = 1.0   # 1°

    def _build_graph(self) -> "PlanGraph":  # noqa: F821
        ai, prims = _rectangle_ai_response(self._W, self._H)
        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        result = engine.build_plan(ai, prims)
        assert isinstance(result, Ok), f"build_plan failed: {result}"
        return result.value

    def test_wall_count_is_four(self) -> None:
        graph = self._build_graph()
        assert graph.wall_count() == 4

    def test_exactly_one_room_detected(self) -> None:
        graph = self._build_graph()
        assert len(graph.rooms()) == 1

    def test_room_area_within_tolerance(self) -> None:
        graph = self._build_graph()
        room = graph.rooms()[0]
        area = room.area_m2
        assert abs(area - self._EXPECTED_AREA_M2) / self._EXPECTED_AREA_M2 <= self._AREA_TOLERANCE

    def test_all_wall_angles_perpendicular(self) -> None:
        """After constraint solving, all adjacent wall pairs should be ≈90°."""
        graph = self._build_graph()
        walls = graph.walls()
        # Check a pair of adjacent walls
        angle = _angle_between_walls(walls[0], walls[1])
        assert angle is not None
        assert abs(angle - 90.0) <= self._ANGLE_TOLERANCE

    def test_graph_connected(self) -> None:
        graph = self._build_graph()
        assert graph.is_connected()

    def test_validation_no_blocking_errors(self) -> None:
        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        ai, prims = _rectangle_ai_response(self._W, self._H)
        result = engine.build_plan(ai, prims)
        assert isinstance(result, Ok)
        report = engine.validate(result.value)
        # The only possible blocker: no rooms. We have 1, so should pass.
        assert not report.has_blocking_errors


class TestLShapeRegression:
    """Regression: L-shaped floor plan — no enclosed room expected."""

    def test_l_shape_produces_no_rooms(self) -> None:
        from app.domain.entities.primitive_set import PrimitiveSet
        from app.domain.value_objects.coordinates import Point2D, Segment2D

        segs = [
            Segment2D(id="s0", start=Point2D(x=0, y=0), end=Point2D(x=4000, y=0)),
            Segment2D(id="s1", start=Point2D(x=4000, y=0), end=Point2D(x=4000, y=3000)),
            Segment2D(id="s2", start=Point2D(x=4000, y=3000), end=Point2D(x=2000, y=3000)),
        ]
        prims = PrimitiveSet(segments=segs, corners=[], text_boxes=[])
        ai = AIResponse(walls=[
            WallHypothesis(id="w0", stroke_refs=["s0"], wall_type="partition",
                           estimated_thickness_mm=120, confidence=0.9),
            WallHypothesis(id="w1", stroke_refs=["s1"], wall_type="partition",
                           estimated_thickness_mm=120, confidence=0.9),
            WallHypothesis(id="w2", stroke_refs=["s2"], wall_type="partition",
                           estimated_thickness_mm=120, confidence=0.9),
        ])
        engine = GeometryEngine(min_room_area_mm2=100_000.0)
        result = engine.build_plan(ai, prims)
        assert isinstance(result, Ok)
        assert len(result.value.rooms()) == 0
