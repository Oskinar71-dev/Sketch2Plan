"""CalibrateScale use case — sets the pixel-to-mm scale reference."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.application.bus.command_bus import Command
from app.domain.events.plan_events import ScaleCalibrated
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.geometry.scale_calibrator import calibrate


@dataclass(frozen=True)
class CalibrateScaleCommand(Command):
    """Command to calibrate the scale reference."""

    project_id: str = ""
    pixel_start: tuple[float, float] = (0.0, 0.0)
    pixel_end: tuple[float, float] = (1.0, 0.0)
    real_length_mm: float = 1000.0


class CalibrateScaleUseCase:
    """Creates a ScaleReference from two user-selected pixel points.

    Args:
        event_bus: EventBus for publishing ScaleCalibrated events.
    """

    def __init__(self, event_bus: "EventBus | None" = None) -> None:  # type: ignore[name-defined]  # noqa: F821
        self._bus = event_bus

    def execute(self, command: CalibrateScaleCommand) -> ScaleReference:
        """Build and return the ScaleReference.

        Args:
            command: Command carrying the pixel reference points and known length.

        Returns:
            A validated ScaleReference.

        Raises:
            ValueError: If the points coincide or the length is not positive.
        """
        scale = calibrate(
            pixel_start=command.pixel_start,
            pixel_end=command.pixel_end,
            real_length_mm=command.real_length_mm,
        )

        if self._bus is not None:
            self._bus.publish(ScaleCalibrated(  # type: ignore[arg-type]
                project_id=command.project_id,
                pixels_per_mm=scale.pixels_per_mm,
            ))

        return scale
