from __future__ import annotations

import subprocess
import shutil
from typing import Optional
from agent.config import detect_os


class ToolError(RuntimeError):
    pass


def _which(cmd: str) -> Optional[str]:
    return shutil.which(cmd)


def open_app(app: str) -> str:
    """
    Ouvre une application de manière cross-platform.
    Sécurité: on ouvre via une commande connue (pas d'exécution arbitraire).
    """
    app_key = app.strip().lower()
    os_name = detect_os()

    # Mapping simple. Tu peux enrichir selon ta machine.
    # - Linux/mac: VS Code souvent via 'code'
    # - Windows: 'code' si installé dans PATH, sinon tu dois mettre le chemin
    commands = {
        "vscode": {
            "linux": ["code"],
            "mac": ["open", "-a", "Visual Studio Code"],
            "windows": ["cmd", "/c", "start", "", "code"],
        },
        "chrome": {
            "linux": ["google-chrome"],
            "mac": ["open", "-a", "Google Chrome"],
            "windows": ["cmd", "/c", "start", "", "chrome"],
        },
        "firefox": {
            "linux": ["firefox"],
            "mac": ["open", "-a", "Firefox"],
            "windows": ["cmd", "/c", "start", "", "firefox"],
        },
        "terminal": {
            "linux": ["x-terminal-emulator"],
            "mac": ["open", "-a", "Terminal"],
            "windows": ["cmd", "/c", "start", "", "cmd"],
        },
        "calculator": {
            "linux": ["gnome-calculator"],
            "mac": ["open", "-a", "Calculator"],
            "windows": ["cmd", "/c", "start", "", "calc"],
        },
    }

    if app_key not in commands:
        raise ToolError(f"Application inconnue/non supportée: {app_key}")

    if os_name not in commands[app_key]:
        raise ToolError(f"OS non supporté pour {app_key}: {os_name}")

    cmd = commands[app_key][os_name]

    # Vérif dispo sur Linux si commande directe
    if os_name == "linux" and len(cmd) == 1:
        if _which(cmd[0]) is None:
            raise ToolError(
                f"Commande '{cmd[0]}' introuvable. "
                f"Installe l'app ou ajoute-la au PATH, ou adapte le mapping."
            )

    try:
        # Popen: ne bloque pas
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        raise ToolError(f"Échec ouverture app '{app_key}' via {cmd}: {e}") from e

    return f"✅ Application ouverte: {app_key}"
