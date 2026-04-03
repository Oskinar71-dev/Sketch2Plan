"""Unit tests for domain validation rules."""

from __future__ import annotations

import pytest

from app.domain.entities.opening import Opening, OpeningKind
from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.room import Room
from app.domain.entities.wall import Wall, WallType
from app.domain.rules.plan_rules import (
    AtLeastOneRoomRule,
    GraphConnectedRule,
    NoOrphanWallsRule,
    OpeningFitsWallRule,
    WallMinLengthRule,
)
from app.domain.value_objects.coordinates import Point2D, Segment2D


def _rectangle_graph(w: float = 4000.0, h: float = 3000.0) -> PlanGraph:
    graph = PlanGraph()
    for start, end in [
        ((0, 0), (w, 0)),
        ((w, 0), (w, h)),
        ((w, h), (0, h)),
        ((0, h), (0, 0)),
    ]:
        graph.add_wall(Wall(
            axis=Segment2D(
                start=Point2D(x=start[0], y=start[1]),
                end=Point2D(x=end[0], y=end[1]),
            ),
            thickness_mm=120,
        ))
    return graph


class TestNoOrphanWallsRule:
    def test_connected_graph_passes(self) -> None:
        graph = _rectangle_graph()
        result = NoOrphanWallsRule().evaluate(graph)
        assert result.passed is True

    def test_empty_graph_passes(self) -> None:
        graph = PlanGraph()
        result = NoOrphanWallsRule().evaluate(graph)
        assert result.passed is True


class TestAtLeastOneRoomRule:
    def test_fails_when_no_rooms(self) -> None:
        graph = _rectangle_graph()
        result = AtLeastOneRoomRule().evaluate(graph)
        assert result.passed is False
        assert result.severity == "error"

    def test_passes_when_room_added(self) -> None:
        graph = _rectangle_graph()
        graph.add_room(Room(
            contour=[
                Point2D(x=0, y=0), Point2D(x=4000, y=0),
                Point2D(x=4000, y=3000), Point2D(x=0, y=3000),
            ]
        ))
        result = AtLeastOneRoomRule().evaluate(graph)
        assert result.passed is True


class TestWallMinLengthRule:
    def test_passes_for_long_walls(self) -> None:
        graph = _rectangle_graph()
        result = WallMinLengthRule(min_length_mm=80.0).evaluate(graph)
        assert result.passed is True
        assert result.severity == "info"

    def test_warns_for_short_wall(self) -> None:
        graph = PlanGraph()
        graph.add_wall(Wall(
            axis=Segment2D(
                start=Point2D(x=0, y=0),
                end=Point2D(x=50, y=0),  # 50 mm < 80 mm
            ),
            thickness_mm=120,
        ))
        result = WallMinLengthRule(min_length_mm=80.0).evaluate(graph)
        assert result.passed is False
        assert result.severity == "warning"


class TestOpeningFitsWallRule:
    def test_opening_fits_passes(self) -> None:
        graph = _rectangle_graph()
        walls = graph.walls()
        opening = Opening(
            kind=OpeningKind.DOOR,
            wall_id=walls[0].id,
            width_mm=820.0,  # 820 mm << 4000 mm wall
        )
        graph.add_opening(opening)
        result = OpeningFitsWallRule().evaluate(graph)
        assert result.passed is True

    def test_opening_too_wide_warns(self) -> None:
        graph = _rectangle_graph()
        walls = graph.walls()
        opening = Opening(
            kind=OpeningKind.DOOR,
            wall_id=walls[0].id,
            width_mm=5000.0,  # wider than 4000 mm wall
        )
        graph.add_opening(opening)
        result = OpeningFitsWallRule().evaluate(graph)
        assert result.passed is False
        assert result.severity == "warning"

    def test_opening_with_unknown_wall_id_warns(self) -> None:
        graph = _rectangle_graph()
        opening = Opening(kind=OpeningKind.DOOR, wall_id="nonexistent", width_mm=820.0)
        graph.add_opening(opening)
        result = OpeningFitsWallRule().evaluate(graph)
        assert result.passed is False


class TestGraphConnectedRule:
    def test_connected_graph_passes(self) -> None:
        graph = _rectangle_graph()
        result = GraphConnectedRule().evaluate(graph)
        assert result.passed is True

    def test_disconnected_graph_fails(self) -> None:
        graph = PlanGraph()
        graph.add_wall(Wall(
            axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=1000, y=0)),
            thickness_mm=120,
        ))
        graph.add_wall(Wall(
            axis=Segment2D(start=Point2D(x=5000, y=5000), end=Point2D(x=6000, y=5000)),
            thickness_mm=120,
        ))
        result = GraphConnectedRule().evaluate(graph)
        assert result.passed is False
        assert result.severity == "error"
