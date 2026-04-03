"""Domain value objects."""

from app.domain.value_objects.confidence import ConfidenceScore
from app.domain.value_objects.coordinates import BoundingBox, Point2D, Segment2D
from app.domain.value_objects.scale import ScaleReference
from app.domain.value_objects.units import MM, Pixel

__all__ = [
    "BoundingBox",
    "ConfidenceScore",
    "MM",
    "Pixel",
    "Point2D",
    "ScaleReference",
    "Segment2D",
]
