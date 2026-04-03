"""GeometryEngine — the authoritative facade for all geometric operations.

Key responsibility: AI proposes, Geometry Engine decides.
No coordinate decisions are made outside this module.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.constraints.geometric_constraints import GeometricConstraint
from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.primitive_set import PrimitiveSet
from app.domain.entities.validation_report import ValidationReport
from app.infrastructure.ai.base import AIError, Err, Ok
from app.infrastructure.ai.schemas.ai_response import AIResponse
from app.infrastructure.geometry.constraint_solver import apply_constraints
from app.infrastructure.geometry.graph_builder import build_graph_from_ai_response
from app.infrastructure.geometry.room_detector import detect_rooms
from app.infrastructure.geometry.snapper import snap_endpoints
from app.infrastructure.geometry.validator import validate


@dataclass
class GeometryError:
    """Describes a geometry engine failure."""

    message: str
    stage: str = ""  # "graph_build" | "snap" | "rooms" | "constraints" | "validate"


class GeometryEngine:
    """Facade for the full geometric reconstruction pipeline.

    Usage:
        engine = GeometryEngine()
        result = engine.build_plan(ai_response, primitives)
        if isinstance(result, Ok):
            report = engine.validate(result.value)
    """

    def __init__(
        self,
        snap_tolerance_mm: float = 50.0,
        min_room_area_mm2: float = 1_000_000.0,
    ) -> None:
        self._snap_tolerance_mm = snap_tolerance_mm
        self._min_room_area_mm2 = min_room_area_mm2

    def build_plan(
        self,
        ai_response: AIResponse,
        primitives: PrimitiveSet,
    ) -> Ok[PlanGraph] | Err[GeometryError]:
        """Build a complete PlanGraph from AI hypotheses and CV primitives.

        Pipeline:
            1. Build initial graph from AI wall hypotheses
            2. Snap nearby endpoints
            3. Apply geometric constraints (perpendicularity, parallelism)
            4. Detect enclosed rooms via cycle analysis

        Args:
            ai_response: Structured AI output.
            primitives:  CV primitive set (coordinates in mm).

        Returns:
            Ok(PlanGraph) on success, Err(GeometryError) on failure.
        """
        # Stage 1: build initial graph
        try:
            graph = build_graph_from_ai_response(ai_response, primitives)
        except Exception as exc:  # noqa: BLE001
            return Err(GeometryError(message=str(exc), stage="graph_build"))

        if graph.wall_count() == 0:
            return Err(
                GeometryError(
                    message="No walls could be built from AI response.",
                    stage="graph_build",
                )
            )

        # Stage 2: snap endpoints
        try:
            graph = snap_endpoints(graph, self._snap_tolerance_mm)
        except Exception as exc:  # noqa: BLE001
            return Err(GeometryError(message=str(exc), stage="snap"))

        # Stage 3: apply constraints
        try:
            graph = apply_constraints(graph)
        except Exception as exc:  # noqa: BLE001
            return Err(GeometryError(message=str(exc), stage="constraints"))

        # Stage 4: detect rooms
        try:
            rooms = detect_rooms(graph, self._min_room_area_mm2)
            for room in rooms:
                graph.add_room(room)
        except Exception as exc:  # noqa: BLE001
            return Err(GeometryError(message=str(exc), stage="rooms"))

        return Ok(value=graph)

    def validate(
        self,
        graph: PlanGraph,
        rules: list[object] | None = None,
    ) -> ValidationReport:
        """Run all validation rules against *graph*.

        Args:
            graph: The PlanGraph to validate.
            rules: Optional custom rule list.

        Returns:
            ValidationReport with findings.
        """
        report = validate(graph, rules)  # type: ignore[arg-type]
        graph.set_validation_report(report)
        return report

    def apply_user_constraint(
        self,
        graph: PlanGraph,
        constraint: GeometricConstraint,
    ) -> Ok[PlanGraph] | Err[GeometryError]:
        """Apply a single user-defined constraint to the graph.

        Args:
            graph:      Current PlanGraph.
            constraint: The constraint to apply.

        Returns:
            Ok(PlanGraph) with the constraint applied, Err on failure.
        """
        from app.domain.constraints.geometric_constraints import ConstraintType

        try:
            if constraint.constraint_type == ConstraintType.PERPENDICULAR:
                wa = next(
                    (w for w in graph.walls() if w.id == constraint.wall_id_a),
                    None,
                )
                wb = next(
                    (w for w in graph.walls() if w.id == constraint.wall_id_b),
                    None,
                ) if constraint.wall_id_b else None

                if wa is None or wb is None:
                    return Err(
                        GeometryError(
                            message="Wall(s) not found for constraint.",
                            stage="constraints",
                        )
                    )

                from app.infrastructure.geometry.constraint_solver import (
                    _force_perpendicular,
                )

                new_wb = _force_perpendicular(wa, wb)
                new_graph = PlanGraph(graph_id=graph.id)
                for w in graph.walls():
                    if w.id == new_wb.id:
                        new_graph.add_wall(new_wb)
                    else:
                        new_graph.add_wall(w)
                for o in graph.openings():
                    new_graph.add_opening(o)
                for r in graph.rooms():
                    new_graph.add_room(r)
                for d in graph.dimensions():
                    new_graph.add_dimension(d)
                return Ok(value=new_graph)

            return Ok(value=graph)  # Unknown constraint type — no-op

        except Exception as exc:  # noqa: BLE001
            return Err(GeometryError(message=str(exc), stage="constraints"))
