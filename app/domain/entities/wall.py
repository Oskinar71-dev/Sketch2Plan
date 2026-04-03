"""Wall entity."""

from __future__ import annotations

from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.value_objects.confidence import ConfidenceScore
from app.domain.value_objects.coordinates import Segment2D


class WallType(StrEnum):
    """Architectural wall classification."""

    EXTERIOR = "exterior"
    PARTITION = "partition"
    STRUCTURAL = "structural"
    UNKNOWN = "unknown"


class Wall(BaseModel):
    """An architectural wall represented as a centreline segment with thickness.

    Attributes:
        id: Unique identifier.
        axis: Centreline segment in millimetres.
        thickness_mm: Wall thickness in millimetres.
        wall_type: Architectural classification.
        confidence: AI confidence score for this entity.
        stroke_refs: IDs of CV primitive segments that produced this wall.
        opening_ids: IDs of Opening entities embedded in this wall.
    """

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    axis: Segment2D
    thickness_mm: float
    wall_type: WallType = WallType.UNKNOWN
    confidence: ConfidenceScore = 1.0
    stroke_refs: list[str] = Field(default_factory=list)
    opening_ids: list[str] = Field(default_factory=list)

    @field_validator("thickness_mm")
    @classmethod
    def _positive_thickness(cls, v: float) -> float:
        if v <= 0:
            raise ValueError(f"thickness_mm must be positive, got {v}")
        return v

    @property
    def length_mm(self) -> float:
        """Length of the wall centreline in millimetres."""
        return self.axis.length_mm
