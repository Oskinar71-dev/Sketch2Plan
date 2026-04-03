"""PipelineViewModel — tracks pipeline progress for the UI."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.application.bus.event_bus import EventBus
from app.domain.events.plan_events import (
    PipelineCompleted,
    PipelineFailed,
    PipelineStageCompleted,
    PipelineStageStarted,
)

_STAGES = ["cv", "ai", "geometry", "validation"]


class PipelineViewModel(QObject):
    """Exposes pipeline progress as Qt signals.

    Signals:
        progress_changed(int):   0–100 progress percentage.
        stage_changed(str):      Current stage name.
        completed():             Pipeline finished successfully.
        failed(str):             Pipeline failed with a reason message.
    """

    progress_changed = Signal(int)
    stage_changed = Signal(str)
    completed = Signal()
    failed = Signal(str)

    def __init__(self, event_bus: EventBus) -> None:
        super().__init__()
        self._completed_stages: list[str] = []

        event_bus.subscribe(PipelineStageStarted, self._on_stage_started)
        event_bus.subscribe(PipelineStageCompleted, self._on_stage_completed)
        event_bus.subscribe(PipelineCompleted, self._on_completed)
        event_bus.subscribe(PipelineFailed, self._on_failed)

    def reset(self) -> None:
        """Reset progress state for a new pipeline run."""
        self._completed_stages = []
        self.progress_changed.emit(0)

    def _on_stage_started(self, event: PipelineStageStarted) -> None:
        self.stage_changed.emit(event.stage)

    def _on_stage_completed(self, event: PipelineStageCompleted) -> None:
        if event.stage not in self._completed_stages:
            self._completed_stages.append(event.stage)
        pct = int(len(self._completed_stages) / len(_STAGES) * 100)
        self.progress_changed.emit(pct)

    def _on_completed(self, _event: PipelineCompleted) -> None:
        self.progress_changed.emit(100)
        self.completed.emit()

    def _on_failed(self, event: PipelineFailed) -> None:
        self.failed.emit(event.reason)
