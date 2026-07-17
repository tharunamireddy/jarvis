import re

from memory.memory_manager import (
    load_profile,
    save_profile
)

FACT_PATTERNS = [
    (r"\bmy name is (?P<value>[^.!,]+)", "name"),
    (r"\bi am (?P<value>[^.!,]+) at (?P<company>[^.!,]+)", "role_company"),
    (r"\bi work at (?P<value>[^.!,]+)", "company"),
    (r"\bmy company is (?P<value>[^.!,]+)", "company"),
    (r"\bmy current project is (?P<value>[^.!,]+)", "current_project"),
    (r"\bmy goal is (?P<value>[^.!,]+)", "goal"),
    (r"\bremember that (?P<value>[^.!,]+)", "memory_note"),
]


def extract_fact(user_input):
    profile = load_profile()
    text = user_input.lower()

    for pattern, key in FACT_PATTERNS:
        match = re.search(pattern, text)
        if not match:
            continue

        if key == "role_company":
            profile["role"] = match.group("value").strip().title()
            profile["company"] = match.group("company").strip().title()
        elif key == "goal":
            goals = profile.setdefault("goals", [])
            goal = match.group("value").strip()
            if goal not in goals:
                goals.append(goal)
        elif key == "memory_note":
            notes = profile.setdefault("notes", [])
            note = match.group("value").strip()
            if note not in notes:
                notes.append(note)
        else:
            value = match.group("value").strip()
            profile[key] = _normalize_value(key, value)

        save_profile(profile)
        return True

    return False


def _normalize_value(key, value):
    if key in {"name", "company", "current_project"}:
        return value.title()

    return value
