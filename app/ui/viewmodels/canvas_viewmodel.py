"""CanvasViewModel — bridges async pipeline results to the Qt canvas."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from app.application.bus.event_bus import EventBus
from app.application.use_cases.calibrate_scale import (
    CalibrateScaleCommand,
    CalibrateScaleUseCase,
)
from app.application.use_cases.run_pipeline import RunPipelineCommand, RunPipelineUseCase
from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.validation_report import ValidationReport
from app.domain.events.plan_events import (
    PipelineCompleted,
    PipelineFailed,
    PipelineStageStarted,
)
from app.domain.value_objects.scale import ScaleReference

logger = logging.getLogger(__name__)


class _PipelineWorkerSignals(QObject):
    """Qt signals emitted from the QRunnable worker thread."""

    completed = Signal(object)  # PipelineOutputDTO
    error = Signal(str)


class _PipelineWorker(QRunnable):
    """Runs RunPipelineUseCase in a thread pool worker."""

    def __init__(
        self,
        use_case: RunPipelineUseCase,
        command: RunPipelineCommand,
    ) -> None:
        super().__init__()
        self._use_case = use_case
        self._command = command
        self.signals = _PipelineWorkerSignals()

    def run(self) -> None:
        try:
            result = asyncio.run(self._use_case.execute(self._command))
            self.signals.completed.emit(result)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Pipeline worker raised")
            self.signals.error.emit(str(exc))


class CanvasViewModel(QObject):
    """ViewModel for the main plan canvas.

    Exposes signals that CanvasWidget binds to, and translates UI interactions
    into Commands dispatched to the application layer.

    Signals:
        pipeline_stage_changed(str): Current pipeline stage name.
        plan_updated(PlanGraph):     New PlanGraph available for rendering.
        validation_updated(ValidationReport): New validation report.
        pipeline_error(str):         Error message from the pipeline.
    """

    pipeline_stage_changed = Signal(str)
    plan_updated = Signal(object)          # PlanGraph
    validation_updated = Signal(object)    # ValidationReport
    pipeline_error = Signal(str)

    def __init__(
        self,
        run_pipeline_uc: RunPipelineUseCase,
        calibrate_scale_uc: CalibrateScaleUseCase,
        event_bus: EventBus,
    ) -> None:
        super().__init__()
        self._run_pipeline_uc = run_pipeline_uc
        self._calibrate_scale_uc = calibrate_scale_uc
        self._event_bus = event_bus
        self._current_scale: ScaleReference | None = None
        self._current_graph: PlanGraph | None = None

        # Subscribe to domain events
        event_bus.subscribe(PipelineStageStarted, self._on_stage_started)
        event_bus.subscribe(PipelineFailed, self._on_pipeline_failed)

    # ── public API (called by UI widgets) ─────────────────────────────────────

    def set_scale(
        self,
        project_id: str,
        pixel_start: tuple[float, float],
        pixel_end: tuple[float, float],
        real_length_mm: float,
    ) -> None:
        """Calibrate the scale reference.

        Args:
            project_id:    Current project ID.
            pixel_start:   First reference pixel point.
            pixel_end:     Second reference pixel point.
            real_length_mm: Known real-world distance in mm.
        """
        self._current_scale = self._calibrate_scale_uc.execute(
            CalibrateScaleCommand(
                project_id=project_id,
                pixel_start=pixel_start,
                pixel_end=pixel_end,
                real_length_mm=real_length_mm,
            )
        )

    def run_pipeline(self, project_id: str, image_path: Path) -> None:
        """Start the async pipeline in a background thread.

        Args:
            project_id: Current project ID.
            image_path: Path to the sketch image.
        """
        cmd = RunPipelineCommand(
            project_id=project_id,
            image_path=image_path,
            scale=self._current_scale,
        )
        worker = _PipelineWorker(self._run_pipeline_uc, cmd)
        worker.signals.completed.connect(self._on_pipeline_completed)
        worker.signals.error.connect(self.pipeline_error)
        QThreadPool.globalInstance().start(worker)

    def current_graph(self) -> PlanGraph | None:
        """Return the most recently built PlanGraph."""
        return self._current_graph

    # ── private slots / event handlers ───────────────────────────────────────

    def _on_stage_started(self, event: PipelineStageStarted) -> None:
        self.pipeline_stage_changed.emit(event.stage)

    def _on_pipeline_failed(self, event: PipelineFailed) -> None:
        self.pipeline_error.emit(event.reason)

    def _on_pipeline_completed(self, dto: object) -> None:
        from app.application.dto.pipeline_dto import PipelineOutputDTO

        if not isinstance(dto, PipelineOutputDTO):
            return

        if dto.has_errors:
            self.pipeline_error.emit("; ".join(dto.error_messages))
