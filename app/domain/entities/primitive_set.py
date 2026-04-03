"""PrimitiveSet entity — CV detection results in millimetres."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.domain.value_objects.coordinates import BoundingBox, Point2D, Segment2D


class TextBox(BaseModel):
    """A bounding box around detected text in the sketch."""

    model_config = ConfigDict(frozen=True)

    id: str
    bounds: BoundingBox
    raw_text: str = ""


class PrimitiveSet(BaseModel):
    """Collection of detected geometric primitives from the CV pipeline.

    All coordinates are in millimetres.

    Attributes:
        segments: Detected line segments.
        corners: Detected corner / intersection points.
        text_boxes: Bounding boxes of detected text regions.
    """

    model_config = ConfigDict(frozen=True)

    segments: list[Segment2D]
    corners: list[Point2D]
    text_boxes: list[TextBox]

    def get_segment(self, seg_id: str) -> Segment2D | None:
        """Look up a segment by its ID."""
        for seg in self.segments:
            if seg.id == seg_id:
                return seg
        return None
