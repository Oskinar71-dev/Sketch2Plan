"""Perspective correction and deskew for sketch images."""

from __future__ import annotations

import cv2  # type: ignore[import-untyped]
import numpy as np

from app.infrastructure.cv.utils import to_grayscale


def deskew(img: np.ndarray) -> np.ndarray:
    """Correct the rotation of a predominantly horizontal/vertical sketch.

    Uses Hough line voting to estimate the dominant skew angle and then
    rotates the image to correct it.

    Args:
        img: Grayscale or BGR uint8 image.

    Returns:
        Deskewed image of the same type and approximate size.
    """
    gray = to_grayscale(img.copy())
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLines(edges, 1, np.pi / 180, threshold=80)

    if lines is None:
        return img

    angles: list[float] = []
    for line in lines:
        rho, theta = line[0]
        # Consider only near-horizontal lines (within 15° of 0° or 180°)
        angle_deg = np.degrees(theta)
        if angle_deg < 15 or angle_deg > 165:
            angles.append(angle_deg)

    if not angles:
        return img

    median_angle = float(np.median(angles))
    # Convert to skew correction angle
    if median_angle > 90:
        skew = median_angle - 180.0
    else:
        skew = median_angle

    if abs(skew) < 0.5:
        return img  # negligible skew

    h, w = img.shape[:2]
    center = (w / 2.0, h / 2.0)
    rot_matrix = cv2.getRotationMatrix2D(center, skew, 1.0)
    rotated = cv2.warpAffine(
        img, rot_matrix, (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated


def detect_quad(img: np.ndarray) -> np.ndarray | None:
    """Attempt to detect a 4-corner document/sketch border.

    Args:
        img: Grayscale or BGR uint8 image.

    Returns:
        A (4, 2) float32 array of corner points in reading order
        (top-left, top-right, bottom-right, bottom-left), or None if
        no quadrilateral could be reliably detected.
    """
    gray = to_grayscale(img.copy())
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    # Dilate to close small gaps
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    edges = cv2.dilate(edges, kernel)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    # Find the largest contour
    largest = max(contours, key=cv2.contourArea)
    peri = cv2.arcLength(largest, True)
    approx = cv2.approxPolyDP(largest, 0.02 * peri, True)

    if len(approx) != 4:
        return None

    pts = approx.reshape(4, 2).astype(np.float32)
    return _order_quad_points(pts)


def apply_homography(img: np.ndarray, quad: np.ndarray) -> np.ndarray:
    """Warp an image so that the given quadrilateral fills a rectangle.

    Args:
        img: Source image (grayscale or BGR).
        quad: (4, 2) float32 array of corner points in reading order.

    Returns:
        Perspective-corrected image.
    """
    tl, tr, br, bl = quad.astype(np.float32)

    width = max(
        float(np.linalg.norm(br - bl)),
        float(np.linalg.norm(tr - tl)),
    )
    height = max(
        float(np.linalg.norm(tr - br)),
        float(np.linalg.norm(tl - bl)),
    )

    dst = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype=np.float32,
    )

    matrix = cv2.getPerspectiveTransform(quad, dst)
    warped = cv2.warpPerspective(img, matrix, (int(width), int(height)))
    return warped


def _order_quad_points(pts: np.ndarray) -> np.ndarray:
    """Reorder 4 points as (top-left, top-right, bottom-right, bottom-left)."""
    rect = np.zeros((4, 2), dtype=np.float32)
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).ravel()

    rect[0] = pts[np.argmin(s)]   # top-left: smallest sum
    rect[2] = pts[np.argmax(s)]   # bottom-right: largest sum
    rect[1] = pts[np.argmin(diff)]  # top-right: smallest diff
    rect[3] = pts[np.argmax(diff)]  # bottom-left: largest diff
    return rect
