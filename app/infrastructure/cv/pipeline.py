"""CV Pipeline — orchestrates the full image preprocessing chain."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.domain.entities.primitive_set import PrimitiveSet
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.cv.denoiser import DenoiserConfig, denoise_and_binarise
from app.infrastructure.cv.detector import DetectorConfig, detect_primitives
from app.infrastructure.cv.primitives_builder import build_primitive_set
from app.infrastructure.cv.rectifier import deskew
from app.infrastructure.cv.utils import load_image_gray, save_image


@dataclass
class CVPipelineConfig:
    """Top-level CV pipeline configuration."""

    denoiser: DenoiserConfig = None  # type: ignore[assignment]
    detector: DetectorConfig = None  # type: ignore[assignment]
    save_intermediate: bool = False

    def __post_init__(self) -> None:
        if self.denoiser is None:
            self.denoiser = DenoiserConfig()
        if self.detector is None:
            self.detector = DetectorConfig()


@dataclass
class CVResult:
    """Result of running the CV pipeline.

    Attributes:
        normalised_image: The cleaned, deskewed binary image (uint8 numpy array).
        primitives:       Detected primitives in mm (requires scale_reference).
    """

    normalised_image: np.ndarray
    primitives: PrimitiveSet


class CVPipeline:
    """Orchestrates the full CV preprocessing pipeline.

    The pipeline runs in this order:
        1. Load image
        2. Deskew (rotation correction)
        3. Denoise + binarise
        4. Detect primitives (pixel coords)
        5. Convert detections to mm using ScaleReference
    """

    def __init__(self, config: CVPipelineConfig | None = None) -> None:
        """Initialise the pipeline with an optional configuration."""
        self._config = config or CVPipelineConfig()

    def process(
        self,
        image_path: Path,
        scale: ScaleReference,
        intermediate_dir: Path | None = None,
    ) -> CVResult:
        """Run the full pipeline on an image file.

        Args:
            image_path:       Path to the source sketch image.
            scale:            Pixel-to-mm scale reference.
            intermediate_dir: If set and save_intermediate is True, saves
                              each processing stage as a PNG here.

        Returns:
            CVResult with normalised image and primitives in mm.
        """
        # Step 1: Load
        gray = load_image_gray(image_path)

        # Step 2: Deskew
        deskewed = deskew(gray)
        if self._config.save_intermediate and intermediate_dir:
            save_image(deskewed, intermediate_dir / "01_deskewed.png")

        # Step 3: Denoise + binarise
        binary = denoise_and_binarise(deskewed, self._config.denoiser)
        if self._config.save_intermediate and intermediate_dir:
            save_image(binary, intermediate_dir / "02_binary.png")

        # Step 4: Detect primitives (pixel coords)
        raw_detection = detect_primitives(binary, self._config.detector)

        # Step 5: Convert to mm
        primitives = build_primitive_set(raw_detection, scale)

        return CVResult(normalised_image=binary, primitives=primitives)

    def process_array(
        self,
        image: np.ndarray,
        scale: ScaleReference,
    ) -> CVResult:
        """Run the pipeline on an in-memory numpy image array.

        Useful for testing without disk I/O.

        Args:
            image: Grayscale or BGR uint8 numpy array.
            scale: Pixel-to-mm scale reference.

        Returns:
            CVResult with normalised image and primitives in mm.
        """
        from app.infrastructure.cv.utils import to_grayscale

        gray = to_grayscale(image)

        deskewed = deskew(gray)
        binary = denoise_and_binarise(deskewed, self._config.denoiser)
        raw_detection = detect_primitives(binary, self._config.detector)
        primitives = build_primitive_set(raw_detection, scale)

        return CVResult(normalised_image=binary, primitives=primitives)
