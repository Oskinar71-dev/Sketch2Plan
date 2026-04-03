"""Project repository — SQLite-backed persistence for Project entities."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.domain.entities.project import Project, ProjectStatus
from app.infrastructure.persistence.repositories.base import Repository


class ProjectRepository(Repository[Project]):
    """Persists and retrieves Project entities via SQLite.

    Args:
        db_path: Path to the SQLite file (or Path(":memory:") for tests).
    """

    def __init__(self, db_path: Path | None = None) -> None:
        from app.infrastructure.persistence.database import get_db_path

        self._db_path = db_path or get_db_path()

    def _connect(self) -> sqlite3.Connection:
        path_str = ":memory:" if self._db_path == Path(":memory:") else str(self._db_path)
        conn = sqlite3.connect(path_str)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def get(self, entity_id: str) -> Project | None:
        """Retrieve a Project by ID."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ?", (entity_id,)
            ).fetchone()
            if row is None:
                return None
            return self._row_to_project(row)
        finally:
            conn.close()

    def save(self, entity: Project) -> None:
        """Insert or replace a Project."""
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO projects
                    (id, name, status, source_image_id, plan_graph_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entity.id,
                    entity.name,
                    entity.status.value,
                    entity.source_image_id,
                    entity.plan_graph_id,
                    entity.created_at.isoformat(),
                    entity.updated_at.isoformat(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def list_all(self) -> list[Project]:
        """Return all Projects, ordered by created_at descending."""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM projects ORDER BY created_at DESC"
            ).fetchall()
            return [self._row_to_project(row) for row in rows]
        finally:
            conn.close()

    def delete(self, entity_id: str) -> None:
        """Delete a Project by ID."""
        conn = self._connect()
        try:
            conn.execute("DELETE FROM projects WHERE id = ?", (entity_id,))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Project:
        from datetime import datetime

        return Project(
            id=row["id"],
            name=row["name"],
            status=ProjectStatus(row["status"]),
            source_image_id=row["source_image_id"],
            plan_graph_id=row["plan_graph_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )
