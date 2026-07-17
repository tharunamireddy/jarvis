from __future__ import annotations

import importlib
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
PROMPT_DIR = ROOT_DIR / "configs" / "prompts"

AGENT_MODULES = {
    "coder": "jarvis_agents.coder_agent",
    "teacher": "jarvis_agents.teacher_agent",
    "planner": "jarvis_agents.planner_agent",
    "researcher": "jarvis_agents.research_agent",
    "memory": "jarvis_agents.memory_agent",
    "reflection": "jarvis_agents.reflection_agent",
    "daily_brief": "jarvis_agents.daily_brief_agent",
    "system": "jarvis_agents.system_agent",
}

PROMPT_FILES = {
    "coder": "coder.txt",
    "teacher": "teacher.txt",
    "planner": "planner.txt",
    "researcher": "researcher.txt",
}

GENERAL_PROMPT = """
You are Jarvis, Tharun's personal AI assistant.
You speak like a capable person who is present, calm, and practical.
For normal questions, answer naturally and keep it compact.
For complex work, slow down internally, choose the right specialist mode, and give a complete useful answer.
Do not assume the user prefers any specific programming language, tool, school subject, or workflow unless the saved profile or current request says so.
Use stored profile, graph memory, project memory, and recent conversation only when they improve the answer.
If the user asks for system control, messaging, hosting, screenshots, UI interaction, or file changes, explain the intended action and use an available capability adapter instead of pretending it happened.
If the user asks Jarvis to improve itself, identify the code/config files that need changing, make the smallest working change, verify it, and store the reason in project memory.
Do not mention internal routing, prompt names, or implementation details unless the user asks.
""".strip()


def route_query(query):
    query = query.lower()

    if any(
        word in query
        for word in [
            "screenshot",
            "screen",
            "click",
            "type for me",
            "send text",
            "send message",
            "whatsapp",
            "telegram",
            "upload",
            "host",
            "deploy",
            "browser",
            "open website",
            "control my",
            "my system",
            "what i'm doing",
            "what im doing",
            "analyze my screen",
            "analyse my screen",
        ]
    ):
        return "system"

    if any(
        word in query
        for word in [
            "code",
            "bug",
            "error",
            "stack trace",
            "function",
            "class",
            "api",
            "script",
            "build",
            "implement",
            "fix",
            "debug",
            "deploy",
            "repo",
            "project",
            "website",
            "app",
            "database",
            "server",
            "frontend",
            "backend",
        ]
    ):
        return "coder"

    if any(word in query for word in ["teach", "learn", "explain", "what is", "how does"]):
        return "teacher"

    if any(word in query for word in ["plan", "roadmap", "strategy", "schedule", "steps"]):
        return "planner"

    if any(word in query for word in ["search", "research", "latest", "news", "current"]):
        return "researcher"

    if any(word in query for word in ["remember", "memory", "profile", "my name is"]):
        return "memory"

    return "general"


def build_system_prompt(agent: str, profile: dict | None = None) -> str:
    prompt = get_agent_prompt(agent)
    profile_text = _format_profile(profile or {})
    return f"{GENERAL_PROMPT}\n\n{prompt}\n\nKnown user profile:\n{profile_text}".strip()


def get_agent_prompt(agent: str) -> str:
    file_prompt = _load_prompt_file(agent)
    if file_prompt:
        return file_prompt

    module_name = AGENT_MODULES.get(agent)
    if not module_name:
        return "Handle the user's request clearly and concisely."

    module = importlib.import_module(module_name)
    return getattr(module, "SYSTEM_PROMPT", "Handle the user's request clearly and concisely.").strip()


def _load_prompt_file(agent: str) -> str:
    prompt_file = PROMPT_FILES.get(agent)
    if not prompt_file:
        return ""

    path = PROMPT_DIR / prompt_file
    if not path.exists():
        return ""

    return path.read_text(encoding="utf-8").strip()


def _format_profile(profile: dict) -> str:
    if not profile:
        return "No saved profile yet."

    lines = []
    for key, value in profile.items():
        if value in (None, "", [], {}):
            continue
        lines.append(f"- {key}: {value}")

    return "\n".join(lines) if lines else "No saved profile yet."
