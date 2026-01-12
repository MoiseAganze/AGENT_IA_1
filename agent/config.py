from __future__ import annotations

from dataclasses import dataclass
import platform


@dataclass(frozen=True)
class Settings:
    llm_api_url: str = "http://localhost:8000/message"
    timeout_seconds: int = 60

    # Sécurité: seules ces apps sont autorisées
    allowed_apps: tuple[str, ...] = (
        "vscode",
        "chrome",
        "firefox",
        "terminal",
        "calculator",
    )


def detect_os() -> str:
    """
    Returns: 'windows' | 'mac' | 'linux' | 'other'
    """
    p = platform.system().lower()
    if "windows" in p:
        return "windows"
    if "darwin" in p or "mac" in p:
        return "mac"
    if "linux" in p:
        return "linux"
    return "other"
