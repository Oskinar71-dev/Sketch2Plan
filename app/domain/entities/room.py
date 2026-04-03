"""Room entity."""

from __future__ import annotations

from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator
from shapely.geometry import Polygon

from app.domain.value_objects.coordinates import Point2D


class Room(BaseModel):
    """A closed architectural space defined by a polygon contour.

    Attributes:
        id: Unique identifier.
        name: Human-readable label (e.g. "Living room").
        contour: Ordered list of corner points forming a closed polygon (mm).
        wall_ids: IDs of walls bounding this room.
    """

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = ""
    contour: list[Point2D]
    wall_ids: list[str] = Field(default_factory=list)

    @field_validator("contour")
    @classmethod
    def _minimum_contour(cls, v: list[Point2D]) -> list[Point2D]:
        if len(v) < 3:
            raise ValueError(f"Room contour must have ≥3 points, got {len(v)}")
        return v

    def to_shapely(self) -> Polygon:
        """Convert contour to a Shapely Polygon."""
        coords = [(p.x, p.y) for p in self.contour]
        return Polygon(coords)

    @property
    def area_m2(self) -> float:
        """Room area in square metres."""
        return self.to_shapely().area / 1_000_000

    @property
    def area_mm2(self) -> float:
        """Room area in square millimetres."""
        return self.to_shapely().area
