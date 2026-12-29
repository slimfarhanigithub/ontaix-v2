"""Check the exact chat request and error behavior without a network connection."""

import json
from functools import partial
from typing import Literal

import httpx
import pytest

from ontaix_engine.native.chat_model import ChatModelError, OpenAICompatibleChatModel

_URL = "https://model.invalid/v1"


def _capture(monkeypatch: pytest.MonkeyPatch, status: int = 200) -> list[httpx.Request]:
    calls: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if status != 200:
            return httpx.Response(status, text="provider detail")
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok":true}'}}]})

    client = partial(httpx.Client, transport=httpx.MockTransport(respond), trust_env=False)
    monkeypatch.setattr(httpx, "Client", client)
    return calls


@pytest.mark.parametrize("options", [{}, {"reasoning_effort": None}])
def test_no_effort_keeps_the_original_wire_request(monkeypatch: pytest.MonkeyPatch, options: dict) -> None:
    calls = _capture(monkeypatch)
    model = OpenAICompatibleChatModel(_URL, "local", **options)
    assert model.complete_json("instructions", "question") == {"ok": True}
    (call,) = calls
    assert call.method == "POST" and str(call.url) == _URL + "/chat/completions"
    expected = {
        "model": "local",
        "messages": [
            {"role": "system", "content": "instructions"},
            {"role": "user", "content": "question"},
        ],
        "response_format": {"type": "json_object"},
        "max_completion_tokens": 16000,
    }
    assert call.content == httpx.Request("POST", call.url, json=expected).content


@pytest.mark.parametrize("effort", ["none", "low"])
def test_explicit_effort_preserves_the_token_limit(
    monkeypatch: pytest.MonkeyPatch, effort: Literal["none", "low"]
) -> None:
    calls = _capture(monkeypatch)
    model = OpenAICompatibleChatModel(_URL, "local", reasoning_effort=effort, max_completion_tokens=1200)
    assert model.complete_json("instructions", "question") == {"ok": True}
    (call,) = calls
    body = json.loads(call.content)
    assert body["reasoning_effort"] == effort
    assert body["max_completion_tokens"] == 1200


@pytest.mark.parametrize("effort", ["", "LOW", "low ", "medium", "high", True, False, 0, [], {}])
def test_invalid_effort_fails_before_client_creation(monkeypatch: pytest.MonkeyPatch, effort) -> None:
    def unexpected(*args, **kwargs):
        pytest.fail("Constructed a client for an invalid reasoning effort")

    monkeypatch.setattr(httpx, "Client", unexpected)
    with pytest.raises(ValueError, match="reasoning_effort"):
        OpenAICompatibleChatModel(_URL, "local", reasoning_effort=effort)


def test_rejected_effort_does_not_trigger_a_fallback_request(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _capture(monkeypatch, 400)
    model = OpenAICompatibleChatModel(_URL, "local", reasoning_effort="low")
    with pytest.raises(ChatModelError, match="^model answered 400$"):
        model.complete_json("instructions", "question")
    (call,) = calls
    assert json.loads(call.content)["reasoning_effort"] == "low"
