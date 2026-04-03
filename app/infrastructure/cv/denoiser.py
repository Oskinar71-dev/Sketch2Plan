"""Image denoising and binarisation for sketch preprocessing."""

from __future__ import annotations

from dataclasses import dataclass

import cv2  # type: ignore[import-untyped]
import numpy as np

from app.infrastructure.cv.utils import to_grayscale


@dataclass
class DenoiserConfig:
    """Configuration for the denoising pipeline step."""

    # fastNlMeansDenoising strength (higher = more denoising)
    denoise_strength: int = 10
    # Gaussian blur kernel size (must be odd)
    blur_kernel_size: int = 3
    # CLAHE clip limit for contrast enhancement
    clahe_clip_limit: float = 2.0
    # CLAHE tile grid size
    clahe_tile_size: tuple[int, int] = (8, 8)
    # Adaptive threshold block size (must be odd)
    adaptive_block_size: int = 11
    # Adaptive threshold constant subtracted from mean
    adaptive_c: int = 2


def denoise_and_binarise(
    img: np.ndarray,
    config: DenoiserConfig | None = None,
) -> np.ndarray:
    """Convert a sketch image to a clean binary image.

    Pipeline:
        1. Convert to grayscale
        2. Enhance contrast (CLAHE)
        3. Reduce noise (fast NL-means)
        4. Adaptive threshold → binary
        5. Morphological cleanup

    Args:
        img: Input image (grayscale or BGR).
        config: Optional denoiser configuration.

    Returns:
        Binary uint8 image (0 = background, 255 = sketch lines).
    """
    cfg = config or DenoiserConfig()
    gray = to_grayscale(img.copy())

    # 1. Contrast enhancement
    clahe = cv2.createCLAHE(
        clipLimit=cfg.clahe_clip_limit,
        tileGridSize=cfg.clahe_tile_size,
    )
    enhanced = clahe.apply(gray)

    # 2. Noise reduction
    denoised = cv2.fastNlMeansDenoising(
        enhanced,
        h=float(cfg.denoise_strength),
        templateWindowSize=7,
        searchWindowSize=21,
    )

    # 3. Adaptive binarisation
    binary = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        cfg.adaptive_block_size,
        cfg.adaptive_c,
    )

    # 4. Morphological cleanup — remove small specks
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

    return cleaned


def enhance_contrast_only(img: np.ndarray, clip_limit: float = 2.0) -> np.ndarray:
    """Apply CLAHE contrast enhancement without binarisation.

    Useful for visualisation in the UI.
    """
    gray = to_grayscale(img.copy())
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
    return clahe.apply(gray)
