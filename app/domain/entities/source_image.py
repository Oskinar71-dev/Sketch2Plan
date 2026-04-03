"""SourceImage entity — tracks the original and normalised image files."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class SourceImage(BaseModel):
    """Represents an image uploaded by the user.

    Attributes:
        id: Unique identifier.
        original_path: Path to the original uploaded image.
        normalised_path: Path to the CV-normalised image (None until processed).
        width_px: Original image width in pixels.
        height_px: Original image height in pixels.
    """

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    original_path: Path
    normalised_path: Path | None = None
    width_px: int = 0
    height_px: int = 0
