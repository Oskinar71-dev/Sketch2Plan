"""Exporter factory — returns the correct exporter for a given format."""

from __future__ import annotations

from app.infrastructure.exporters.base import Exporter
from app.infrastructure.exporters.dxf_exporter import DXFExporter
from app.infrastructure.exporters.json_exporter import JSONExporter
from app.infrastructure.exporters.pdf_exporter import PDFExporter
from app.infrastructure.exporters.svg_exporter import SVGExporter

_EXPORTERS: dict[str, type[Exporter]] = {
    "dxf": DXFExporter,  # type: ignore[type-abstract]
    "svg": SVGExporter,  # type: ignore[type-abstract]
    "pdf": PDFExporter,  # type: ignore[type-abstract]
    "json": JSONExporter,  # type: ignore[type-abstract]
}


def get_exporter(format: str) -> Exporter:
    """Return an exporter instance for the given format.

    Args:
        format: One of "dxf", "svg", "pdf", "json" (case-insensitive).

    Returns:
        The appropriate Exporter instance.

    Raises:
        ValueError: If the format is not supported.
    """
    key = format.lower().strip()
    cls = _EXPORTERS.get(key)
    if cls is None:
        supported = ", ".join(_EXPORTERS.keys())
        raise ValueError(f"Unsupported export format: {format!r}. Supported: {supported}")
    return cls()
