from __future__ import annotations

import requests
from typing import Any, Dict


class LLMClientError(RuntimeError):
    pass


class LLMClient:
    """
    Client HTTP pour parler à TON API IA:
      POST /message
      body: {"message": "..."}
      response: {"status":"ok","user_message": "...", "ai_response":"..."}
    """

    def __init__(self, api_url: str, timeout_seconds: int = 60) -> None:
        self.api_url = api_url
        self.timeout_seconds = timeout_seconds

    def send(self, message: str) -> Dict[str, Any]:
        try:
            r = requests.post(
                self.api_url,
                json={"message": message},
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as e:
            raise LLMClientError(f"Erreur réseau vers LLM API: {e}") from e

        if r.status_code != 200:
            raise LLMClientError(f"LLM API HTTP {r.status_code}: {r.text}")

        try:
            data = r.json()
        except ValueError as e:
            raise LLMClientError(f"Réponse non-JSON de LLM API: {r.text}") from e

        if not isinstance(data, dict):
            raise LLMClientError(f"Réponse invalide (pas un objet): {data}")

        return data
