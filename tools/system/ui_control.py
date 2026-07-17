from __future__ import annotations


def click(x: int, y: int) -> None:
    """Click a screen coordinate when pyautogui is installed."""
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError("Install pyautogui to enable UI control.") from exc

    pyautogui.click(x, y)


def type_text(text: str) -> None:
    """Type text into the active window when pyautogui is installed."""
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError("Install pyautogui to enable UI control.") from exc

    pyautogui.write(text, interval=0.01)
