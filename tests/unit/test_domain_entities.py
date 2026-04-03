"""Unit tests for domain entities."""

from __future__ import annotations

import pytest

from app.domain.entities.dimension import Dimension
from app.domain.entities.opening import Opening, OpeningKind
from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.primitive_set import PrimitiveSet, TextBox
from app.domain.entities.room import Room
from app.domain.entities.validation_report import (
    Severity,
    ValidationFinding,
    ValidationReport,
)
from app.domain.entities.wall import Wall, WallType
from app.domain.value_objects.coordinates import BoundingBox, Point2D, Segment2D


# ── Wall ──────────────────────────────────────────────────────────────────────

class TestWall:
    def _make_wall(self, length: float = 1000.0, thickness: float = 120.0) -> Wall:
        return Wall(
            axis=Segment2D(
                start=Point2D(x=0.0, y=0.0),
                end=Point2D(x=length, y=0.0),
            ),
            thickness_mm=thickness,
            wall_type=WallType.PARTITION,
        )

    def test_length_delegates_to_axis(self) -> None:
        wall = self._make_wall(length=3500.0)
        assert wall.length_mm == pytest.approx(3500.0)

    def test_negative_thickness_raises(self) -> None:
        with pytest.raises(ValueError):
            self._make_wall(thickness=-1.0)

    def test_zero_thickness_raises(self) -> None:
        with pytest.raises(ValueError):
            self._make_wall(thickness=0.0)

    def test_wall_is_immutable(self) -> None:
        wall = self._make_wall()
        with pytest.raises(Exception):
            wall.thickness_mm = 200.0  # type: ignore[misc]


# ── Opening ───────────────────────────────────────────────────────────────────

class TestOpening:
    def test_valid_door(self) -> None:
        opening = Opening(kind=OpeningKind.DOOR, wall_id="w1", width_mm=820.0)
        assert opening.kind == OpeningKind.DOOR
        assert opening.width_mm == pytest.approx(820.0)

    def test_zero_width_raises(self) -> None:
        with pytest.raises(ValueError):
            Opening(kind=OpeningKind.DOOR, wall_id="w1", width_mm=0.0)

    def test_negative_width_raises(self) -> None:
        with pytest.raises(ValueError):
            Opening(kind=OpeningKind.WINDOW, wall_id="w2", width_mm=-100.0)


# ── Room ──────────────────────────────────────────────────────────────────────

class TestRoom:
    def _rectangle_room(self, w: float = 4000.0, h: float = 3000.0) -> Room:
        return Room(
            contour=[
                Point2D(x=0.0, y=0.0),
                Point2D(x=w, y=0.0),
                Point2D(x=w, y=h),
                Point2D(x=0.0, y=h),
            ]
        )

    def test_area_m2(self) -> None:
        room = self._rectangle_room(4000.0, 3000.0)
        assert room.area_m2 == pytest.approx(12.0)

    def test_area_mm2(self) -> None:
        room = self._rectangle_room(4000.0, 3000.0)
        assert room.area_mm2 == pytest.approx(12_000_000.0)

    def test_too_few_points_raises(self) -> None:
        with pytest.raises(ValueError):
            Room(contour=[Point2D(x=0.0, y=0.0), Point2D(x=1.0, y=0.0)])


# ── ValidationReport ─────────────────────────────────────────────────────────

class TestValidationReport:
    def test_no_findings_passes(self) -> None:
        report = ValidationReport(findings=[], is_closed=True)
        assert report.passed is True
        assert report.has_blocking_errors is False

    def test_error_finding_blocks(self) -> None:
        finding = ValidationFinding(
            severity=Severity.ERROR,
            message="No rooms detected.",
            rule_name="at_least_one_room",
        )
        report = ValidationReport(findings=[finding], is_closed=False)
        assert report.has_blocking_errors is True
        assert report.passed is False

    def test_warning_does_not_block(self) -> None:
        finding = ValidationFinding(
            severity=Severity.WARNING,
            message="Short wall detected.",
            rule_name="wall_min_length",
        )
        report = ValidationReport(findings=[finding], is_closed=True)
        assert report.has_blocking_errors is False
        assert report.passed is True

    def test_filters_by_severity(self) -> None:
        findings = [
            ValidationFinding(severity=Severity.ERROR, message="e1", rule_name="r1"),
            ValidationFinding(severity=Severity.WARNING, message="w1", rule_name="r2"),
            ValidationFinding(severity=Severity.INFO, message="i1", rule_name="r3"),
        ]
        report = ValidationReport(findings=findings, is_closed=True)
        assert len(report.errors) == 1
        assert len(report.warnings) == 1


