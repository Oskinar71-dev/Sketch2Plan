"""ProjectViewModel — manages project state for the UI."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from app.application.bus.event_bus import EventBus
from app.domain.entities.project import Project, ProjectStatus
from app.domain.events.plan_events import ImageLoaded, PipelineCompleted, ScaleCalibrated


class ProjectViewModel(QObject):
    """Tracks the current project state and exposes it as Qt signals.

    Signals:
        project_changed(Project):     A new project was created or loaded.
        image_loaded(Path):           A sketch image was loaded.
        scale_calibrated(float):      Scale set; value is pixels_per_mm.
        plan_ready(str):              Plan graph ID when processing complete.
    """

    project_changed = Signal(object)   # Project
    image_loaded = Signal(object)      # Path
    scale_calibrated = Signal(float)   # pixels_per_mm
    plan_ready = Signal(str)           # plan_graph_id

    def __init__(self, event_bus: EventBus) -> None:
        super().__init__()
        self._project: Project | None = None
        self._image_path: Path | None = None

        event_bus.subscribe(ImageLoaded, self._on_image_loaded)
        event_bus.subscribe(ScaleCalibrated, self._on_scale_calibrated)
        event_bus.subscribe(PipelineCompleted, self._on_pipeline_completed)

    def create_project(self, name: str) -> Project:
        """Create and track a new Project.

        Args:
            name: Project name.

        Returns:
            The newly created Project.
        """
        self._project = Project(name=name)
        self.project_changed.emit(self._project)
        return self._project

    def current_project(self) -> Project | None:
        return self._project

    def current_image_path(self) -> Path | None:
        return self._image_path

    def _on_image_loaded(self, event: ImageLoaded) -> None:
        self._image_path = event.image_path
        self.image_loaded.emit(event.image_path)

    def _on_scale_calibrated(self, event: ScaleCalibrated) -> None:
        self.scale_calibrated.emit(event.pixels_per_mm)

    def _on_pipeline_completed(self, event: PipelineCompleted) -> None:
        if self._project is not None:
            self._project = self._project.with_status(ProjectStatus.REVIEW)
        self.plan_ready.emit(event.plan_graph_id)
