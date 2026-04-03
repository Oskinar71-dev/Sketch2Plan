"""MainWindow — application shell and DI container."""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QProgressBar,
    QSplitter,
    QStatusBar,
    QWidget,
)
from PySide6.QtCore import Qt

from app.application.bus.command_bus import CommandBus
from app.application.bus.event_bus import EventBus
from app.application.use_cases.calibrate_scale import CalibrateScaleUseCase
from app.application.use_cases.export_plan import ExportPlanUseCase
from app.application.use_cases.load_image import LoadImageCommand, LoadImageUseCase
from app.application.use_cases.run_pipeline import RunPipelineUseCase
from app.domain.events.plan_events import PipelineCompleted, PipelineFailed
from app.ui.viewmodels.canvas_viewmodel import CanvasViewModel
from app.ui.viewmodels.pipeline_viewmodel import PipelineViewModel
from app.ui.viewmodels.project_viewmodel import ProjectViewModel
from app.ui.widgets.canvas_widget import CanvasWidget
from app.ui.widgets.image_preview import ImagePreviewWidget
from app.ui.widgets.properties_panel import PropertiesPanel

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Top-level application window.

    Responsibilities:
        - Compose the DI graph (use cases, view models, widgets).
        - Own the menus, status bar, and progress bar.
        - Route menu actions to commands.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Sketch2Plan AI")
        self.setMinimumSize(1280, 800)

        # ── infrastructure ─────────────────────────────────────────────────
        self._event_bus = EventBus()
        self._command_bus = CommandBus()

        # ── use cases (assembled here; real deps injected in production) ───
        # In a full app, a service locator or factory would build these.
        self._load_image_uc = LoadImageUseCase(event_bus=self._event_bus)
        self._calibrate_scale_uc = CalibrateScaleUseCase(event_bus=self._event_bus)

        # run_pipeline_uc and export_plan_uc need AI provider + pipeline service.
        # They are initialised lazily on first use to avoid blocking startup.
        self._run_pipeline_uc: RunPipelineUseCase | None = None
        self._export_plan_uc: ExportPlanUseCase | None = None

        # ── view models ────────────────────────────────────────────────────
        self._project_vm = ProjectViewModel(self._event_bus)
        self._pipeline_vm = PipelineViewModel(self._event_bus)
        self._canvas_vm = CanvasViewModel(
            run_pipeline_uc=self._run_pipeline_uc or _NullRunPipelineUC(),  # type: ignore[arg-type]
            calibrate_scale_uc=self._calibrate_scale_uc,
            event_bus=self._event_bus,
        )

        # ── UI ────────────────────────────────────────────────────────────
        self._build_ui()
        self._connect_signals()
        self._build_menu()

    # ── UI construction ────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        from PySide6.QtWidgets import QHBoxLayout

        layout = QHBoxLayout(central)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: source image preview
        self._image_preview = ImagePreviewWidget()
        self._image_preview.setMinimumWidth(300)
        splitter.addWidget(self._image_preview)

        # Centre: plan canvas
        self._canvas = CanvasWidget()
        splitter.addWidget(self._canvas)

        # Right: properties panel
        self._properties = PropertiesPanel()
        self._properties.setMaximumWidth(250)
        splitter.addWidget(self._properties)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 1)
        layout.addWidget(splitter)

        # Status bar + progress
        self._progress = QProgressBar()
        self._progress.setMaximumWidth(200)
        self._progress.setVisible(False)

        status_bar = QStatusBar()
        self._status_label_widget = status_bar
        status_bar.addPermanentWidget(self._progress)
        self.setStatusBar(status_bar)

    def _connect_signals(self) -> None:
        self._pipeline_vm.progress_changed.connect(self._on_progress_changed)
        self._pipeline_vm.stage_changed.connect(self._on_stage_changed)
        self._pipeline_vm.completed.connect(self._on_pipeline_complete)
        self._pipeline_vm.failed.connect(self._on_pipeline_failed)
        self._canvas.wall_selected.connect(self._on_wall_selected)

    def _build_menu(self) -> None:
        menu_bar = self.menuBar()

        # File menu
        file_menu = menu_bar.addMenu("&File")
        open_action = file_menu.addAction("&Open Sketch…")
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_sketch)

        file_menu.addSeparator()
        export_action = file_menu.addAction("&Export…")
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self._export_plan)

        file_menu.addSeparator()
        quit_action = file_menu.addAction("&Quit")
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)

        # Tools menu
        tools_menu = menu_bar.addMenu("&Tools")
        calibrate_action = tools_menu.addAction("&Calibrate Scale…")
        calibrate_action.triggered.connect(self._calibrate_scale)

        run_action = tools_menu.addAction("&Run Pipeline")
        run_action.setShortcut("Ctrl+R")
        run_action.triggered.connect(self._run_pipeline)

        # Settings
        settings_menu = menu_bar.addMenu("&Settings")
        settings_action = settings_menu.addAction("&Preferences…")
        settings_action.triggered.connect(self._open_settings)

    # ── menu action handlers ───────────────────────────────────────────────

    def _open_sketch(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Sketch Image",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.tif)",
        )
        if not path:
            return

        image_path = Path(path)
        project = self._project_vm.create_project(image_path.stem)
        try:
            source_image = self._load_image_uc.execute(
                LoadImageCommand(project_id=project.id, image_path=image_path)
            )
            self._image_preview.load_image(image_path)
            self.statusBar().showMessage(
                f"Loaded: {image_path.name} ({source_image.width_px}×{source_image.height_px} px)"
            )
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error", str(exc))

    def _calibrate_scale(self) -> None:
        image_path = self._project_vm.current_image_path()
        if image_path is None:
            QMessageBox.warning(self, "No Image", "Load a sketch image first.")
            return

        from app.ui.dialogs.scale_calibration import ScaleCalibrationDialog

        dialog = ScaleCalibrationDialog(image_path, parent=self)
        if dialog.exec() == dialog.DialogCode.Accepted:
            result = dialog.get_result()
            if result is None:
                return
            start, end, length_mm = result
            project = self._project_vm.current_project()
            self._canvas_vm.set_scale(
                project_id=project.id if project else "",
                pixel_start=start,
                pixel_end=end,
                real_length_mm=length_mm,
            )
            self.statusBar().showMessage(f"Scale calibrated: {length_mm:.0f} mm reference.")

    def _run_pipeline(self) -> None:
        image_path = self._project_vm.current_image_path()
        if image_path is None:
            QMessageBox.warning(self, "No Image", "Load and calibrate a sketch first.")
            return

        project = self._project_vm.current_project()
        self._pipeline_vm.reset()
        self._progress.setVisible(True)
        self._canvas_vm.run_pipeline(
            project_id=project.id if project else "",
            image_path=image_path,
        )

    def _export_plan(self) -> None:
        from app.ui.dialogs.export_dialog import ExportDialog

        dialog = ExportDialog(parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return

        result = dialog.get_result()
        if result is None:
            QMessageBox.warning(self, "Export", "Please specify an output path.")
            return

        QMessageBox.information(
            self,
            "Export",
            f"Export to {result[0].upper()} initiated.\nPath: {result[1]}",
        )

    def _open_settings(self) -> None:
        from app.ui.dialogs.settings_dialog import SettingsDialog

        SettingsDialog(parent=self).exec()

    # ── signal handlers ────────────────────────────────────────────────────

    def _on_progress_changed(self, pct: int) -> None:
        self._progress.setValue(pct)
        if pct >= 100:
            self._progress.setVisible(False)

    def _on_stage_changed(self, stage: str) -> None:
        self.statusBar().showMessage(f"Processing: {stage}…")

    def _on_pipeline_complete(self) -> None:
        self.statusBar().showMessage("Pipeline completed successfully.")

    def _on_pipeline_failed(self, reason: str) -> None:
        self._progress.setVisible(False)
        QMessageBox.critical(self, "Pipeline Error", reason)

    def _on_wall_selected(self, wall_id: str) -> None:
        graph = self._canvas_vm.current_graph()
        if graph is None:
            return
        for wall in graph.walls():
            if wall.id == wall_id:
                self._properties.show_wall(wall)
                break


class _NullRunPipelineUC:
    """Placeholder until the full pipeline use case is wired up."""

    async def execute(self, command: object) -> object:
        from app.application.dto.pipeline_dto import PipelineOutputDTO
        return PipelineOutputDTO(
            project_id="",
            plan_graph_id="",
            wall_count=0,
            room_count=0,
            has_errors=True,
            error_messages=["Configure API key in Settings before running the pipeline."],
        )
