from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
GRAPH_DB = DATA_DIR / "jarvis_graph.db"


def init_graph(db_path: str | Path = GRAPH_DB) -> Path:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS nodes(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT NOT NULL,
                kind TEXT NOT NULL,
                properties TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(label, kind)
            );

            CREATE TABLE IF NOT EXISTS edges(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL,
                relation TEXT NOT NULL,
                target_id INTEGER NOT NULL,
                properties TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                UNIQUE(source_id, relation, target_id),
                FOREIGN KEY(source_id) REFERENCES nodes(id),
                FOREIGN KEY(target_id) REFERENCES nodes(id)
            );

            CREATE TABLE IF NOT EXISTS project_events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project TEXT NOT NULL,
                event_type TEXT NOT NULL,
                summary TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_nodes_kind ON nodes(kind);
            CREATE INDEX IF NOT EXISTS idx_edges_relation ON edges(relation);
            CREATE INDEX IF NOT EXISTS idx_project_events_project ON project_events(project);
            """
        )

    return db_path


def upsert_node(
    label: str,
    kind: str,
    properties: dict[str, Any] | None = None,
    *,
    db_path: str | Path = GRAPH_DB,
) -> int:
    init_graph(db_path)
    now = _now()
    payload = _json(properties or {})

    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO nodes(label, kind, properties, created_at, updated_at)
            VALUES(?, ?, ?, ?, ?)
            ON CONFLICT(label, kind)
            DO UPDATE SET properties = excluded.properties, updated_at = excluded.updated_at
            """,
            (label, kind, payload, now, now),
        )
        row = conn.execute(
            "SELECT id FROM nodes WHERE label = ? AND kind = ?",
            (label, kind),
        ).fetchone()

    return int(row["id"])


def link_nodes(
    source_label: str,
    relation: str,
    target_label: str,
    *,
    source_kind: str = "entity",
    target_kind: str = "entity",
    properties: dict[str, Any] | None = None,
    db_path: str | Path = GRAPH_DB,
) -> int:
    source_id = upsert_node(source_label, source_kind, db_path=db_path)
    target_id = upsert_node(target_label, target_kind, db_path=db_path)
    now = _now()

    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO edges(source_id, relation, target_id, properties, created_at)
            VALUES(?, ?, ?, ?, ?)
            """,
            (source_id, relation, target_id, _json(properties or {}), now),
        )
        row = conn.execute(
            """
            SELECT id FROM edges
            WHERE source_id = ? AND relation = ? AND target_id = ?
            """,
            (source_id, relation, target_id),
        ).fetchone()

    return int(row["id"])


def add_project_event(
    project: str,
    event_type: str,
    summary: str,
    details: dict[str, Any] | None = None,
    *,
    db_path: str | Path = GRAPH_DB,
) -> int:
    init_graph(db_path)
    now = _now()

    with _connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO project_events(project, event_type, summary, details, created_at)
            VALUES(?, ?, ?, ?, ?)
            """,
            (project, event_type, summary, _json(details or {}), now),
        )

    return int(cursor.lastrowid)


def graph_context(
    *,
    project: str | None = None,
    limit: int = 8,
    db_path: str | Path = GRAPH_DB,
) -> str:
    init_graph(db_path)
    lines: list[str] = []

    with _connect(db_path) as conn:
        edges = conn.execute(
            """
            SELECT s.label AS source, e.relation, t.label AS target
            FROM edges e
            JOIN nodes s ON s.id = e.source_id
            JOIN nodes t ON t.id = e.target_id
            ORDER BY e.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        for edge in edges:
            lines.append(f"- {edge['source']} --{edge['relation']}--> {edge['target']}")

        if project:
            events = conn.execute(
                """
                SELECT event_type, summary, created_at
                FROM project_events
                WHERE project = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (project, limit),
            ).fetchall()
            for event in events:
                lines.append(f"- [{event['event_type']}] {event['summary']} ({event['created_at']})")

    return "\n".join(lines) if lines else "No graph/project memory yet."


def _connect(db_path: str | Path):
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def _json(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")
