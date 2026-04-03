"""Opening entity (door or window)."""

from __future__ import annotations

from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.value_objects.confidence import ConfidenceScore
from app.domain.value_objects.coordinates import Point2D


class OpeningKind(StrEnum):
    """Type of wall opening."""

    DOOR = "door"
    WINDOW = "window"
    ARCHWAY = "archway"


class Opening(BaseModel):
    """A door, window or archway embedded in a wall.

    Attributes:
        id: Unique identifier.
        kind: Type of opening.
        wall_id: ID of the wall this opening belongs to.
        position: Centre of the opening on the wall centreline (mm).
        width_mm: Clear opening width in millimetres.
        height_mm: Clear opening height in millimetres (0 = unspecified).
        confidence: AI confidence score for this entity.
    """

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    kind: OpeningKind
    wall_id: str
    position: Point2D | None = None
    width_mm: float
    height_mm: float = 0.0
    confidence: ConfidenceScore = 1.0

    @field_validator("width_mm")
    @classmethod
    def _positive_width(cls, v: float) -> float:
        if v <= 0:
            raise ValueError(f"width_mm must be positive, got {v}")
        return v
