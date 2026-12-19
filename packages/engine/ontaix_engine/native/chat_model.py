"""The language model of the native engine: one JSON answer per call, on an OpenAI-compatible endpoint."""

from __future__ import annotations

from typing import Any, Protocol

import httpx

from ontaix_engine.provider_json import decode_response, failed_response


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
        try:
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
            payload = decode_response(response.content)
        except (httpx.HTTPError, ValueError):
            raise ChatModelError("completion unavailable") from None
        if not isinstance(payload, dict) or failed_response(payload):
            raise ChatModelError("invalid completion envelope")
        choices = payload.get("choices")
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise ChatModelError("expected one completion choice")
        choice = choices[0]
        message = choice.get("message")
        if (
            failed_response(choice)
            or choice.get("finish_reason", "stop") != "stop"
            or not isinstance(message, dict)
            or failed_response(message)
            or message.get("role", "assistant") != "assistant"
            or message.get("refusal") not in (None, "")
            or message.get("tool_calls") not in (None, [])
            or message.get("function_call") is not None
        ):
            raise ChatModelError("completion did not supply a final answer")
        content = message.get("content")
        if not isinstance(content, str):
            raise ChatModelError("no text in the completion")
        try:
            parsed = decode_response(content)
        except ValueError:
            raise ChatModelError("invalid JSON answer") from None
        if not isinstance(parsed, dict) or failed_response(parsed):
            raise ChatModelError("unusable answer object")
        return parsed
