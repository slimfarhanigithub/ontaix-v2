"""The language model of the native engine: one JSON answer per call, on an OpenAI-compatible endpoint."""

from __future__ import annotations

import json
from typing import Any, Protocol

import httpx


class ChatModel(Protocol):
    """A model that answers with one JSON object."""

    def complete_json(self, system: str, user: str) -> dict[str, Any]: ...


class ChatModelError(RuntimeError):
    """The model did not answer with a JSON object."""


class OpenAICompatibleChatModel:
    """Chat completions with ``response_format`` JSON object, on any OpenAI-compatible endpoint."""

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        headers: dict[str, str] | None = None,
        timeout_s: float = 300.0,
        max_completion_tokens: int = 16000,
    ) -> None:
        self._client = httpx.Client(base_url=base_url.rstrip("/"), headers=headers or {}, timeout=timeout_s)
        self._model = model
        self._max_tokens = max_completion_tokens

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        response = self._client.post(
            "/chat/completions",
            json={
                "model": self._model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "response_format": {"type": "json_object"},
                "max_completion_tokens": self._max_tokens,
            },
        )
        if response.status_code != 200:
            raise ChatModelError(f"model answered {response.status_code}: {response.text[:300]}")
        content = response.json()["choices"][0]["message"].get("content") or ""
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as error:
            raise ChatModelError(f"answer is not JSON: {content[:200]}") from error
        if not isinstance(parsed, dict):
            raise ChatModelError("answer is not a JSON object")
        return parsed