# ── PlanGraph ─────────────────────────────────────────────────────────────────

def _make_rectangle_graph(w: float = 4000.0, h: float = 3000.0) -> PlanGraph:
    """Build a 4-wall rectangle PlanGraph."""
    graph = PlanGraph()
    walls = [
        Wall(axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=w, y=0)), thickness_mm=120),
        Wall(axis=Segment2D(start=Point2D(x=w, y=0), end=Point2D(x=w, y=h)), thickness_mm=120),
        Wall(axis=Segment2D(start=Point2D(x=w, y=h), end=Point2D(x=0, y=h)), thickness_mm=120),
        Wall(axis=Segment2D(start=Point2D(x=0, y=h), end=Point2D(x=0, y=0)), thickness_mm=120),
    ]
    for wall in walls:
        graph.add_wall(wall)
    return graph


class TestPlanGraph:
    def test_add_wall_creates_nodes_and_edge(self) -> None:
        graph = PlanGraph()
        wall = Wall(
            axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=1000, y=0)),
            thickness_mm=120,
        )
        graph.add_wall(wall)
        assert graph.wall_count() == 1
        assert graph.node_count() == 2

    def test_shared_node_deduplication(self) -> None:
        graph = _make_rectangle_graph()
        # 4 walls sharing 4 corners → 4 nodes
        assert graph.wall_count() == 4
        assert graph.node_count() == 4

    def test_rectangle_has_one_cycle(self) -> None:
        graph = _make_rectangle_graph()
        cycles = graph.find_cycles()
        assert len(cycles) == 1
        assert len(cycles[0]) == 4

    def test_l_shape_has_no_full_cycle(self) -> None:
        """An L-shaped (open) plan should have no closed cycles."""
        graph = PlanGraph()
        walls = [
            # Horizontal
            Wall(axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=4000, y=0)), thickness_mm=120),
            # Vertical up
            Wall(axis=Segment2D(start=Point2D(x=4000, y=0), end=Point2D(x=4000, y=3000)), thickness_mm=120),
            # Horizontal back (shorter)
            Wall(axis=Segment2D(start=Point2D(x=4000, y=3000), end=Point2D(x=2000, y=3000)), thickness_mm=120),
        ]
        for w in walls:
            graph.add_wall(w)
        cycles = graph.find_cycles()
        # No full closed loop
        assert len(cycles) == 0

    def test_add_and_retrieve_opening(self) -> None:
        graph = _make_rectangle_graph()
        opening = Opening(kind=OpeningKind.DOOR, wall_id="w1", width_mm=820.0)
        graph.add_opening(opening)
        assert graph.get_opening(opening.id) is opening

    def test_add_and_retrieve_room(self) -> None:
        graph = _make_rectangle_graph()
        room = Room(
            contour=[
                Point2D(x=0, y=0), Point2D(x=4000, y=0),
                Point2D(x=4000, y=3000), Point2D(x=0, y=3000),
            ]
        )
        graph.add_room(room)
        assert graph.get_room(room.id) is room
        assert len(graph.rooms()) == 1

    def test_serialisation_round_trip(self) -> None:
        graph = _make_rectangle_graph()
        room = Room(
            contour=[
                Point2D(x=0, y=0), Point2D(x=4000, y=0),
                Point2D(x=4000, y=3000), Point2D(x=0, y=3000),
            ]
        )
        graph.add_room(room)
        data = graph.to_dict()
        restored = PlanGraph.from_dict(data)
        assert restored.wall_count() == 4
        assert len(restored.rooms()) == 1

    def test_is_connected_for_rectangle(self) -> None:
        graph = _make_rectangle_graph()
        assert graph.is_connected() is True

    def test_is_not_connected_for_disconnected_walls(self) -> None:
        graph = PlanGraph()
        # Two isolated walls, not touching
        graph.add_wall(Wall(
            axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=1000, y=0)),
            thickness_mm=120,
        ))
        graph.add_wall(Wall(
            axis=Segment2D(start=Point2D(x=5000, y=5000), end=Point2D(x=6000, y=5000)),
            thickness_mm=120,
        ))
        assert graph.is_connected() is False
