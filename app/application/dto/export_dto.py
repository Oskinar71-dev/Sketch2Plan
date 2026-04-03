"""Export-related DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExportInputDTO:
    """Input for the export_plan use case."""

    project_id: str
    plan_graph_id: str
    format: str       # "dxf" | "svg" | "pdf" | "json"
    output_path: Path
    scale_label: str = "1:100"


@dataclass(frozen=True)
class ExportOutputDTO:
    """Result of the export_plan use case."""

    output_path: Path
    format: str
    success: bool
    error_message: str = ""
