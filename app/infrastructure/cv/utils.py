"""CV ↔ Qt image conversion utilities.

This is the ONLY file in the infrastructure/cv package that may import PySide6.
"""

from __future__ import annotations

from pathlib import Path

import cv2  # type: ignore[import-untyped]
import numpy as np


def load_image(path: Path) -> np.ndarray:
    """Load an image from disk and return it as a BGR uint8 numpy array.

    Args:
        path: Path to the image file.

    Returns:
        BGR uint8 numpy array.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If OpenCV fails to decode the image.
    """
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")
    img = cv2.imread(str(path))
    if img is None:
        raise ValueError(f"OpenCV could not decode image at {path}")
    return img


def load_image_gray(path: Path) -> np.ndarray:
    """Load an image as a single-channel grayscale uint8 array."""
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"OpenCV could not decode image at {path}")
    return img


def to_grayscale(img: np.ndarray) -> np.ndarray:
    """Convert a BGR image to grayscale.

    If the image is already single-channel, return it unchanged.
    """
    if img.ndim == 2:
        return img
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def save_image(img: np.ndarray, path: Path) -> None:
    """Save a numpy image array to disk.

    Args:
        img: Image array (grayscale or BGR).
        path: Destination file path (extension determines format).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), img)


def numpy_to_qimage(arr: np.ndarray) -> "QImage":  # type: ignore[return]  # noqa: F821
    """Convert a numpy uint8 array to a QImage.

    Supports grayscale (H×W) and BGR colour (H×W×3) arrays.
    PySide6 is imported lazily to keep this file importable without Qt.
    """
    from PySide6.QtGui import QImage  # noqa: PLC0415

    if arr.ndim == 2:
        h, w = arr.shape
        return QImage(
            arr.data, w, h, w, QImage.Format.Format_Grayscale8
        ).copy()

    h, w, ch = arr.shape
    if ch == 3:
        rgb = cv2.cvtColor(arr, cv2.COLOR_BGR2RGB)
        return QImage(
            rgb.data, w, h, w * 3, QImage.Format.Format_RGB888
        ).copy()

    raise ValueError(f"Unsupported array shape: {arr.shape}")


def qimage_to_numpy(qimage: "QImage") -> np.ndarray:  # noqa: F821
    """Convert a QImage to a numpy uint8 array (BGR for colour, 2D for gray).

    PySide6 is imported lazily.
    """
    from PySide6.QtGui import QImage  # noqa: PLC0415

    fmt = qimage.format()
    if fmt == QImage.Format.Format_Grayscale8:
        w, h = qimage.width(), qimage.height()
        ptr = qimage.bits()
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape(h, w).copy()
        return arr

    # Convert anything else to RGB888 first
    rgb_image = qimage.convertToFormat(QImage.Format.Format_RGB888)
    w, h = rgb_image.width(), rgb_image.height()
    ptr = rgb_image.bits()
    arr = np.frombuffer(ptr, dtype=np.uint8).reshape(h, w, 3).copy()
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
