"""ValidationReport entity — result of geometric validation."""

from __future__ import annotations

from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class Severity(StrEnum):
    """Severity level of a validation finding."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationFinding(BaseModel):
    """A single validation finding."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    severity: Severity
    message: str
    entity_ids: list[str] = Field(default_factory=list)
    rule_name: str = ""


class ValidationReport(BaseModel):
    """Aggregated result of all validation rules applied to a PlanGraph.

    Attributes:
        findings: All findings from all rules.
        is_closed: Whether all room polygons are topologically closed.
    """

    model_config = ConfigDict(frozen=True)

    findings: list[ValidationFinding] = Field(default_factory=list)
    is_closed: bool = False

    @property
    def errors(self) -> list[ValidationFinding]:
        """Only ERROR-severity findings."""
        return [f for f in self.findings if f.severity == Severity.ERROR]

    @property
    def warnings(self) -> list[ValidationFinding]:
        """Only WARNING-severity findings."""
        return [f for f in self.findings if f.severity == Severity.WARNING]

    @property
    def has_blocking_errors(self) -> bool:
        """True if any ERROR-severity finding exists."""
        return len(self.errors) > 0

    @property
    def passed(self) -> bool:
        """True if no errors and the plan is closed."""
        return not self.has_blocking_errors and self.is_closed
