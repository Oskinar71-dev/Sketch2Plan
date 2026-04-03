"""Exporter protocol and shared types."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from app.domain.entities.plan_graph import PlanGraph
from app.infrastructure.ai.base import Err, Ok


@dataclass
class ExportOptions:
    """Options common to all exporters.

    Attributes:
        scale_label:  Text shown in the title block (e.g. "1:50").
        project_name: Project name for title block.
        include_dimensions: Whether to include dimension annotations.
        include_room_labels: Whether to annotate room names.
    """

    scale_label: str = "1:100"
    project_name: str = "Sketch2Plan"
    include_dimensions: bool = True
    include_room_labels: bool = True


@dataclass
class ExportError:
    """Describes an export failure."""

    message: str
    format: str = ""


class Exporter(Protocol):
    """Protocol for all plan exporters."""

    def export(
        self,
        plan_graph: PlanGraph,
        output_path: Path,
        options: ExportOptions | None = None,
    ) -> Ok[Path] | Err[ExportError]:
        """Export *plan_graph* to *output_path*.

        Args:
            plan_graph:  The validated PlanGraph to export.
            output_path: Destination file path.
            options:     Export options (defaults applied if None).

        Returns:
            Ok(output_path) on success, Err(ExportError) on failure.
        """
        ...
