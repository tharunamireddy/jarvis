from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
PROJECTS_DIR = ROOT_DIR / "data" / "projects"


def project_dir(project: str) -> Path:
    safe_name = re.sub(r"[^a-zA-Z0-9_.-]+", "_", project.strip()).strip("_") or "default"
    path = PROJECTS_DIR / safe_name
    path.mkdir(parents=True, exist_ok=True)
    return path


def add_project_note(project: str, note_type: str, summary: str, details: dict[str, Any] | None = None) -> Path:
    path = project_dir(project) / "events.json"
    events = _read_events(path)
    events.append(
        {
            "type": note_type,
            "summary": summary,
            "details": details or {},
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
    )
    path.write_text(json.dumps(events[-500:], indent=2), encoding="utf-8")
    return path


def project_context(project: str, limit: int = 6) -> str:
    path = project_dir(project) / "events.json"
    events = _read_events(path)[-limit:]
    if not events:
        return "No project file memory yet."

    return "\n".join(f"- [{event['type']}] {event['summary']}" for event in events)


def _read_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
