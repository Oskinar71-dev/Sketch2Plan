"""Geometric constraint descriptors.

These are *data* objects that describe a constraint to apply,
not algorithms. The constraint solver in infrastructure/geometry
consumes them.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ConstraintType(StrEnum):
    """Type of geometric constraint."""

    PERPENDICULAR = "perpendicular"
    PARALLEL = "parallel"
    FIXED_LENGTH = "fixed_length"
    ENDPOINT_COINCIDENT = "endpoint_coincident"


@dataclass(frozen=True)
class GeometricConstraint:
    """Describes a constraint between one or two walls.

    Attributes:
        constraint_type: The kind of constraint.
        wall_id_a: First wall involved.
        wall_id_b: Second wall involved (None for unary constraints).
        value: Optional numeric parameter (e.g. target length in mm).
        source: Where this constraint originated.
    """

    constraint_type: ConstraintType
    wall_id_a: str
    wall_id_b: str | None = None
    value: float | None = None
    source: str = "inferred"  # "inferred" | "user" | "ai"
