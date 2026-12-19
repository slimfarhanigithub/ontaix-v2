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
            raise ChatModelError(f"model answered {response.status_code}")
        try:
            payload = response.json()
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ChatModelError("invalid completion envelope") from error
        choices = payload.get("choices") if isinstance(payload, dict) else None
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise ChatModelError("no usable completion choice")
        message = choices[0].get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise ChatModelError("no text in the completion")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as error:
            raise ChatModelError("answer is not JSON") from error
        if not isinstance(parsed, dict):
            raise ChatModelError("answer is not a JSON object")
        return parsed
