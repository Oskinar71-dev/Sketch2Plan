"""PlanGraph repository — serialises to JSON and stores in SQLite."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from app.domain.entities.plan_graph import PlanGraph
from app.infrastructure.persistence.repositories.base import Repository


class PlanGraphRepository(Repository[PlanGraph]):
    """Persists PlanGraph as JSON in the plan_graphs table.

    Args:
        db_path: Path to the SQLite file.
    """

    def __init__(self, project_id: str, db_path: Path | None = None) -> None:
        from app.infrastructure.persistence.database import get_db_path

        self._db_path = db_path or get_db_path()
        self._project_id = project_id

    def _connect(self) -> sqlite3.Connection:
        path_str = ":memory:" if self._db_path == Path(":memory:") else str(self._db_path)
        conn = sqlite3.connect(path_str)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def get(self, entity_id: str) -> PlanGraph | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM plan_graphs WHERE id = ?", (entity_id,)
            ).fetchone()
            if row is None:
                return None
            data = json.loads(row["data_json"])
            return PlanGraph.from_dict(data)
        finally:
            conn.close()

    def save(self, entity: PlanGraph) -> None:
        data_json = json.dumps(entity.to_dict())
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO plan_graphs
                    (id, project_id, data_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (entity.id, self._project_id, data_json, datetime.utcnow().isoformat()),
            )
            conn.commit()
        finally:
            conn.close()

    def list_all(self) -> list[PlanGraph]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM plan_graphs WHERE project_id = ? ORDER BY created_at DESC",
                (self._project_id,),
            ).fetchall()
            result: list[PlanGraph] = []
            for row in rows:
                data = json.loads(row["data_json"])
                result.append(PlanGraph.from_dict(data))
            return result
        finally:
            conn.close()

    def delete(self, entity_id: str) -> None:
        conn = self._connect()
        try:
            conn.execute("DELETE FROM plan_graphs WHERE id = ?", (entity_id,))
            conn.commit()
        finally:
            conn.close()
