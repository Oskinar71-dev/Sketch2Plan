"""JSON exporter — canonical interchange format (README §10.4)."""

from __future__ import annotations

import json
from pathlib import Path

from app.domain.entities.plan_graph import PlanGraph
from app.infrastructure.ai.base import Err, Ok
from app.infrastructure.exporters.base import ExportError, ExportOptions


class JSONExporter:
    """Exports a PlanGraph to the canonical JSON format defined in README §10.4."""

    def export(
        self,
        plan_graph: PlanGraph,
        output_path: Path,
        options: ExportOptions | None = None,
    ) -> Ok[Path] | Err[ExportError]:
        opts = options or ExportOptions()
        try:
            report = plan_graph.get_validation_report()

            payload: dict[str, object] = {
                "units": "mm",
                "walls": [w.model_dump() for w in plan_graph.walls()],
                "openings": [o.model_dump() for o in plan_graph.openings()],
                "rooms": [r.model_dump() for r in plan_graph.rooms()],
                "dimensions": [d.model_dump() for d in plan_graph.dimensions()],
                "validation": {
                    "is_closed": report.is_closed if report else False,
                    "warnings": [
                        {"message": f.message, "rule": f.rule_name}
                        for f in (report.warnings if report else [])
                    ],
                    "conflicts": [
                        {"message": f.message, "rule": f.rule_name}
                        for f in (report.errors if report else [])
                    ],
                },
            }

            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
            return Ok(value=output_path)

        except Exception as exc:  # noqa: BLE001
            return Err(ExportError(message=str(exc), format="json"))
