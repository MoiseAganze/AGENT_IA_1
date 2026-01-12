# AgentIA1 — Algorithme & points importants du code

Ce document explique **le flux d’exécution**, les **couches de validation/sécurité**, et les points clés pour maintenir/étendre le projet.

## Objectif technique

Donner au LLM la possibilité de:
- répondre en **texte**
- ou renvoyer un **JSON strict** décrivant une action à exécuter

…tout en empêchant les comportements dangereux:
- exécution arbitraire de commandes
- ouverture d’apps non autorisées
- substitution “au hasard” d’une app autorisée différente de ce que l’utilisateur a demandé

## Vue d’ensemble du pipeline (main)

Le flux dans `main.py` est:

1. **Construire le message agent**
   - `SYSTEM_INSTRUCTIONS` définit le format d’action attendu et la liste d’apps autorisées.
   - `build_agent_message(user_text)` injecte ces règles dans le message envoyé au LLM.

2. **Appeler l’API LLM**
   - `LLMClient.send()` envoie `{"message": ...}` à `Settings.llm_api_url`.
   - On récupère `ai_response` (texte brut).

3. **Tenter d’extraire une action**
   - `extract_action(ai_response)` (dans `agent/action_schema.py`) parse la réponse:
     - parse JSON strict, sinon tentative d’extraction naïve du premier `{...}`
     - validation minimale: `type == "action"`, `name` string non vide, `args` dict
   - Si extraction impossible → **mode texte**: affichage de la réponse (avec une petite UX pour “unwrap” certains JSON texte).

4. **Vérification de cohérence (spécifique à open_app)**
   - Avant d’exécuter `open_app`, `main.py` appelle `_is_open_app_consistent(user_text, requested_app)`.
   - But: empêcher le modèle de choisir une app autorisée *différente* de la demande.
   - Deux cas autorisés:
     - l’utilisateur a mentionné explicitement l’app (ou un alias)
     - l’utilisateur exprime une intention générique compatible (ex: “éditeur de code” → `vscode`)

5. **Routeur d’actions**
   - `ActionRouter.run(name, args)` valide que l’action existe et dispatch vers un handler.
   - Pour `open_app`, il vérifie aussi que `args.app` ∈ `Settings.allowed_apps`.
   - En cas d’app hors liste, le routeur peut proposer un “fuzzy match” via `difflib.get_close_matches`.

6. **Exécution de l’outil**
   - `agent/tools/open_app.py` contient un mapping *app → OS → commande*.
   - Exécution via `subprocess.Popen` (non bloquant), stdout/stderr redirigés vers `/dev/null`.
   - Sur Linux, si la commande est un binaire simple (ex: `firefox`), on vérifie sa présence via `shutil.which`.

## Format d’action (contrat)

Une action valide attendue ressemble à:

```json
{
  "type": "action",
  "name": "open_app",
  "args": {"app": "vscode"}
}
```

Tout ce qui ne respecte pas ce schéma est traité comme **texte** (et donc non exécuté).

## Points de sécurité (les “garde-fous”)

- **Allowlist d’apps** (dans `Settings.allowed_apps`):
  - Même si le LLM invente une app, l’exécution est refusée.

- **Cohérence user ↔ action** (dans `main.py`):
  - Même si l’app est autorisée, l’action est refusée si l’utilisateur ne l’a pas explicitement demandée (ou intention générique compatible).

- **Pas d’exécution arbitraire**
  - `open_app()` ne construit pas une commande libre à partir d’un texte utilisateur.
  - Les commandes sont un mapping statique contrôlé par le code.

## Points importants / pièges courants

- **Qualité de l’API LLM**
  - Si l’API ne renvoie pas `ai_response`, ou renvoie un format différent, il faudra adapter `LLMClient` / `main.py`.

- **Extraction JSON naïve**
  - `extract_action()` tente de récupérer le premier objet `{...}` si du texte est présent autour.
  - Ça aide l’UX, mais ce n’est pas un parser JSON “robuste” multi-objets: garder ça en tête si tu enrichis les formats.

- **Mapping Linux**
  - `google-chrome`, `x-terminal-emulator`, `gnome-calculator` peuvent ne pas exister selon la distro.
  - Il faut adapter `agent/tools/open_app.py` à ton environnement.

## Comment ajouter une nouvelle action

1. **Définir le contrat côté LLM**
   - Mettre à jour `SYSTEM_INSTRUCTIONS` pour documenter la nouvelle action et ses args.

2. **Ajouter le handler dans `ActionRouter`**
   - Ajouter une entrée dans `self._handlers` et implémenter une méthode `_handle_<action>()`.

3. **Implémenter l’outil dans `agent/tools/`**
   - Créer une fonction (avec ses exceptions) et l’appeler depuis le handler.

4. **Ajouter des garde-fous**
   - Reproduire le pattern de `open_app` si la nouvelle action a un risque (allowlist, validations fortes, cohérence).

