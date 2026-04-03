"""Room detection — finds enclosed rooms from the wall graph.

Uses NetworkX cycle_basis() to find all minimal cycles. Each cycle whose
area meets the minimum threshold is registered as a Room.
"""

from __future__ import annotations

from shapely.geometry import Polygon

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.room import Room
from app.domain.value_objects.coordinates import Point2D

# Rooms smaller than this are considered noise (1 m² = 1_000_000 mm²)
_MIN_ROOM_AREA_MM2 = 1_000_000.0


def detect_rooms(
    graph: PlanGraph,
    min_area_mm2: float = _MIN_ROOM_AREA_MM2,
) -> list[Room]:
    """Detect all enclosed rooms from the graph topology.

    Algorithm:
        1. Find all minimal cycles via NetworkX cycle_basis().
        2. Convert each cycle to a Shapely Polygon.
        3. Keep polygons with area ≥ min_area_mm2.
        4. Create a Room entity for each valid polygon.

    Args:
        graph:          PlanGraph to analyse.
        min_area_mm2:   Minimum room area in mm² (default 1 m²).

    Returns:
        List of detected Room entities (not yet added to the graph).
    """
    cycles = graph.find_cycles()
    rooms: list[Room] = []

    for cycle in cycles:
        contour = _cycle_to_contour(graph, cycle)
        if contour is None:
            continue

        polygon = Polygon([(p.x, p.y) for p in contour])
        if not polygon.is_valid:
            polygon = polygon.buffer(0)  # attempt repair

        if polygon.area < min_area_mm2:
            continue

        # Extract wall IDs for walls that form this cycle
        wall_ids = _wall_ids_for_cycle(graph, cycle)

        rooms.append(Room(contour=contour, wall_ids=wall_ids))

    return rooms


def _cycle_to_contour(
    graph: PlanGraph,
    cycle: list[str],
) -> list[Point2D] | None:
    """Convert a node-key cycle to a list of Point2D contour vertices."""
    try:
        return [graph.get_node_point(key) for key in cycle]
    except KeyError:
        return None


def _wall_ids_for_cycle(
    graph: PlanGraph,
    cycle: list[str],
) -> list[str]:
    """Collect IDs of walls whose both endpoints are in the cycle."""
    cycle_set = set(cycle)
    result: list[str] = []
    for wall in graph.walls():
        u_v = graph.nodes_for_wall(wall.id)
        if u_v is None:
            continue
        u, v = u_v
        if u in cycle_set and v in cycle_set:
            result.append(wall.id)
    return result
