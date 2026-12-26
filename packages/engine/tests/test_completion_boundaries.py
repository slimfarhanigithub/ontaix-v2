"""Exercise completion handling through both native drafting and answerability, without a provider."""

import json

import httpx
import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModelError, OpenAICompatibleChatModel
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import GOOD_SQL, FakeSource, _source
from tests.test_validation import CATALOG

_SQL = json.dumps({"answerable": True, "sql": GOOD_SQL})
_GAP = json.dumps({"answerable": False, "missing": ["Payment"]})
_FUNCTION = {"name": "lookup", "arguments": "{}"}
_TOOLS = [{"id": "call-1", "type": "function", "function": _FUNCTION}]


def _choice(content: str | None, reason: str | None = "stop", **fields: object) -> dict[str, object]:
    choice: dict[str, object] = {"message": {"role": "assistant", "content": content, **fields}}
    if reason is not None:
        choice["finish_reason"] = reason
    return choice


def _engine(
    monkeypatch: pytest.MonkeyPatch, *choices: dict[str, object], max_attempts: int = 1
) -> tuple[NativeEngine, FakeSource, list[httpx.Request]]:
    calls: list[httpx.Request] = []

    def send(client: httpx.Client, request: httpx.Request, **kwargs: object) -> httpx.Response:
        assert request.url.path == "/chat/completions"
        choice = choices[len(calls)]
        calls.append(request)
        return httpx.Response(200, json={"choices": [choice]}, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    model = OpenAICompatibleChatModel("http://model", "local")
    source = _source()
    return NativeEngine(model, source, max_attempts=max_attempts), source, calls


def _assert_unusable(monkeypatch: pytest.MonkeyPatch, choice: dict[str, object]) -> None:
    engine, source, calls = _engine(monkeypatch, choice, choice)
    draft = engine.draft_query("How many deliveries were late?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    with pytest.raises((ChatModelError, EngineUnavailableError)):
        engine.check_answerable("Are there late payments?", CATALOG)
    assert not source.planned
    assert len(calls) == 2


@pytest.mark.parametrize("content", [_SQL, _GAP], ids=["sql", "gap"])
@pytest.mark.parametrize(
    ("reason", "fields"),
    [
        ("length", {}),
        ("content_filter", {}),
        ("tool_calls", {"tool_calls": _TOOLS}),
        ("function_call", {"function_call": _FUNCTION}),
        ("stop", {"tool_calls": _TOOLS}),
        ("stop", {"refusal": "Request declined"}),
    ],
    ids=["truncated", "filtered", "tools", "function", "tools-at-stop", "refused"],
)
def test_incomplete_or_refused_text_is_never_evidence(
    monkeypatch: pytest.MonkeyPatch, reason: str, fields: dict[str, object], content: str
) -> None:
    _assert_unusable(monkeypatch, _choice(content, reason, **fields))


@pytest.mark.parametrize(
    "content",
    [
        '{"answerable":false,' + _SQL[1:],
        '{"answerable":true,' + _GAP[1:],
        '{"sql":null,' + _SQL[1:],
        '{"missing":[],' + _GAP[1:],
    ],
    ids=["flag-to-yes", "flag-to-no", "sql", "missing"],
)
def test_duplicate_answer_keys_cannot_choose_a_verdict(monkeypatch: pytest.MonkeyPatch, content: str) -> None:
    _assert_unusable(monkeypatch, _choice(content))


@pytest.mark.parametrize(
    "denial",
    [_choice(None, refusal="Request declined"), _choice(None, "content_filter")],
    ids=["refusal", "filtered"],
)
def test_a_denial_cannot_be_retried_into_a_catalog_gap(
    monkeypatch: pytest.MonkeyPatch, denial: dict[str, object]
) -> None:
    engine, source, calls = _engine(monkeypatch, denial, _choice(_GAP), max_attempts=3)
    draft = engine.draft_query("Are there late payments?", CATALOG)
    assert len(calls) == 1 and not source.planned
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert draft.attempts == 1


@pytest.mark.parametrize("reason", [None, "stop"], ids=["omitted", "stop"])
def test_complete_answers_keep_their_meaning(monkeypatch: pytest.MonkeyPatch, reason: str | None) -> None:
    sql = _choice(_SQL, reason, refusal=None)
    gap = _choice(_GAP, reason)
    engine, source, calls = _engine(monkeypatch, sql, gap, gap)
    draft = engine.draft_query("How many deliveries were late?", CATALOG)
    assert isinstance(draft, DraftedQuery) and draft.sql == GOOD_SQL
    refusal = engine.draft_query("Are there late payments?", CATALOG)
    assert isinstance(refusal, DraftRefused) and not refusal.failed and refusal.missing == ("Payment",)
    verdict = engine.check_answerable("Are there late payments?", CATALOG)
    assert not verdict.answerable and verdict.missing == ("Payment",)
    assert source.planned == [GOOD_SQL] and len(calls) == 3
