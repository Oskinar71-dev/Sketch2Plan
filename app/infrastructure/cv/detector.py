"""Geometric primitive detection from a binarised sketch image."""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2  # type: ignore[import-untyped]
import numpy as np


@dataclass
class DetectorConfig:
    """Configuration for the primitive detector."""

    # Probabilistic Hough transform parameters
    hough_rho: float = 1.0
    hough_theta: float = float(np.pi / 180)
    hough_threshold: int = 50
    hough_min_line_length: int = 30
    hough_max_line_gap: int = 10

    # Shi-Tomasi corner detector
    corner_max_corners: int = 200
    corner_quality_level: float = 0.01
    corner_min_distance: float = 20.0

    # Contour / region detection
    min_region_area_px: float = 400.0


@dataclass
class RawDetection:
    """Raw detection results in pixel coordinates.

    All values are in pixels (not mm).

    Attributes:
        segments: Each segment as (x1, y1, x2, y2).
        corners: Each corner as (x, y).
        text_regions: Each text bounding box as (x, y, w, h).
        closed_regions: Each region as a list of (x, y) corner points.
    """

    segments: list[tuple[int, int, int, int]] = field(default_factory=list)
    corners: list[tuple[int, int]] = field(default_factory=list)
    text_regions: list[tuple[int, int, int, int]] = field(default_factory=list)
    closed_regions: list[list[tuple[int, int]]] = field(default_factory=list)


def detect_primitives(
    binary_img: np.ndarray,
    config: DetectorConfig | None = None,
) -> RawDetection:
    """Detect line segments, corners, and closed regions in a binary image.

    Args:
        binary_img: Binary uint8 image (255 = foreground lines, 0 = background).
        config: Optional detector configuration.

    Returns:
        RawDetection with all detected primitives in pixel coordinates.
    """
    cfg = config or DetectorConfig()

    segments = _detect_segments(binary_img, cfg)
    corners = _detect_corners(binary_img, cfg)
    closed_regions = _detect_closed_regions(binary_img, cfg)
    text_regions = _detect_text_regions(binary_img)

    return RawDetection(
        segments=segments,
        corners=corners,
        text_regions=text_regions,
        closed_regions=closed_regions,
    )


def _detect_segments(
    img: np.ndarray,
    cfg: DetectorConfig,
) -> list[tuple[int, int, int, int]]:
    """Detect line segments using Probabilistic Hough Transform."""
    lines = cv2.HoughLinesP(
        img,
        rho=cfg.hough_rho,
        theta=cfg.hough_theta,
        threshold=cfg.hough_threshold,
        minLineLength=cfg.hough_min_line_length,
        maxLineGap=cfg.hough_max_line_gap,
    )
    if lines is None:
        return []
    return [(int(x1), int(y1), int(x2), int(y2)) for x1, y1, x2, y2 in lines[:, 0]]


def _detect_corners(
    img: np.ndarray,
    cfg: DetectorConfig,
) -> list[tuple[int, int]]:
    """Detect corner points using Shi-Tomasi corner detector."""
    float_img = np.float32(img)
    corners_raw = cv2.goodFeaturesToTrack(
        float_img,
        maxCorners=cfg.corner_max_corners,
        qualityLevel=cfg.corner_quality_level,
        minDistance=cfg.corner_min_distance,
    )
    if corners_raw is None:
        return []
    return [(int(p[0][0]), int(p[0][1])) for p in corners_raw]


def _detect_closed_regions(
    img: np.ndarray,
    cfg: DetectorConfig,
) -> list[list[tuple[int, int]]]:
    """Detect closed contour regions using external contour finding."""
    contours, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions: list[list[tuple[int, int]]] = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < cfg.min_region_area_px:
            continue
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        pts = [(int(p[0][0]), int(p[0][1])) for p in approx]
        if len(pts) >= 3:
            regions.append(pts)
    return regions


def _detect_text_regions(img: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Detect candidate text bounding boxes using MSER.

    Returns bounding boxes as (x, y, w, h).
    This is a heuristic — short, blob-like regions are candidate labels.
    """
    mser = cv2.MSER_create()
    # MSER expects grayscale; invert because MSER looks for dark regions
    inverted = cv2.bitwise_not(img)
    regions, _ = mser.detectRegions(inverted)

    boxes: list[tuple[int, int, int, int]] = []
    for region in regions:
        x, y, w, h = cv2.boundingRect(region.reshape(-1, 1, 2))
        aspect = w / max(h, 1)
        area = w * h
        # Filter: small boxes with reasonable text aspect ratio
        if 200 < area < 20_000 and 0.2 < aspect < 10:
            boxes.append((int(x), int(y), int(w), int(h)))

    return _deduplicate_boxes(boxes)


def _deduplicate_boxes(
    boxes: list[tuple[int, int, int, int]],
    overlap_threshold: float = 0.5,
) -> list[tuple[int, int, int, int]]:
    """Remove heavily overlapping bounding boxes (greedy NMS-like)."""
    if not boxes:
        return boxes
    kept: list[tuple[int, int, int, int]] = []
    for box in boxes:
        x1, y1, w1, h1 = box
        dominated = False
        for kx, ky, kw, kh in kept:
            ix = max(0, min(x1 + w1, kx + kw) - max(x1, kx))
            iy = max(0, min(y1 + h1, ky + kh) - max(y1, ky))
            inter = ix * iy
            union = w1 * h1 + kw * kh - inter
            if union > 0 and inter / union > overlap_threshold:
                dominated = True
                break
        if not dominated:
            kept.append(box)
    return kept
