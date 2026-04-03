"""Pydantic models for the AI provider JSON contract.

These schemas match the JSON structures defined in README §10.3 and §10.4.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.value_objects.confidence import ConfidenceScore


class WallHypothesis(BaseModel):
    """AI hypothesis for a single wall."""

    model_config = ConfigDict(frozen=True)

    id: str
    stroke_refs: list[str] = Field(default_factory=list)
    wall_type: str = "partition"  # matches WallType StrEnum values
    estimated_thickness_mm: float = 120.0
    confidence: ConfidenceScore = 0.9


class OpeningHypothesis(BaseModel):
    """AI hypothesis for a door, window or archway."""

    model_config = ConfigDict(frozen=True)

    id: str
    kind: Literal["door", "window", "archway"] = "door"
    wall_id: str
    opening_width_mm: float = 820.0
    confidence: ConfidenceScore = 0.85


class DimensionHypothesis(BaseModel):
    """AI hypothesis for a dimension annotation."""

    model_config = ConfigDict(frozen=True)

    id: str
    value_mm: float
    confidence: ConfidenceScore = 0.8


class RoomHypothesis(BaseModel):
    """AI hypothesis for a room label."""

    model_config = ConfigDict(frozen=True)

    id: str
    label: str = ""
    stroke_refs: list[str] = Field(default_factory=list)
    confidence: ConfidenceScore = 0.75


class ConstraintHypothesis(BaseModel):
    """AI hypothesis for a geometric constraint."""

    model_config = ConfigDict(frozen=True)

    id: str
    constraint_type: str  # matches ConstraintType StrEnum values
    wall_id_a: str
    wall_id_b: str | None = None
    value: float | None = None
    confidence: ConfidenceScore = 0.7


class AIResponse(BaseModel):
    """Structured output from the AI interpreter.

    Corresponds to README §10.3 (semantic AI output).
    """

    model_config = ConfigDict(frozen=True)

    walls: list[WallHypothesis] = Field(default_factory=list)
    openings: list[OpeningHypothesis] = Field(default_factory=list)
    dimensions: list[DimensionHypothesis] = Field(default_factory=list)
    rooms: list[RoomHypothesis] = Field(default_factory=list)
    constraints: list[ConstraintHypothesis] = Field(default_factory=list)
