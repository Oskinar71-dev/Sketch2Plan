"""Scale calibrator — converts a user-provided pixel reference to mm ratio."""

from __future__ import annotations

from app.domain.value_objects.coordinates import Point2D
from app.domain.value_objects.scale import ScaleReference


def calibrate(
    pixel_start: tuple[float, float],
    pixel_end: tuple[float, float],
    real_length_mm: float,
) -> ScaleReference:
    """Build a ScaleReference from two pixel points and a known real length.

    Args:
        pixel_start:    (x, y) pixel coordinate of the first reference point.
        pixel_end:      (x, y) pixel coordinate of the second reference point.
        real_length_mm: Known physical distance between the two points (mm).

    Returns:
        A validated ScaleReference.

    Raises:
        ValueError: If real_length_mm ≤ 0 or the two pixel points coincide.
    """
    start = Point2D(x=pixel_start[0], y=pixel_start[1])
    end = Point2D(x=pixel_end[0], y=pixel_end[1])

    if start.distance_to(end) == 0.0:
        raise ValueError("pixel_start and pixel_end must not be the same point.")

    return ScaleReference(
        pixel_start=start,
        pixel_end=end,
        real_length_mm=real_length_mm,
    )
