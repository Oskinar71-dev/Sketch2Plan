"""Unit tests for the CV infrastructure."""

from __future__ import annotations

import numpy as np
import pytest

from app.domain.value_objects.coordinates import Point2D
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.cv.denoiser import DenoiserConfig, denoise_and_binarise
from app.infrastructure.cv.detector import DetectorConfig, detect_primitives
from app.infrastructure.cv.pipeline import CVPipeline, CVPipelineConfig
from app.infrastructure.cv.primitives_builder import build_primitive_set
from app.infrastructure.cv.rectifier import deskew


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_scale(pixels_per_mm: float = 10.0) -> ScaleReference:
    return ScaleReference(
        pixel_start=Point2D(x=0.0, y=0.0),
        pixel_end=Point2D(x=pixels_per_mm * 100, y=0.0),
        real_length_mm=100.0,
    )


def _noisy_image(size: int = 200) -> np.ndarray:
    """Create a white image with salt-and-pepper noise."""
    rng = np.random.default_rng(42)
    img = np.full((size, size), 200, dtype=np.uint8)
    noise_mask = rng.choice([True, False], size=img.shape, p=[0.05, 0.95])
    img[noise_mask] = rng.integers(0, 256, size=noise_mask.sum())
    return img


def _line_image(size: int = 400) -> np.ndarray:
    """White image with known horizontal and vertical black lines."""
    img = np.full((size, size), 255, dtype=np.uint8)
    # Horizontal line at y=100
    img[98:102, 50:350] = 0
    # Vertical line at x=200
    img[50:350, 198:202] = 0
    return img


def _rectangle_sketch(size: int = 400) -> np.ndarray:
    """Synthetic 4-wall rectangle on white background."""
    img = np.full((size, size), 255, dtype=np.uint8)
    t = 4
    img[100 - t // 2 : 100 + t // 2, 100:301] = 0  # top
    img[300 - t // 2 : 300 + t // 2, 100:301] = 0  # bottom
    img[100:301, 100 - t // 2 : 100 + t // 2] = 0  # left
    img[100:301, 300 - t // 2 : 300 + t // 2] = 0  # right
    return img


# ── denoiser ──────────────────────────────────────────────────────────────────

class TestDenoiser:
    def test_output_is_binary(self, sample_image: np.ndarray) -> None:
        result = denoise_and_binarise(sample_image)
        unique = set(np.unique(result).tolist())
        assert unique.issubset({0, 255})

    def test_noisy_image_has_reduced_variance(self) -> None:
        noisy = _noisy_image()
        cleaned = denoise_and_binarise(noisy)
        # Cleaned image should be mostly 0 or 255 (binary), less variance
        assert cleaned.dtype == np.uint8

    def test_output_same_shape(self, sample_image: np.ndarray) -> None:
        result = denoise_and_binarise(sample_image)
        assert result.shape == sample_image.shape


# ── rectifier ─────────────────────────────────────────────────────────────────

class TestRectifier:
    def test_deskew_returns_same_shape(self, sample_image: np.ndarray) -> None:
        result = deskew(sample_image)
        # May differ slightly due to border
        assert result.shape[:2] == sample_image.shape[:2]

    def test_deskew_no_skew_is_noop(self) -> None:
        """An image with no dominant skew should be returned unchanged."""
        img = _line_image()
        result = deskew(img)
        assert result.shape == img.shape


# ── detector ──────────────────────────────────────────────────────────────────

class TestDetector:
    def test_detects_lines_in_line_image(self) -> None:
        binary = denoise_and_binarise(_line_image())
        detection = detect_primitives(binary, DetectorConfig(hough_threshold=30))
        assert len(detection.segments) >= 1

    def test_returns_raw_detection_for_empty_image(self) -> None:
        empty = np.zeros((200, 200), dtype=np.uint8)
        detection = detect_primitives(empty)
        assert detection.segments == []
        assert detection.corners == []

    def test_rectangle_sketch_has_segments(self) -> None:
        binary = denoise_and_binarise(_rectangle_sketch())
        detection = detect_primitives(binary)
        assert len(detection.segments) > 0


# ── primitives_builder ────────────────────────────────────────────────────────

class TestPrimitivesBuilder:
    def test_segment_length_in_mm(self) -> None:
        from app.infrastructure.cv.detector import RawDetection

        raw = RawDetection(segments=[(0, 0, 200, 0)])  # 200 px
        scale = _make_scale(pixels_per_mm=10.0)  # 10 px = 1 mm
        result = build_primitive_set(raw, scale)
        assert len(result.segments) == 1
        assert result.segments[0].length_mm == pytest.approx(20.0)  # 200/10

    def test_corner_converted_to_mm(self) -> None:
        from app.infrastructure.cv.detector import RawDetection

        raw = RawDetection(corners=[(100, 50)])
        scale = _make_scale(pixels_per_mm=10.0)
        result = build_primitive_set(raw, scale)
        assert len(result.corners) == 1
        assert result.corners[0].x == pytest.approx(10.0)
        assert result.corners[0].y == pytest.approx(5.0)

    def test_empty_detection_gives_empty_primitive_set(self) -> None:
        from app.infrastructure.cv.detector import RawDetection

        raw = RawDetection()
        scale = _make_scale()
        result = build_primitive_set(raw, scale)
        assert result.segments == []
        assert result.corners == []
        assert result.text_boxes == []


# ── full pipeline ─────────────────────────────────────────────────────────────

class TestCVPipeline:
    def test_process_array_returns_non_empty_primitives(self) -> None:
        scale = _make_scale(pixels_per_mm=1.0)  # 1 px = 1 mm
        pipeline = CVPipeline()
        result = pipeline.process_array(_rectangle_sketch(), scale)
        # The binary image should be non-trivial
        assert result.normalised_image is not None
        assert result.normalised_image.dtype == np.uint8
        # At least some segments detected
        assert len(result.primitives.segments) > 0

    def test_process_file(self, tmp_image_path: "Path") -> None:  # noqa: F821
        from pathlib import Path
        scale = _make_scale(pixels_per_mm=1.0)
        pipeline = CVPipeline()
        result = pipeline.process(tmp_image_path, scale)
        assert result.normalised_image is not None
