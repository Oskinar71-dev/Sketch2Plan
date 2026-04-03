"""Scale reference — the single source of truth for pixel ↔ millimetre conversion."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator

from app.domain.value_objects.coordinates import Point2D


class ScaleReference(BaseModel):
    """Maps a known pixel distance to a real-world length in millimetres.

    Attributes:
        pixel_start: First endpoint of the reference segment (in pixels).
        pixel_end:   Second endpoint of the reference segment (in pixels).
        real_length_mm: Known physical length of that segment (millimetres).
    """

    model_config = ConfigDict(frozen=True)

    pixel_start: Point2D
    pixel_end: Point2D
    real_length_mm: float

    @field_validator("real_length_mm")
    @classmethod
    def _positive_length(cls, v: float) -> float:
        if v <= 0:
            raise ValueError(f"real_length_mm must be positive, got {v}")
        return v

    @property
    def pixel_length(self) -> float:
        """Length of the reference segment in pixels."""
        return self.pixel_start.distance_to(self.pixel_end)

    @property
    def pixels_per_mm(self) -> float:
        """How many pixels correspond to one millimetre."""
        return self.pixel_length / self.real_length_mm

    @property
    def mm_per_pixel(self) -> float:
        """How many millimetres correspond to one pixel."""
        return self.real_length_mm / self.pixel_length

    def pixels_to_mm(self, pixels: float) -> float:
        """Convert a pixel distance to millimetres."""
        return pixels * self.mm_per_pixel

    def mm_to_pixels(self, mm: float) -> float:
        """Convert a millimetre distance to pixels."""
        return mm * self.pixels_per_mm
