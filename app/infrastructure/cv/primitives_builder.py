"""Convert raw CV detections to domain PrimitiveSet (in millimetres).

This is the single point of pixel → millimetre conversion.
No other module may perform this conversion.
"""

from __future__ import annotations

from uuid import uuid4

from app.domain.entities.primitive_set import PrimitiveSet, TextBox
from app.domain.value_objects.coordinates import BoundingBox, Point2D, Segment2D
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.cv.detector import RawDetection


def build_primitive_set(
    detection: RawDetection,
    scale: ScaleReference,
) -> PrimitiveSet:
    """Convert a RawDetection to a PrimitiveSet in millimetres.

    Args:
        detection: Raw pixel-coordinate detections from the CV pipeline.
        scale:     Scale reference for pixel-to-mm conversion.

    Returns:
        PrimitiveSet with all coordinates in millimetres.
    """
    segments = _convert_segments(detection.segments, scale)
    corners = _convert_corners(detection.corners, scale)
    text_boxes = _convert_text_regions(detection.text_regions, scale)

    return PrimitiveSet(
        segments=segments,
        corners=corners,
        text_boxes=text_boxes,
    )


def _convert_segments(
    raw: list[tuple[int, int, int, int]],
    scale: ScaleReference,
) -> list[Segment2D]:
    """Convert pixel segments to mm Segment2D objects."""
    result: list[Segment2D] = []
    for i, (x1, y1, x2, y2) in enumerate(raw):
        seg = Segment2D(
            id=f"s{i}",
            start=Point2D(
                x=scale.pixels_to_mm(float(x1)),
                y=scale.pixels_to_mm(float(y1)),
            ),
            end=Point2D(
                x=scale.pixels_to_mm(float(x2)),
                y=scale.pixels_to_mm(float(y2)),
            ),
        )
        result.append(seg)
    return result


def _convert_corners(
    raw: list[tuple[int, int]],
    scale: ScaleReference,
) -> list[Point2D]:
    """Convert pixel corners to mm Point2D objects."""
    return [
        Point2D(
            x=scale.pixels_to_mm(float(x)),
            y=scale.pixels_to_mm(float(y)),
        )
        for x, y in raw
    ]


def _convert_text_regions(
    raw: list[tuple[int, int, int, int]],
    scale: ScaleReference,
) -> list[TextBox]:
    """Convert pixel text bounding boxes to mm TextBox objects."""
    result: list[TextBox] = []
    for i, (x, y, w, h) in enumerate(raw):
        x_mm = scale.pixels_to_mm(float(x))
        y_mm = scale.pixels_to_mm(float(y))
        w_mm = scale.pixels_to_mm(float(w))
        h_mm = scale.pixels_to_mm(float(h))
        box = TextBox(
            id=f"t{i}",
            bounds=BoundingBox(
                min_x=x_mm,
                min_y=y_mm,
                max_x=x_mm + w_mm,
                max_y=y_mm + h_mm,
            ),
        )
        result.append(box)
    return result
