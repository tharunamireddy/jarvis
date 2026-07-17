from __future__ import annotations

import webbrowser


def open_url(url: str) -> bool:
    """Open a URL in the default browser."""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return webbrowser.open(url)
