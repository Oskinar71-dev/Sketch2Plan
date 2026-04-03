"""Shared pytest fixtures for the entire test suite."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import numpy as np
import pytest

from app.domain.entities.primitive_set import PrimitiveSet
from app.domain.value_objects.coordinates import Point2D, Segment2D
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.ai.schemas.ai_response import (
    AIResponse,
    OpeningHypothesis,
    WallHypothesis,
)


# ── file system helpers ───────────────────────────────────────────────────────

@pytest.fixture()
def tmp_project_dir(tmp_path: Path) -> Path:
    """Temporary directory for a single project."""
    project_dir = tmp_path / "project_001"
    project_dir.mkdir()
    return project_dir


@pytest.fixture()
def tmp_image_path(tmp_project_dir: Path) -> Path:
    """A minimal 400×400 PNG saved to disk for pipeline tests."""
    import cv2  # type: ignore[import-untyped]

    img = _build_synthetic_sketch()
    path = tmp_project_dir / "sketch.png"
    cv2.imwrite(str(path), img)
    return path


# ── synthetic sketch ──────────────────────────────────────────────────────────

def _build_synthetic_sketch() -> np.ndarray:
    """Return a 400×400 uint8 grayscale image with a simple rectangular room.

    The room is drawn as 4 black lines on a white background:
      - top wall:    y=100, x=100..300
      - bottom wall: y=300, x=100..300
      - left wall:   x=100, y=100..300
      - right wall:  x=300, y=100..300
    """
    img = np.full((400, 400), 255, dtype=np.uint8)
    thickness = 4
    color = 0  # black
    # horizontal walls
    img[100 - thickness // 2 : 100 + thickness // 2, 100:301] = color
    img[300 - thickness // 2 : 300 + thickness // 2, 100:301] = color
    # vertical walls
    img[100:301, 100 - thickness // 2 : 100 + thickness // 2] = color
    img[100:301, 300 - thickness // 2 : 300 + thickness // 2] = color
    return img


@pytest.fixture()
def sample_image() -> np.ndarray:
    """400×400 synthetic sketch as a NumPy array (uint8 grayscale)."""
    return _build_synthetic_sketch()


# ── domain fixtures ───────────────────────────────────────────────────────────

@pytest.fixture()
def simple_scale_reference() -> ScaleReference:
    """200 pixels → 4000 mm  (1 px = 20 mm)."""
    return ScaleReference(
        pixel_start=Point2D(x=100.0, y=220.0),
        pixel_end=Point2D(x=300.0, y=220.0),
        real_length_mm=4000.0,
    )


@pytest.fixture()
def rectangle_primitive_set(simple_scale_reference: ScaleReference) -> PrimitiveSet:
    """A PrimitiveSet matching the four walls of the synthetic sketch."""
    ratio = simple_scale_reference.pixels_per_mm
    # Convert pixel coords to mm using the scale reference
    def px_to_mm(px: float) -> float:
        return px / ratio

    segments = [
        Segment2D(
            id="s1",
            start=Point2D(x=px_to_mm(100), y=px_to_mm(100)),
            end=Point2D(x=px_to_mm(300), y=px_to_mm(100)),
        ),
        Segment2D(
            id="s2",
            start=Point2D(x=px_to_mm(100), y=px_to_mm(300)),
            end=Point2D(x=px_to_mm(300), y=px_to_mm(300)),
        ),
        Segment2D(
            id="s3",
            start=Point2D(x=px_to_mm(100), y=px_to_mm(100)),
            end=Point2D(x=px_to_mm(100), y=px_to_mm(300)),
        ),
        Segment2D(
            id="s4",
            start=Point2D(x=px_to_mm(300), y=px_to_mm(100)),
            end=Point2D(x=px_to_mm(300), y=px_to_mm(300)),
        ),
    ]
    return PrimitiveSet(segments=segments, corners=[], text_boxes=[])


# ── AI mock ───────────────────────────────────────────────────────────────────

@pytest.fixture()
def simple_ai_response() -> AIResponse:
    """A fixed AIResponse representing a 4-wall rectangle."""
    return AIResponse(
        walls=[
            WallHypothesis(id="w1", stroke_refs=["s1"], wall_type="partition", estimated_thickness_mm=120.0, confidence=0.9),
            WallHypothesis(id="w2", stroke_refs=["s2"], wall_type="partition", estimated_thickness_mm=120.0, confidence=0.9),
            WallHypothesis(id="w3", stroke_refs=["s3"], wall_type="partition", estimated_thickness_mm=120.0, confidence=0.9),
            WallHypothesis(id="w4", stroke_refs=["s4"], wall_type="partition", estimated_thickness_mm=120.0, confidence=0.9),
        ],
        openings=[
            OpeningHypothesis(id="d1", kind="door", wall_id="w1", opening_width_mm=820.0, confidence=0.85),
        ],
        dimensions=[],
        rooms=[],
        constraints=[],
    )


@pytest.fixture()
def mock_ai_provider(simple_ai_response: AIResponse) -> AsyncMock:
    """AsyncMock that always returns the simple_ai_response."""
    provider = AsyncMock()
    from app.infrastructure.ai.base import Ok
    provider.interpret.return_value = Ok(value=simple_ai_response)
    return provider
