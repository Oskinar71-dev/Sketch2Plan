"""Domain events for the plan processing lifecycle."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.domain.events.base import DomainEvent


@dataclass(frozen=True)
class ImageLoaded(DomainEvent):
    """Fired when the user's sketch image has been successfully loaded."""

    project_id: str = ""
    image_path: Path = field(default_factory=lambda: Path("."))


@dataclass(frozen=True)
class ScaleCalibrated(DomainEvent):
    """Fired when the user has set the scale reference."""

    project_id: str = ""
    pixels_per_mm: float = 0.0


@dataclass(frozen=True)
class PipelineStageStarted(DomainEvent):
    """Fired when a pipeline stage begins."""

    project_id: str = ""
    stage: str = ""  # "cv" | "ai" | "geometry" | "validation"


@dataclass(frozen=True)
class PipelineStageCompleted(DomainEvent):
    """Fired when a pipeline stage finishes successfully."""

    project_id: str = ""
    stage: str = ""


@dataclass(frozen=True)
class PipelineCompleted(DomainEvent):
    """Fired when the full pipeline completes and the plan is ready for review."""

    project_id: str = ""
    plan_graph_id: str = ""


@dataclass(frozen=True)
class PipelineFailed(DomainEvent):
    """Fired when any pipeline stage fails."""

    project_id: str = ""
    stage: str = ""
    reason: str = ""


@dataclass(frozen=True)
class ValidationCompleted(DomainEvent):
    """Fired when the geometry validation step finishes."""

    project_id: str = ""
    plan_graph_id: str = ""
    has_errors: bool = False


@dataclass(frozen=True)
class PlanExported(DomainEvent):
    """Fired when the plan has been successfully exported."""

    project_id: str = ""
    export_format: str = ""
    output_path: Path = field(default_factory=lambda: Path("."))
