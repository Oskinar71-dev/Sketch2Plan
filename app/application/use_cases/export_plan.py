"""ExportPlan use case — exports a PlanGraph to a file format."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.application.bus.command_bus import Command
from app.application.dto.export_dto import ExportInputDTO, ExportOutputDTO
from app.domain.entities.plan_graph import PlanGraph
from app.domain.events.plan_events import PlanExported
from app.infrastructure.ai.base import Err, Ok
from app.infrastructure.exporters.base import ExportOptions
from app.infrastructure.exporters.exporter_factory import get_exporter


@dataclass(frozen=True)
class ExportPlanCommand(Command):
    """Command to export a plan graph."""

    project_id: str = ""
    plan_graph_id: str = ""
    format: str = "json"
    output_path: Path = field(default_factory=lambda: Path("."))
    scale_label: str = "1:100"


class ExportPlanUseCase:
    """Exports a validated PlanGraph to the requested format.

    Refuses to export if the plan has blocking validation errors,
    unless the user explicitly overrides via force=True (future feature).

    Args:
        plan_graph_provider: Callable that returns a PlanGraph by ID.
        event_bus:           EventBus for PlanExported events.
    """

    def __init__(
        self,
        plan_graph_provider: "Callable[[str], PlanGraph | None]",  # type: ignore[name-defined]  # noqa: F821
        event_bus: "EventBus | None" = None,  # type: ignore[name-defined]  # noqa: F821
    ) -> None:
        self._get_graph = plan_graph_provider
        self._bus = event_bus

    def execute(self, dto: ExportInputDTO) -> ExportOutputDTO:
        """Run the export.

        Args:
            dto: Export input parameters.

        Returns:
            ExportOutputDTO with the result.
        """
        graph = self._get_graph(dto.plan_graph_id)
        if graph is None:
            return ExportOutputDTO(
                output_path=dto.output_path,
                format=dto.format,
                success=False,
                error_message=f"PlanGraph {dto.plan_graph_id!r} not found.",
            )

        report = graph.get_validation_report()
        if report is not None and report.has_blocking_errors:
            errors = "; ".join(f.message for f in report.errors)
            return ExportOutputDTO(
                output_path=dto.output_path,
                format=dto.format,
                success=False,
                error_message=f"Cannot export: plan has blocking errors. {errors}",
            )

        try:
            exporter = get_exporter(dto.format)
        except ValueError as exc:
            return ExportOutputDTO(
                output_path=dto.output_path,
                format=dto.format,
                success=False,
                error_message=str(exc),
            )

        options = ExportOptions(
            scale_label=dto.scale_label,
            project_name=dto.project_id,
        )
        result = exporter.export(graph, dto.output_path, options)

        if isinstance(result, Err):
            return ExportOutputDTO(
                output_path=dto.output_path,
                format=dto.format,
                success=False,
                error_message=result.error.message,
            )

        if self._bus is not None:
            self._bus.publish(PlanExported(  # type: ignore[arg-type]
                project_id=dto.project_id,
                export_format=dto.format,
                output_path=dto.output_path,
            ))

        return ExportOutputDTO(
            output_path=result.value,
            format=dto.format,
            success=True,
        )
