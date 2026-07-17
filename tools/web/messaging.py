from __future__ import annotations


def send_message(platform: str, recipient: str, message: str) -> None:
    """Placeholder for platform-specific messaging adapters."""
    raise RuntimeError(
        f"Messaging is not connected yet for {platform}. "
        "Add a platform adapter and require confirmation before sending."
    )
