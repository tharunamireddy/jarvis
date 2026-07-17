from __future__ import annotations

from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SCREENSHOT_DIR = ROOT_DIR / "data" / "screenshots"


def capture_screenshot(output_path: str | Path | None = None) -> Path:
    """Capture a screenshot when Pillow ImageGrab is available."""
    try:
        from PIL import ImageGrab
    except ImportError as exc:
        raise RuntimeError("Install pillow to enable screenshot capture.") from exc

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = SCREENSHOT_DIR / f"screenshot_{timestamp}.png"

    image = ImageGrab.grab()
    image.save(output_path)
    return Path(output_path)
