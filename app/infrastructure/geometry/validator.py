"""Geometry validator — runs all domain rules against a PlanGraph."""

from __future__ import annotations

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.validation_report import (
    Severity,
    ValidationFinding,
    ValidationReport,
)
from app.domain.rules.plan_rules import DEFAULT_RULES, Rule


def validate(
    graph: PlanGraph,
    rules: list[Rule] | None = None,
) -> ValidationReport:
    """Run all validation rules against *graph*.

    Args:
        graph: The PlanGraph to validate.
        rules: Optional custom rule list (defaults to DEFAULT_RULES).

    Returns:
        ValidationReport summarising all findings.
    """
    active_rules = rules if rules is not None else DEFAULT_RULES
    findings: list[ValidationFinding] = []

    for rule in active_rules:
        result = rule.evaluate(graph)
        if not result.passed:
            findings.append(
                ValidationFinding(
                    severity=Severity(result.severity),
                    message=result.message,
                    entity_ids=result.entity_ids,
                    rule_name=result.rule_name,
                )
            )

    is_closed = len(graph.rooms()) > 0 and graph.is_connected()

    return ValidationReport(findings=findings, is_closed=is_closed)
