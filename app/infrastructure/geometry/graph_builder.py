"""Build the initial PlanGraph from AI hypotheses.

This module converts AIResponse wall hypotheses into domain Wall entities
by fitting axis segments from CV primitive stroke references.
"""

from __future__ import annotations

import math

import numpy as np

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.primitive_set import PrimitiveSet
from app.domain.entities.wall import Wall, WallType
from app.domain.value_objects.confidence import ConfidenceScore
from app.domain.value_objects.coordinates import Point2D, Segment2D
from app.infrastructure.ai.schemas.ai_response import AIResponse, WallHypothesis


def build_graph_from_ai_response(
    ai_response: AIResponse,
    primitives: PrimitiveSet,
) -> PlanGraph:
    """Construct an initial PlanGraph from AI hypotheses and CV primitives.

    For each WallHypothesis:
        1. Collect referenced primitive segments.
        2. Fit a best-fit axis line through their endpoints.
        3. Create a Wall entity with the fitted axis.

    Args:
        ai_response: Structured AI output.
        primitives:  CV primitive set (coordinates in mm).

    Returns:
        A PlanGraph with walls inserted. Rooms/openings are populated
        by subsequent pipeline steps.
    """
    graph = PlanGraph()

    for wall_hyp in ai_response.walls:
        wall = _build_wall(wall_hyp, primitives)
        if wall is not None:
            graph.add_wall(wall)

    return graph


def _build_wall(
    hyp: WallHypothesis,
    primitives: PrimitiveSet,
) -> Wall | None:
    """Build a Wall from a WallHypothesis.

    Falls back to the first referenced segment's geometry if fitting fails.
    Returns None if no valid geometry can be established.
    """
    refs = [primitives.get_segment(ref_id) for ref_id in hyp.stroke_refs]
    valid_segs = [s for s in refs if s is not None]

    if not valid_segs:
        # No stroke references found — skip this wall
        return None

    if len(valid_segs) == 1:
        axis = valid_segs[0]
    else:
        axis = _fit_axis(valid_segs)

    try:
        wall_type = WallType(hyp.wall_type)
    except ValueError:
        wall_type = WallType.UNKNOWN

    return Wall(
        id=hyp.id,
        axis=Segment2D(
            id=f"axis_{hyp.id}",
            start=axis.start,
            end=axis.end,
        ),
        thickness_mm=hyp.estimated_thickness_mm,
        wall_type=wall_type,
        confidence=hyp.confidence,
        stroke_refs=hyp.stroke_refs,
    )


def _fit_axis(segments: list[Segment2D]) -> Segment2D:
    """Fit a best-axis segment through a set of line segment endpoints.

    Uses PCA on all endpoints to find the principal direction, then projects
    all points onto that direction to find the extremes.

    Args:
        segments: Non-empty list of Segment2D objects.

    Returns:
        A single Segment2D representing the best-fit axis.
    """
    points: list[tuple[float, float]] = []
    for seg in segments:
        points.append((seg.start.x, seg.start.y))
        points.append((seg.end.x, seg.end.y))

    pts = np.array(points, dtype=np.float64)
    centroid = pts.mean(axis=0)
    centred = pts - centroid

    # PCA via SVD
    _, _, vt = np.linalg.svd(centred, full_matrices=False)
    direction = vt[0]  # principal axis

    # Project all points onto the principal axis
    projections = centred @ direction
    min_idx = int(np.argmin(projections))
    max_idx = int(np.argmax(projections))

    p_start = centroid + projections[min_idx] * direction
    p_end = centroid + projections[max_idx] * direction

    return Segment2D(
        start=Point2D(x=float(p_start[0]), y=float(p_start[1])),
        end=Point2D(x=float(p_end[0]), y=float(p_end[1])),
    )
