"""DTOs for the processing pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4


@dataclass(frozen=True)
class PipelineInputDTO:
    """Input DTO for the run_pipeline use case."""

    project_id: str
    image_path: Path
    pixel_start: tuple[float, float]  # scale reference
    pixel_end: tuple[float, float]
    real_length_mm: float


@dataclass(frozen=True)
class PipelineOutputDTO:
    """Output DTO for the run_pipeline use case."""

    project_id: str
    plan_graph_id: str
    wall_count: int
    room_count: int
    has_errors: bool
    error_messages: list[str] = field(default_factory=list)
