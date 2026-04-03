"""2D geometric value objects — all units in millimetres."""

from __future__ import annotations

import math
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field
from shapely.geometry import LineString, Point


class Point2D(BaseModel):
    """An immutable 2D point in millimetres."""

    model_config = ConfigDict(frozen=True)

    x: float
    y: float

    def distance_to(self, other: Point2D) -> float:
        """Euclidean distance in millimetres."""
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)

    def midpoint(self, other: Point2D) -> Point2D:
        """Midpoint between this point and *other*."""
        return Point2D(x=(self.x + other.x) / 2, y=(self.y + other.y) / 2)

    def to_shapely(self) -> Point:
        """Convert to a Shapely Point."""
        return Point(self.x, self.y)

    def __add__(self, other: Point2D) -> Point2D:
        return Point2D(x=self.x + other.x, y=self.y + other.y)

    def __sub__(self, other: Point2D) -> Point2D:
        return Point2D(x=self.x - other.x, y=self.y - other.y)

    def __mul__(self, scalar: float) -> Point2D:
        return Point2D(x=self.x * scalar, y=self.y * scalar)

    def __truediv__(self, scalar: float) -> Point2D:
        return Point2D(x=self.x / scalar, y=self.y / scalar)


class Segment2D(BaseModel):
    """An oriented line segment between two 2D points (millimetres)."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    start: Point2D
    end: Point2D

    @property
    def length_mm(self) -> float:
        """Length of the segment in millimetres."""
        return self.start.distance_to(self.end)

    @property
    def midpoint(self) -> Point2D:
        """Midpoint of the segment."""
        return self.start.midpoint(self.end)

    @property
    def angle_deg(self) -> float:
        """Angle from the positive x-axis, in degrees [0, 360)."""
        dx = self.end.x - self.start.x
        dy = self.end.y - self.start.y
        return math.degrees(math.atan2(dy, dx)) % 360

    def direction_vector(self) -> tuple[float, float]:
        """Unit direction vector (dx, dy)."""
        length = self.length_mm
        if length == 0.0:
            return (0.0, 0.0)
        dx = (self.end.x - self.start.x) / length
        dy = (self.end.y - self.start.y) / length
        return (dx, dy)

    def to_shapely(self) -> LineString:
        """Convert to a Shapely LineString."""
        return LineString([(self.start.x, self.start.y), (self.end.x, self.end.y)])

    @classmethod
    def from_pixel_coords(
        cls,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        pixels_per_mm: float,
        seg_id: str | None = None,
    ) -> Segment2D:
        """Construct a Segment2D from pixel coordinates and a px/mm ratio."""
        kwargs: dict[str, object] = {
            "start": Point2D(x=x1 / pixels_per_mm, y=y1 / pixels_per_mm),
            "end": Point2D(x=x2 / pixels_per_mm, y=y2 / pixels_per_mm),
        }
        if seg_id is not None:
            kwargs["id"] = seg_id
        return cls(**kwargs)


class BoundingBox(BaseModel):
    """Axis-aligned bounding box in millimetres."""

    model_config = ConfigDict(frozen=True)

    min_x: float
    min_y: float
    max_x: float
    max_y: float

    @property
    def width_mm(self) -> float:
        return self.max_x - self.min_x

    @property
    def height_mm(self) -> float:
        return self.max_y - self.min_y

    @property
    def area_mm2(self) -> float:
        return self.width_mm * self.height_mm

    @property
    def center(self) -> Point2D:
        return Point2D(
            x=(self.min_x + self.max_x) / 2,
            y=(self.min_y + self.max_y) / 2,
        )

    @classmethod
    def from_points(cls, points: list[Point2D]) -> BoundingBox:
        """Compute the bounding box of a list of points."""
        if not points:
            raise ValueError("Cannot compute bounding box of empty point list.")
        xs = [p.x for p in points]
        ys = [p.y for p in points]
        return cls(min_x=min(xs), min_y=min(ys), max_x=max(xs), max_y=max(ys))
