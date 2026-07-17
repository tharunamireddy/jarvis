import json
import os
from datetime import datetime
from pathlib import Path

from memory.graph_store import add_project_event, graph_context, init_graph, link_nodes, upsert_node
from memory.project_store import add_project_note, project_context

BASE_DIR = Path(__file__).resolve().parent
MEMORY_FILE = BASE_DIR / "user_memory.json"
PROFILE_FILE = BASE_DIR / "profile.json"
MAX_SAVED_MEMORIES = int(os.getenv("JARVIS_SAVED_MEMORY_LIMIT", "200"))


def load_memory():
    return _read_json(MEMORY_FILE, [])


def initialize_memory():
    init_graph()
    _sync_profile_to_graph(load_profile())


def save_memory(memory):
    _write_json(MEMORY_FILE, memory[-MAX_SAVED_MEMORIES:])


def add_memory(item):
    item = dict(item)
    item.setdefault("created_at", datetime.now().isoformat(timespec="seconds"))

    memories = load_memory()
    memories.append(item)
    save_memory(memories)

    project = item.get("project") or load_profile().get("current_project")
    if project:
        add_project_event(
            str(project),
            "conversation",
            str(item.get("question", ""))[:240],
            {
                "agent": item.get("agent", "general"),
                "response_preview": str(item.get("response", ""))[:500],
            },
        )
        add_project_note(
            str(project),
            "conversation",
            str(item.get("question", ""))[:240],
            {
                "agent": item.get("agent", "general"),
                "response_preview": str(item.get("response", ""))[:500],
            },
        )


def get_recent_memories(limit=3):
    memories = load_memory()
    return memories[-limit:]


def format_recent_memories(limit=3, max_chars=1600):
    recent_memories = get_recent_memories(limit)
    if not recent_memories:
        return "No recent conversation history."

    blocks = []
    for memory in recent_memories:
        question = str(memory.get("question", "")).strip()
        response = str(memory.get("response", "")).strip()
        agent = str(memory.get("agent", "general")).strip()
        blocks.append(f"[{agent}]\nUser: {question}\nJarvis: {response}")

    context = "\n\n".join(blocks)
    if len(context) > max_chars:
        return context[-max_chars:]
    return context


def format_graph_memories(project=None, limit=8):
    return graph_context(project=project, limit=limit)


def format_project_memories(project=None, limit=6):
    if not project:
        return "No active project memory."
    return project_context(str(project), limit=limit)


def load_profile():
    return _read_json(PROFILE_FILE, {})


def save_profile(profile):
    _write_json(PROFILE_FILE, profile)
    _sync_profile_to_graph(profile)


def _read_json(path, default):
    path = Path(path)
    if not path.exists():
        return default

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return default


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def _sync_profile_to_graph(profile):
    user_name = str(profile.get("name") or "user")
    upsert_node(user_name, "user", {"profile": profile})

    current_project = profile.get("current_project")
    if current_project:
        link_nodes(user_name, "works_on", str(current_project), source_kind="user", target_kind="project")

    company = profile.get("company")
    if company:
        link_nodes(user_name, "associated_with", str(company), source_kind="user", target_kind="organization")

    for goal in profile.get("goals", []):
        link_nodes(user_name, "has_goal", str(goal), source_kind="user", target_kind="goal")
