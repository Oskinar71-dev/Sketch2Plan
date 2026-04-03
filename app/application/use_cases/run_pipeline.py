"""RunPipeline use case — async orchestration of the full processing pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.application.bus.command_bus import Command
from app.application.dto.pipeline_dto import PipelineOutputDTO
from app.application.services.pipeline_service import PipelineService
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.ai.base import Err, Ok


@dataclass(frozen=True)
class RunPipelineCommand(Command):
    """Command to execute the full CV → AI → Geometry pipeline."""

    project_id: str = ""
    image_path: Path = field(default_factory=lambda: Path("."))
    scale: ScaleReference | None = None


class RunPipelineUseCase:
    """Runs the full pipeline and returns a PipelineOutputDTO.

    This use case is async because the AI interpretation step is I/O-bound.
    The QRunnable wrapper in the UI calls asyncio.run(use_case.execute(cmd)).

    Args:
        pipeline_service: The PipelineService to delegate to.
    """

    def __init__(self, pipeline_service: PipelineService) -> None:
        self._service = pipeline_service

    async def execute(self, command: RunPipelineCommand) -> PipelineOutputDTO:
        """Execute the pipeline.

        Args:
            command: The command carrying image path and scale reference.

        Returns:
            PipelineOutputDTO summarising the result.
        """
        if command.scale is None:
            return PipelineOutputDTO(
                project_id=command.project_id,
                plan_graph_id="",
                wall_count=0,
                room_count=0,
                has_errors=True,
                error_messages=["Scale reference is required before running the pipeline."],
            )

        result = await self._service.run(
            project_id=command.project_id,
            image_path=command.image_path,
            scale=command.scale,
        )

        if isinstance(result, Err):
            return PipelineOutputDTO(
                project_id=command.project_id,
                plan_graph_id="",
                wall_count=0,
                room_count=0,
                has_errors=True,
                error_messages=[result.error],
            )

        graph, report = result.value
        return PipelineOutputDTO(
            project_id=command.project_id,
            plan_graph_id=graph.id,
            wall_count=graph.wall_count(),
            room_count=len(graph.rooms()),
            has_errors=report.has_blocking_errors,
            error_messages=[f.message for f in report.errors],
        )
