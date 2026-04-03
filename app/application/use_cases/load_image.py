"""LoadImage use case — validates and registers a sketch image for a project."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from app.application.bus.command_bus import Command
from app.domain.entities.source_image import SourceImage
from app.domain.events.plan_events import ImageLoaded


@dataclass(frozen=True)
class LoadImageCommand(Command):
    """Command to load a sketch image into a project."""

    project_id: str = ""
    image_path: Path = field(default_factory=lambda: Path("."))


class LoadImageUseCase:
    """Validates that the image file exists and creates a SourceImage entity.

    Args:
        event_bus: EventBus for publishing ImageLoaded events.
    """

    def __init__(self, event_bus: "EventBus | None" = None) -> None:  # type: ignore[name-defined]  # noqa: F821
        self._bus = event_bus

    def execute(self, command: LoadImageCommand) -> SourceImage:
        """Load and register the image.

        Args:
            command: Command carrying the image path.

        Returns:
            A SourceImage entity.

        Raises:
            FileNotFoundError: If the image does not exist.
            ValueError: If the file extension is not a supported image format.
        """
        path = command.image_path
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {path}")

        supported = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif"}
        if path.suffix.lower() not in supported:
            raise ValueError(
                f"Unsupported image format: {path.suffix!r}. "
                f"Supported: {', '.join(sorted(supported))}"
            )

        import cv2  # type: ignore[import-untyped]
        img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise ValueError(f"Could not decode image: {path}")

        h, w = img.shape[:2]
        source_image = SourceImage(
            original_path=path,
            width_px=w,
            height_px=h,
        )

        if self._bus is not None:
            self._bus.publish(ImageLoaded(  # type: ignore[arg-type]
                project_id=command.project_id,
                image_path=path,
            ))

        return source_image
