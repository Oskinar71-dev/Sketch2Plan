-- Initial database schema for Sketch2Plan AI
-- Migration 001

CREATE TABLE IF NOT EXISTS schema_migrations (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'created',
    source_image_id TEXT,
    plan_graph_id   TEXT,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source_images (
    id               TEXT PRIMARY KEY,
    original_path    TEXT NOT NULL,
    normalised_path  TEXT,
    width_px         INTEGER NOT NULL DEFAULT 0,
    height_px        INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS plan_graphs (
    id          TEXT PRIMARY KEY,
    project_id  TEXT NOT NULL,
    data_json   TEXT NOT NULL,   -- PlanGraph serialised to JSON
    created_at  TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id)
);

CREATE INDEX IF NOT EXISTS idx_plan_graphs_project
    ON plan_graphs(project_id);

CREATE TABLE IF NOT EXISTS audit_events (
    id          TEXT PRIMARY KEY,
    project_id  TEXT NOT NULL,
    event_type  TEXT NOT NULL,
    payload     TEXT,            -- JSON payload
    occurred_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_project
    ON audit_events(project_id);
