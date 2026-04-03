"""Unit tests for persistence layer (each test uses a fresh temp SQLite file)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.entities.plan_graph import PlanGraph
from app.domain.entities.project import Project, ProjectStatus
from app.domain.entities.room import Room
from app.domain.entities.wall import Wall, WallType
from app.domain.value_objects.coordinates import Point2D, Segment2D
from app.infrastructure.persistence.database import run_migrations
from app.infrastructure.persistence.repositories.plan_graph_repo import PlanGraphRepository
from app.infrastructure.persistence.repositories.project_repo import ProjectRepository


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    """Fresh SQLite file with migrations applied."""
    path = tmp_path / "test.db"
    run_migrations(path)
    return path


# ── migration runner ──────────────────────────────────────────────────────────

class TestMigrations:
    def test_migrations_create_schema(self, tmp_path: Path) -> None:
        path = tmp_path / "migrate_test.db"
        run_migrations(path)
        assert path.exists()

    def test_migrations_idempotent(self, tmp_path: Path) -> None:
        path = tmp_path / "idempotent.db"
        run_migrations(path)
        run_migrations(path)  # second call must not raise


# ── project repository ────────────────────────────────────────────────────────

class TestProjectRepository:
    def test_save_and_get_round_trip(self, db_path: Path) -> None:
        repo = ProjectRepository(db_path=db_path)
        project = Project(name="Test Project")
        repo.save(project)
        fetched = repo.get(project.id)
        assert fetched is not None
        assert fetched.id == project.id
        assert fetched.name == "Test Project"
        assert fetched.status == ProjectStatus.CREATED

    def test_get_nonexistent_returns_none(self, db_path: Path) -> None:
        repo = ProjectRepository(db_path=db_path)
        assert repo.get("nonexistent-id") is None

    def test_save_updates_existing(self, db_path: Path) -> None:
        repo = ProjectRepository(db_path=db_path)
        project = Project(name="Original")
        repo.save(project)
        updated = project.with_status(ProjectStatus.REVIEW)
        repo.save(updated)
        fetched = repo.get(project.id)
        assert fetched is not None
        assert fetched.status == ProjectStatus.REVIEW

    def test_list_all_returns_saved_projects(self, db_path: Path) -> None:
        repo = ProjectRepository(db_path=db_path)
        p1 = Project(name="P1")
        p2 = Project(name="P2")
        repo.save(p1)
        repo.save(p2)
        ids = [p.id for p in repo.list_all()]
        assert p1.id in ids
        assert p2.id in ids

    def test_delete_removes_project(self, db_path: Path) -> None:
        repo = ProjectRepository(db_path=db_path)
        project = Project(name="Delete Me")
        repo.save(project)
        repo.delete(project.id)
        assert repo.get(project.id) is None


# ── plan graph repository ─────────────────────────────────────────────────────

def _simple_graph() -> PlanGraph:
    graph = PlanGraph()
    graph.add_wall(Wall(
        axis=Segment2D(start=Point2D(x=0, y=0), end=Point2D(x=4000, y=0)),
        thickness_mm=120,
        wall_type=WallType.PARTITION,
    ))
    return graph


@pytest.fixture()
def graph_db(db_path: Path) -> tuple[Path, str]:
    """DB with a stub project row to satisfy FK constraints."""
    import sqlite3
    from datetime import datetime

    project_id = "proj-1"
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, status, created_at, updated_at) VALUES (?,?,?,?,?)",
        (project_id, "Test", "created", datetime.utcnow().isoformat(), datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    return db_path, project_id


class TestPlanGraphRepository:
    def test_save_and_get_round_trip(self, graph_db: tuple[Path, str]) -> None:
        db_path, project_id = graph_db
        repo = PlanGraphRepository(project_id=project_id, db_path=db_path)
        graph = _simple_graph()
        repo.save(graph)
        fetched = repo.get(graph.id)
        assert fetched is not None
        assert fetched.id == graph.id
        assert fetched.wall_count() == 1

    def test_room_survives_serialisation(self, graph_db: tuple[Path, str]) -> None:
        db_path, project_id = graph_db
        repo = PlanGraphRepository(project_id=project_id, db_path=db_path)
        graph = _simple_graph()
        room = Room(
            contour=[
                Point2D(x=0, y=0), Point2D(x=4000, y=0),
                Point2D(x=4000, y=3000), Point2D(x=0, y=3000),
            ],
            name="Living Room",
        )
        graph.add_room(room)
        repo.save(graph)
        fetched = repo.get(graph.id)
        assert fetched is not None
        assert len(fetched.rooms()) == 1
        assert fetched.rooms()[0].name == "Living Room"

    def test_delete_removes_graph(self, graph_db: tuple[Path, str]) -> None:
        db_path, project_id = graph_db
        repo = PlanGraphRepository(project_id=project_id, db_path=db_path)
        graph = _simple_graph()
        repo.save(graph)
        repo.delete(graph.id)
        assert repo.get(graph.id) is None
