"""Domain entities."""

from app.domain.entities.dimension import Dimension
from app.domain.entities.opening import Opening, OpeningKind
from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.primitive_set import PrimitiveSet, TextBox
from app.domain.entities.project import Project, ProjectStatus
from app.domain.entities.room import Room
from app.domain.entities.source_image import SourceImage
from app.domain.entities.validation_report import (
    Severity,
    ValidationFinding,
    ValidationReport,
)
from app.domain.entities.wall import Wall, WallType

__all__ = [
    "Dimension",
    "Opening",
    "OpeningKind",
    "PlanGraph",
    "PrimitiveSet",
    "Project",
    "ProjectStatus",
    "Room",
    "Severity",
    "SourceImage",
    "TextBox",
    "ValidationFinding",
    "ValidationReport",
    "Wall",
    "WallType",
]
