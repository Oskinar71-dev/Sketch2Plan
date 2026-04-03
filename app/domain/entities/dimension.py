"""Dimension entity — a measured distance annotation."""

from __future__ import annotations

from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.value_objects.confidence import ConfidenceScore
from app.domain.value_objects.coordinates import Point2D


class Dimension(BaseModel):
    """A linear dimension annotation on the plan.

    Attributes:
        id: Unique identifier.
        value_mm: Measured length in millimetres.
        start_ref: Start point of the measured segment (mm).
        end_ref: End point of the measured segment (mm).
        label: Optional human-readable label (e.g. "3500").
        confidence: AI confidence for auto-detected dimensions.
    """

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    value_mm: float
    start_ref: Point2D
    end_ref: Point2D
    label: str = ""
    confidence: ConfidenceScore = 1.0

    @field_validator("value_mm")
    @classmethod
    def _positive_value(cls, v: float) -> float:
        if v <= 0:
            raise ValueError(f"value_mm must be positive, got {v}")
        return v
