from __future__ import annotations

from typing import Dict, Any
import difflib
from agent.tools.open_app import open_app, ToolError


class ActionNotAllowed(RuntimeError):
    pass


class ActionRouter:
    def __init__(self, allowed_apps: tuple[str, ...]) -> None:
        self.allowed_apps = tuple(a.lower() for a in allowed_apps)

        self._handlers = {
            "open_app": self._handle_open_app,
        }

    def _suggest_apps(self, app: str) -> list[str]:
        """
        Retourne une petite liste d'apps autorisées "proches" (fuzzy match),
        utile quand l'utilisateur se trompe dans le nom.
        """
        app = (app or "").strip().lower()
        if not app:
            return []
        return difflib.get_close_matches(app, list(self.allowed_apps), n=3, cutoff=0.6)

    def run(self, name: str, args: Dict[str, Any]) -> str:
        handler = self._handlers.get(name)
        if not handler:
            raise ActionNotAllowed(f"Action non supportée: {name}")
        return handler(args)

    def _handle_open_app(self, args: Dict[str, Any]) -> str:
        app = (args.get("app") or "").strip().lower()
        if not app:
            raise ActionNotAllowed("Paramètre requis manquant: args.app")

        if app not in self.allowed_apps:
            suggestions = self._suggest_apps(app)
            if suggestions:
                raise ActionNotAllowed(
                    "Je ne trouve pas l'application demandée parmi les applications autorisées. "
                    f"Vous vouliez dire: {', '.join(suggestions)} ? "
                    f"(Applications autorisées: {', '.join(self.allowed_apps)})"
                )
            raise ActionNotAllowed(
                "Je ne trouve aucune application similaire parmi les applications autorisées. "
                f"(Demandé: {app} ; autorisées: {', '.join(self.allowed_apps)})"
            )

        try:
            return open_app(app)
        except ToolError as e:
            return f"❌ Impossible d'ouvrir {app}: {e}"
