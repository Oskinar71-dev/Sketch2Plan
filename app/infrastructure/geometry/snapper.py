"""Endpoint snapping — merges wall endpoints that are close together.

Resolves the most common sketch artifact: walls that nearly meet but
have small gaps due to imprecise drawing.
"""

from __future__ import annotations

import numpy as np

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.wall import Wall
from app.domain.value_objects.coordinates import Point2D, Segment2D

_DEFAULT_TOLERANCE_MM = 50.0


def snap_endpoints(
    graph: PlanGraph,
    tolerance_mm: float = _DEFAULT_TOLERANCE_MM,
) -> PlanGraph:
    """Return a new PlanGraph with nearby endpoints merged.

    Algorithm:
        1. Collect all unique wall endpoint coordinates.
        2. For each endpoint, find all others within *tolerance_mm*.
        3. Merge clusters to their centroid.
        4. Rebuild the graph with snapped walls.

    Args:
        graph:         Input PlanGraph (not modified).
        tolerance_mm:  Maximum distance between two endpoints to merge them.

    Returns:
        New PlanGraph with snapped topology.
    """
    walls = graph.walls()
    if not walls:
        return graph

    # Collect all endpoints
    endpoints: list[Point2D] = []
    for wall in walls:
        endpoints.append(wall.axis.start)
        endpoints.append(wall.axis.end)

    snapped = _cluster_and_snap(endpoints, tolerance_mm)
    point_to_snapped = dict(zip(
        [_key(p) for p in endpoints],
        snapped,
    ))

    # Rebuild graph with snapped walls
    new_graph = PlanGraph(graph_id=graph.id)
    for wall in walls:
        s_start = point_to_snapped.get(_key(wall.axis.start), wall.axis.start)
        s_end = point_to_snapped.get(_key(wall.axis.end), wall.axis.end)

        new_axis = Segment2D(
            id=wall.axis.id,
            start=s_start,
            end=s_end,
        )
        # Skip zero-length walls produced by collapsing endpoints
        if new_axis.length_mm < 1.0:
            continue

        new_wall = Wall(
            id=wall.id,
            axis=new_axis,
            thickness_mm=wall.thickness_mm,
            wall_type=wall.wall_type,
            confidence=wall.confidence,
            stroke_refs=wall.stroke_refs,
            opening_ids=wall.opening_ids,
        )
        new_graph.add_wall(new_wall)

    # Copy openings, rooms, dimensions
    for opening in graph.openings():
        new_graph.add_opening(opening)
    for room in graph.rooms():
        new_graph.add_room(room)
    for dim in graph.dimensions():
        new_graph.add_dimension(dim)

    return new_graph


def _key(p: Point2D) -> str:
    return f"{p.x:.4f},{p.y:.4f}"


def _cluster_and_snap(
    points: list[Point2D],
    tolerance_mm: float,
) -> list[Point2D]:
    """Cluster nearby points and return each point replaced by its cluster centroid."""
    if not points:
        return []

    coords = np.array([[p.x, p.y] for p in points], dtype=np.float64)
    n = len(coords)
    assignment = list(range(n))  # cluster id per point

    # Greedy single-linkage merging
    next_cluster_id = n
    cluster_coords: dict[int, list[int]] = {i: [i] for i in range(n)}

    for i in range(n):
        ci = assignment[i]
        for j in range(i + 1, n):
            cj = assignment[j]
            if ci == cj:
                continue
            dist = float(np.linalg.norm(coords[i] - coords[j]))
            if dist <= tolerance_mm:
                # Merge cluster cj into ci
                for k in cluster_coords[cj]:
                    assignment[k] = ci
                cluster_coords[ci].extend(cluster_coords[cj])
                del cluster_coords[cj]

    # Compute centroid per cluster
    centroids: dict[int, Point2D] = {}
    for cid, members in cluster_coords.items():
        member_coords = coords[members]
        cx, cy = member_coords.mean(axis=0)
        centroids[cid] = Point2D(x=float(cx), y=float(cy))

    return [centroids[assignment[i]] for i in range(n)]
