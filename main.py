from __future__ import annotations

import json
import sys
from agent.config import Settings
from agent.llm_client import LLMClient
from agent.action_schema import extract_action
from agent.action_router import ActionRouter, ActionNotAllowed


SYSTEM_INSTRUCTIONS = """
Tu es un agent IA local. Tu dois choisir entre:
1) Répondre normalement (texte).
2) Déclencher une action.

SI la requête demande une action sur l'ordinateur (ouvrir une application, lancer un outil),
réponds UNIQUEMENT avec un JSON STRICT, sans texte autour, format:

{
  "type": "action",
  "name": "open_app",
  "args": {"app": "vscode"}
}

Apps autorisées (exemples): vscode, chrome, firefox, terminal, calculator

Règles importantes:
- Tu n'as le droit d'utiliser "open_app" QUE si l'utilisateur demande explicitement l'une des apps autorisées.
- Ne devine pas et ne remplace pas l'app demandée par une autre app autorisée "au hasard".
- Si l'app demandée n'est pas dans la liste autorisée, réponds en TEXTE (pas une action) en indiquant que tu ne trouves aucune application autorisée correspondante et en listant les apps autorisées.

Sinon, réponds en texte normal.
""".strip()


def build_agent_message(user_text: str) -> str:
    # On injecte les règles dans le message envoyé à TON API IA
    return f"{SYSTEM_INSTRUCTIONS}\n\nUtilisateur: {user_text}"

def _normalize(s: str) -> str:
    return " ".join((s or "").lower().strip().split())

def _unwrap_text_response(ai_response: str) -> str:
    """
    Certains serveurs/LLM renvoient un JSON de type:
      {"type":"text","content":"..."}
    Pour l'UX, on affiche uniquement content.
    """
    if not ai_response or not isinstance(ai_response, str):
        return ai_response
    text = ai_response.strip()
    if not (text.startswith("{") and text.endswith("}")):
        return ai_response
    try:
        obj = json.loads(text)
    except Exception:
        return ai_response
    if isinstance(obj, dict) and obj.get("type") in {"text", "message"}:
        content = obj.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
    return ai_response


def _detect_intents(user_text: str) -> set[str]:
    """
    Détecte des intentions "génériques" pour laisser une liberté contrôlée à l'IA.
    Ex: "un éditeur de code" => vscode ; "un navigateur" => chrome/firefox.
    """
    text = _normalize(user_text)
    intents: set[str] = set()
    if not text:
        return intents

    # Intents: code_editor, browser, terminal, calculator
    code_editor_kw = [
        "éditeur de code",
        "editeur de code",
        "ide",
        "environnement de développement",
        "environnement de developpement",
        "visual studio code",
        "vs code",
        "vscode",
        "code editor",
    ]
    browser_kw = [
        "navigateur",
        "internet",
        "web",
        "site",
        "ouvrir un site",
        "browser",
    ]
    terminal_kw = ["terminal", "console", "shell", "invite de commande", "cmd"]
    calculator_kw = ["calculatrice", "calculator", "calc"]

    if any(k in text for k in code_editor_kw):
        intents.add("code_editor")
    if any(k in text for k in browser_kw):
        intents.add("browser")
    if any(k in text for k in terminal_kw):
        intents.add("terminal")
    if any(k in text for k in calculator_kw):
        intents.add("calculator")

    return intents


def _app_intent(app: str) -> str | None:
    app = _normalize(app)
    mapping = {
        "vscode": "code_editor",
        "chrome": "browser",
        "firefox": "browser",
        "terminal": "terminal",
        "calculator": "calculator",
    }
    return mapping.get(app)


def _is_open_app_consistent(user_text: str, app: str) -> bool:
    """
    Empêche le LLM de "deviner" une app autorisée différente de la demande.
    On autorise l'action si:
    - l'utilisateur mentionne clairement l'app (ou un alias), OU
    - l'utilisateur exprime une intention générique compatible (ex: "éditeur de code" -> vscode).
    """
    text = _normalize(user_text)
    app = _normalize(app)
    if not text or not app:
        return False

    aliases = {
        "vscode": ["vscode", "vs code", "visual studio code"],
        "chrome": ["chrome", "google chrome"],
        "firefox": ["firefox", "mozilla firefox", "mozilla"],
        "terminal": ["terminal", "console", "shell", "cmd"],
        "calculator": ["calculator", "calculatrice", "calc"],
    }

    for token in aliases.get(app, [app]):
        if token and token in text:
            return True

    # Liberté contrôlée: autoriser si l'intention détectée correspond à l'app proposée.
    intents = _detect_intents(text)
    intent = _app_intent(app)
    if intent and intent in intents:
        return True
    return False


def main() -> int:
    settings = Settings()
    client = LLMClient(settings.llm_api_url, timeout_seconds=settings.timeout_seconds)
    router = ActionRouter(settings.allowed_apps)

    if len(sys.argv) < 2:
        print("Usage: python main.py \"Ouvre VS Code\"")
        return 2

    user_text = " ".join(sys.argv[1:]).strip()
    if not user_text:
        print("❌ Message vide.")
        return 2

    # 1) Appel à ton API IA
    payload = client.send(build_agent_message(user_text))
    ai_response = payload.get("ai_response", "")

    # 2) Tentative d'action
    action = extract_action(ai_response)
    if action is None:
        # Réponse texte normale
        print(_unwrap_text_response(ai_response))
        return 0

    # 3) Exécution action
    try:
        if action.name == "open_app":
            requested_app = (action.args.get("app") or "").strip()
            if not _is_open_app_consistent(user_text, requested_app):
                print(
                    "❌ Je ne trouve aucune application autorisée correspondant à ta demande. "
                    f"(Applications autorisées: {', '.join(settings.allowed_apps)})"
                )
                print(f"(Réponse IA brute: {ai_response})")
                return 1

        result = router.run(action.name, action.args)
        print(result)
        return 0
    except ActionNotAllowed as e:
        print(f"❌ Action refusée: {e}")
        print(f"(Réponse IA brute: {ai_response})")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
