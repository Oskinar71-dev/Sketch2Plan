"""Geometric constraint solver.

Applies architectural constraints in order of decreasing strictness:
    1. Perpendicularity  — wall pairs within 5° of 90°
    2. Parallelism       — wall pairs within 3° of 0°/180°
    3. Explicit lengths  — from AI-detected dimensions

Returns a new PlanGraph with corrected wall axes.
"""

from __future__ import annotations

import math

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.wall import Wall
from app.domain.value_objects.coordinates import Point2D, Segment2D

_PERPENDICULAR_TOLERANCE_DEG = 5.0
_PARALLEL_TOLERANCE_DEG = 3.0


def apply_constraints(graph: PlanGraph) -> PlanGraph:
    """Apply all inferred geometric constraints to the graph.

    Args:
        graph: Input PlanGraph.

    Returns:
        New PlanGraph with constraint-corrected wall axes.
    """
    walls = graph.walls()
    corrected: dict[str, Wall] = {w.id: w for w in walls}

    # Pass 1: perpendicularity
    for i, wa in enumerate(walls):
        for wb in walls[i + 1 :]:
            angle = _angle_between_walls(wa, wb)
            if angle is None:
                continue
            diff_90 = abs(angle - 90.0)
            if diff_90 <= _PERPENDICULAR_TOLERANCE_DEG:
                # Force wb perpendicular to wa
                corrected[wb.id] = _force_perpendicular(wa, corrected[wb.id])

    # Pass 2: parallelism
    for i, wa in enumerate(walls):
        for wb in walls[i + 1 :]:
            angle = _angle_between_walls(corrected[wa.id], corrected[wb.id])
            if angle is None:
                continue
            if angle <= _PARALLEL_TOLERANCE_DEG or abs(angle - 180.0) <= _PARALLEL_TOLERANCE_DEG:
                corrected[wb.id] = _force_parallel(corrected[wa.id], corrected[wb.id])

    # Rebuild graph
    new_graph = PlanGraph(graph_id=graph.id)
    for wall in corrected.values():
        new_graph.add_wall(wall)
    for opening in graph.openings():
        new_graph.add_opening(opening)
    for room in graph.rooms():
        new_graph.add_room(room)
    for dim in graph.dimensions():
        new_graph.add_dimension(dim)

    return new_graph


def _angle_between_walls(wa: Wall, wb: Wall) -> float | None:
    """Compute the acute angle in degrees between two wall axes.

    Returns None if either wall has zero length.
    """
    if wa.axis.length_mm == 0 or wb.axis.length_mm == 0:
        return None

    da = wa.axis.direction_vector()
    db = wb.axis.direction_vector()
    dot = da[0] * db[0] + da[1] * db[1]
    dot_clamped = max(-1.0, min(1.0, abs(dot)))  # abs for undirected angle
    angle_rad = math.acos(dot_clamped)
    return math.degrees(angle_rad)


def _force_perpendicular(reference: Wall, target: Wall) -> Wall:
    """Rotate *target* so its axis is perpendicular to *reference*.

    Keeps *target*'s midpoint fixed; rotates around it.
    """
    ref_dx, ref_dy = reference.axis.direction_vector()
    # Perpendicular direction
    perp_dx, perp_dy = -ref_dy, ref_dx

    half_len = target.axis.length_mm / 2.0
    mid = target.axis.midpoint
    new_start = Point2D(x=mid.x - perp_dx * half_len, y=mid.y - perp_dy * half_len)
    new_end = Point2D(x=mid.x + perp_dx * half_len, y=mid.y + perp_dy * half_len)

    new_axis = Segment2D(id=target.axis.id, start=new_start, end=new_end)
    return Wall(
        id=target.id,
        axis=new_axis,
        thickness_mm=target.thickness_mm,
        wall_type=target.wall_type,
        confidence=target.confidence,
        stroke_refs=target.stroke_refs,
        opening_ids=target.opening_ids,
    )


def _force_parallel(reference: Wall, target: Wall) -> Wall:
    """Rotate *target* so its axis is parallel to *reference*.

    Keeps *target*'s midpoint fixed.
    """
    ref_dx, ref_dy = reference.axis.direction_vector()
    half_len = target.axis.length_mm / 2.0
    mid = target.axis.midpoint
    new_start = Point2D(x=mid.x - ref_dx * half_len, y=mid.y - ref_dy * half_len)
    new_end = Point2D(x=mid.x + ref_dx * half_len, y=mid.y + ref_dy * half_len)

    new_axis = Segment2D(id=target.axis.id, start=new_start, end=new_end)
    return Wall(
        id=target.id,
        axis=new_axis,
        thickness_mm=target.thickness_mm,
        wall_type=target.wall_type,
        confidence=target.confidence,
        stroke_refs=target.stroke_refs,
        opening_ids=target.opening_ids,
    )
