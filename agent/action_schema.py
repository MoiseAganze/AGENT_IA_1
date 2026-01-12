from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional
import json


@dataclass(frozen=True)
class Action:
    """
    Format attendu quand l'IA veut déclencher une action.

    Exemple:
    {
      "type": "action",
      "name": "open_app",
      "args": {"app": "vscode"}
    }
    """
    name: str
    args: Dict[str, Any]


def extract_action(ai_response: str) -> Optional[Action]:
    """
    Essaie d'extraire une action depuis la réponse de l'IA.
    - On attend un JSON strict.
    - Si ce n'est pas un JSON ou pas le bon schéma, on retourne None.
    """
    if not ai_response or not isinstance(ai_response, str):
        return None

    text = ai_response.strip()

    # Astuce: certains modèles ajoutent du texte autour du JSON.
    # On tente d'abord un parse strict, puis on tente une extraction du premier {...}
    def try_parse(s: str) -> Optional[dict]:
        try:
            obj = json.loads(s)
            return obj if isinstance(obj, dict) else None
        except Exception:
            return None

    obj = try_parse(text)
    if obj is None:
        # extraction naïve du premier objet JSON
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            obj = try_parse(text[start : end + 1])

    if obj is None:
        return None

    # Validation schéma minimal
    if obj.get("type") != "action":
        return None

    name = obj.get("name")
    args = obj.get("args", {})

    if not isinstance(name, str) or not name:
        return None
    if not isinstance(args, dict):
        return None

    return Action(name=name, args=args)
