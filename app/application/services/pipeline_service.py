"""PipelineService — orchestrates CV → AI → Geometry → Validation."""

from __future__ import annotations

import logging
from pathlib import Path

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.validation_report import ValidationReport
from app.domain.events.plan_events import (
    PipelineCompleted,
    PipelineFailed,
    PipelineStageCompleted,
    PipelineStageStarted,
)
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.ai.base import AIError, AIProvider, Err, Ok
from app.infrastructure.cv.pipeline import CVPipeline
from app.infrastructure.geometry.engine import GeometryEngine

logger = logging.getLogger(__name__)


class PipelineService:
    """Orchestrates the full image-to-plan pipeline.

    Publishes fine-grained progress events via the EventBus so the UI
    can show a progress indicator.

    Args:
        cv_pipeline:   CV preprocessing pipeline.
        ai_provider:   AI interpretation adapter.
        geo_engine:    Geometry reconstruction engine.
        event_bus:     EventBus for progress events.
    """

    def __init__(
        self,
        cv_pipeline: CVPipeline,
        ai_provider: AIProvider,
        geo_engine: GeometryEngine,
        event_bus: "EventBus | None" = None,  # type: ignore[name-defined]  # noqa: F821
    ) -> None:
        self._cv = cv_pipeline
        self._ai = ai_provider
        self._geo = geo_engine
        self._bus = event_bus

    def _emit(self, event: object) -> None:
        if self._bus is not None:
            self._bus.publish(event)  # type: ignore[arg-type]

    async def run(
        self,
        project_id: str,
        image_path: Path,
        scale: ScaleReference,
    ) -> Ok[tuple[PlanGraph, ValidationReport]] | Err[str]:
        """Run the full pipeline.

        Args:
            project_id: ID of the owning Project.
            image_path: Path to the sketch image.
            scale:      Calibrated scale reference.

        Returns:
            Ok((PlanGraph, ValidationReport)) on success, Err(reason) on failure.
        """
        # Stage: CV
        self._emit(PipelineStageStarted(project_id=project_id, stage="cv"))
        try:
            cv_result = self._cv.process(image_path, scale)
        except Exception as exc:  # noqa: BLE001
            reason = f"CV pipeline failed: {exc}"
            self._emit(PipelineFailed(project_id=project_id, stage="cv", reason=reason))
            return Err(reason)
        self._emit(PipelineStageCompleted(project_id=project_id, stage="cv"))

        # Stage: AI
        self._emit(PipelineStageStarted(project_id=project_id, stage="ai"))
        image_bytes = self._read_image_bytes(image_path)
        ai_result = await self._ai.interpret(cv_result.primitives, cv_result.primitives, scale)
        # Note: correct signature is (image_bytes, primitives, scale)
        ai_result = await self._ai.interpret(image_bytes, cv_result.primitives, scale)

        if isinstance(ai_result, Err):
            reason = f"AI interpretation failed: {ai_result.error.message}"
            self._emit(PipelineFailed(project_id=project_id, stage="ai", reason=reason))
            return Err(reason)
        self._emit(PipelineStageCompleted(project_id=project_id, stage="ai"))

        # Stage: Geometry
        self._emit(PipelineStageStarted(project_id=project_id, stage="geometry"))
        geo_result = self._geo.build_plan(ai_result.value, cv_result.primitives)
        if isinstance(geo_result, Err):
            reason = f"Geometry engine failed: {geo_result.error.message}"
            self._emit(PipelineFailed(project_id=project_id, stage="geometry", reason=reason))
            return Err(reason)
        graph = geo_result.value
        self._emit(PipelineStageCompleted(project_id=project_id, stage="geometry"))

        # Stage: Validation
        self._emit(PipelineStageStarted(project_id=project_id, stage="validation"))
        report = self._geo.validate(graph)
        self._emit(PipelineStageCompleted(project_id=project_id, stage="validation"))

        self._emit(PipelineCompleted(
            project_id=project_id,
            plan_graph_id=graph.id,
        ))

        return Ok(value=(graph, report))

    @staticmethod
    def _read_image_bytes(path: Path) -> bytes:
        return path.read_bytes()
