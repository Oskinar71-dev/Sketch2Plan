"""Domain validation rules for a PlanGraph.

Each rule implements the Rule protocol and returns a RuleResult.
Rules are intentionally stateless — they receive a PlanGraph and return a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Protocol

if TYPE_CHECKING:
    from app.domain.entities.plan_graph import PlanGraph


# ── Rule protocol ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RuleResult:
    """Result of evaluating a single rule.

    Attributes:
        passed: True if the rule was satisfied.
        message: Human-readable description.
        severity: Classification of the finding.
        entity_ids: IDs of entities involved in the finding.
        rule_name: Name of the rule that produced this result.
    """

    passed: bool
    message: str
    severity: Literal["error", "warning", "info"]
    entity_ids: list[str]
    rule_name: str


class Rule(Protocol):
    """Protocol for all plan validation rules."""

    @property
    def name(self) -> str:
        """Unique rule name."""
        ...

    def evaluate(self, plan_graph: PlanGraph) -> RuleResult:
        """Evaluate the rule against *plan_graph* and return a result."""
        ...


# ── concrete rules ────────────────────────────────────────────────────────────

class NoOrphanWallsRule:
    """Every wall must connect to at least one other wall (degree ≥ 1).

    An orphan wall (degree 0) means an isolated segment that cannot form
    a room and is almost certainly a detection error.
    """

    name = "no_orphan_walls"

    def evaluate(self, plan_graph: PlanGraph) -> RuleResult:
        """Check for isolated wall nodes."""
        orphan_keys = [
            k for k in plan_graph.node_keys()
            if len(plan_graph.neighbours(k)) == 0
        ]
        if orphan_keys:
            return RuleResult(
                passed=False,
                message=f"Found {len(orphan_keys)} orphan wall endpoint(s).",
                severity="error",
                entity_ids=orphan_keys,
                rule_name=self.name,
            )
        return RuleResult(
            passed=True,
            message="No orphan walls.",
            severity="info",
            entity_ids=[],
            rule_name=self.name,
        )


class AtLeastOneRoomRule:
    """A valid plan must contain at least one closed room."""

    name = "at_least_one_room"

    def evaluate(self, plan_graph: PlanGraph) -> RuleResult:
        """Check that at least one room has been detected."""
        rooms = plan_graph.rooms()
        if not rooms:
            return RuleResult(
                passed=False,
                message="No closed rooms detected. Check wall connectivity.",
                severity="error",
                entity_ids=[],
                rule_name=self.name,
            )
        return RuleResult(
            passed=True,
            message=f"Found {len(rooms)} room(s).",
            severity="info",
            entity_ids=[r.id for r in rooms],
            rule_name=self.name,
        )


class WallMinLengthRule:
    """No wall may be shorter than a configurable minimum (default 80 mm).

    Very short walls typically result from detection noise.
    """

    name = "wall_min_length"

    def __init__(self, min_length_mm: float = 80.0) -> None:
        self._min_length_mm = min_length_mm

    def evaluate(self, plan_graph: PlanGraph) -> RuleResult:
        """Check that all walls meet the minimum length requirement."""
        short_walls = [
            w for w in plan_graph.walls() if w.length_mm < self._min_length_mm
        ]
        if short_walls:
            return RuleResult(
                passed=False,
                message=(
                    f"{len(short_walls)} wall(s) shorter than "
                    f"{self._min_length_mm} mm."
                ),
                severity="warning",
                entity_ids=[w.id for w in short_walls],
                rule_name=self.name,
            )
        return RuleResult(
            passed=True,
            message="All walls meet the minimum length.",
            severity="info",
            entity_ids=[],
            rule_name=self.name,
        )


class OpeningFitsWallRule:
    """Each opening's width must not exceed the wall it belongs to."""

    name = "opening_fits_wall"

    def evaluate(self, plan_graph: PlanGraph) -> RuleResult:
        """Check that opening widths are smaller than their host walls."""
        wall_by_id = {w.id: w for w in plan_graph.walls()}
        violations: list[str] = []

        for opening in plan_graph.openings():
            wall = wall_by_id.get(opening.wall_id)
            if wall is None:
                violations.append(opening.id)
                continue
            if opening.width_mm >= wall.length_mm:
                violations.append(opening.id)

        if violations:
            return RuleResult(
                passed=False,
                message=f"{len(violations)} opening(s) exceed their host wall length.",
                severity="warning",
                entity_ids=violations,
                rule_name=self.name,
            )
        return RuleResult(
            passed=True,
            message="All openings fit within their host walls.",
            severity="info",
            entity_ids=[],
            rule_name=self.name,
        )


class GraphConnectedRule:
    """The wall graph must be fully connected (no disconnected sub-graphs)."""

    name = "graph_connected"

    def evaluate(self, plan_graph: PlanGraph) -> RuleResult:
        """Check graph connectivity."""
        if not plan_graph.is_connected():
            return RuleResult(
                passed=False,
                message="Wall graph is not fully connected. Check for gaps.",
                severity="error",
                entity_ids=[],
                rule_name=self.name,
            )
        return RuleResult(
            passed=True,
            message="Wall graph is fully connected.",
            severity="info",
            entity_ids=[],
            rule_name=self.name,
        )


# ── default rule set ──────────────────────────────────────────────────────────

DEFAULT_RULES: list[Rule] = [
    NoOrphanWallsRule(),
    AtLeastOneRoomRule(),
    WallMinLengthRule(),
    OpeningFitsWallRule(),
    GraphConnectedRule(),
]
