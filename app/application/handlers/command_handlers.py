"""Command handler registration — wires Commands to UseCases via the CommandBus."""

from __future__ import annotations

from app.application.bus.command_bus import CommandBus
from app.application.use_cases.calibrate_scale import (
    CalibrateScaleCommand,
    CalibrateScaleUseCase,
)
from app.application.use_cases.load_image import LoadImageCommand, LoadImageUseCase
from app.application.use_cases.save_project import SaveProjectCommand, SaveProjectUseCase


def register_handlers(
    bus: CommandBus,
    load_image_uc: LoadImageUseCase,
    calibrate_scale_uc: CalibrateScaleUseCase,
    save_project_uc: SaveProjectUseCase,
) -> None:
    """Register all synchronous command handlers on the bus.

    Async use cases (RunPipeline, ExportPlan) are dispatched directly
    from their QRunnable workers, not via the CommandBus, because they
    need to be awaited.

    Args:
        bus:                CommandBus to register on.
        load_image_uc:      LoadImageUseCase instance.
        calibrate_scale_uc: CalibrateScaleUseCase instance.
        save_project_uc:    SaveProjectUseCase instance.
    """
    bus.register(LoadImageCommand, lambda cmd: load_image_uc.execute(cmd))  # type: ignore[arg-type]
    bus.register(CalibrateScaleCommand, lambda cmd: calibrate_scale_uc.execute(cmd))  # type: ignore[arg-type]
    bus.register(SaveProjectCommand, lambda cmd: save_project_uc.execute(cmd))  # type: ignore[arg-type]
