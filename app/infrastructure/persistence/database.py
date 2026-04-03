"""SQLite connection management and migration runner."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Generator

_MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def get_db_path() -> Path:
    """Return the database path from env or default."""
    import os

    db_path = os.environ.get("PROJECT_DB_PATH", "./data/projects.db")
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_connection(
    db_path: Path | None = None,
) -> Generator[sqlite3.Connection, None, None]:
    """Context manager providing a configured SQLite connection.

    Enables WAL mode and foreign key enforcement. Commits on exit,
    rolls back on exception.

    Args:
        db_path: Path to the SQLite file. Defaults to get_db_path().
                 Pass ":memory:" for in-memory databases.

    Yields:
        A sqlite3.Connection with row_factory set to sqlite3.Row.
    """
    resolved = db_path or get_db_path()
    path_str = str(resolved) if resolved != Path(":memory:") else ":memory:"

    conn = sqlite3.connect(path_str)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def run_migrations(db_path: Path | None = None) -> None:
    """Apply all pending SQL migration files in order.

    Migration files must be named NNN_description.sql where NNN is an
    integer version number. Already-applied migrations are skipped.

    Args:
        db_path: Path to the database. Defaults to get_db_path().
    """
    with get_connection(db_path) as conn:
        # Bootstrap: ensure the migrations table exists
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version    INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

        applied = {
            row["version"]
            for row in conn.execute("SELECT version FROM schema_migrations")
        }

        migration_files = sorted(_MIGRATIONS_DIR.glob("*.sql"))
        for migration_path in migration_files:
            version = int(migration_path.stem.split("_")[0])
            if version in applied:
                continue

            sql = migration_path.read_text(encoding="utf-8")
            conn.executescript(sql)
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, datetime.utcnow().isoformat()),
            )
            conn.commit()
