# AgentIA1

Petit agent CLI en Python qui **appelle une API LLM locale**, puis choisit entre:

- **répondre en texte**
- **déclencher une action** (actuellement: ouvrir une application) via une réponse JSON stricte.

Le projet met l’accent sur la **sécurité**: seules certaines apps sont autorisées et l’agent empêche le modèle de “deviner” une app différente de la demande.

## Fonctionnalités

- **Mode texte**: affiche la réponse du LLM.
- **Mode action**: si le LLM renvoie un JSON d’action valide, l’agent exécute l’action via un routeur.
- **Action disponible**: `open_app` (ouverture d’une app autorisée).
- **Cross-platform**: mapping de commandes pour Linux / macOS / Windows (à adapter selon ton poste).

## Structure du projet

- `main.py`: point d’entrée CLI (appelle le LLM, tente d’extraire une action, exécute via le routeur).
- `agent/llm_client.py`: client HTTP vers ton API LLM.
- `agent/action_schema.py`: extraction/validation minimale du JSON d’action renvoyé par le LLM.
- `agent/action_router.py`: contrôle d’autorisation + dispatch vers les outils.
- `agent/tools/open_app.py`: implémentation de l’action `open_app` (mapping commande → OS).
- `agent/config.py`: configuration (URL API, timeout, liste d’apps autorisées).

## Prérequis

- Python 3.10+ (recommandé)
- Une **API LLM** accessible (par défaut) sur `http://localhost:8000/message`
  - Contrat attendu:
    - **POST** `/message`
    - body JSON: `{"message": "..."}`
    - réponse JSON: `{"status":"ok", "user_message":"...", "ai_response":"..."}`

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Exécution

```bash
python main.py "Ouvre VS Code"
```

Si le LLM renvoie du texte, l’agent affiche le texte.
Si le LLM renvoie une action, l’agent exécute (ou refuse) l’action.

## Apps autorisées (sécurité)

Par défaut, la liste d’apps autorisées est dans `agent/config.py` (classe `Settings`):

- `vscode`
- `chrome`
- `firefox`
- `terminal`
- `calculator`

Si l’utilisateur demande une app hors liste, l’agent doit **répondre en texte** (pas d’action).

## Personnalisation (rapide)

- **Changer l’URL de l’API LLM**: modifier `Settings.llm_api_url` dans `agent/config.py`.
- **Adapter les commandes pour ouvrir les apps**: modifier le mapping dans `agent/tools/open_app.py`.
- **Ajouter une nouvelle app autorisée**:
  - ajouter l’app dans `Settings.allowed_apps`
  - ajouter le mapping de commande dans `open_app.py`

## Notes

- Ce dépôt n’inclut pas le serveur de l’API LLM: il faut le lancer séparément.
- Sur Linux, certaines commandes peuvent varier (`google-chrome`, `x-terminal-emulator`, `gnome-calculator`, etc.). Adapte le mapping si besoin.
