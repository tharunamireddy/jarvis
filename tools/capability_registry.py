from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Capability:
    name: str
    status: str
    confirmation: str
    description: str


CAPABILITIES = [
    Capability(
        "filesystem",
        "available",
        "required for writes/deletes outside safe project edits",
        "Read project files, create files, and edit code through approved adapters.",
    ),
    Capability(
        "terminal",
        "available",
        "required for installs, network commands, destructive commands, and long-running services",
        "Run project commands, tests, scripts, and local servers.",
    ),
    Capability(
        "voice",
        "partial",
        "not required for normal chat",
        "Speech output/input hooks exist; live microphone capture needs a recorder adapter.",
    ),
    Capability(
        "screenshot",
        "adapter",
        "required before capturing the screen",
        "Capture the current screen when an OS screenshot adapter is available.",
    ),
    Capability(
        "ui_control",
        "adapter",
        "always required",
        "Click, type, and inspect UI through a safe automation adapter.",
    ),
    Capability(
        "browser",
        "adapter",
        "required for external websites or accounts",
        "Open pages, browse, inspect, and gather current information.",
    ),
    Capability(
        "messaging",
        "adapter",
        "always required",
        "Send texts or messages through connected platform-specific adapters.",
    ),
    Capability(
        "deployment",
        "adapter",
        "required before uploading or hosting code",
        "Deploy or host code through connected providers such as GitHub, Vercel, or cloud CLIs.",
    ),
]


def capability_context() -> str:
    lines = []
    for capability in CAPABILITIES:
        lines.append(
            f"- {capability.name}: {capability.status}; confirmation: "
            f"{capability.confirmation}; {capability.description}"
        )
    return "\n".join(lines)
