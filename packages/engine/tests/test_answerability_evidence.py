"""Provider responses are evidence only when the verdict is unambiguous."""

import json
from typing import Any

import httpx
import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import OpenAICompatibleChatModel
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from tests.test_native_engine import GOOD_SQL, FakeModel, _source
from tests.test_validation import CATALOG

_MARKER = "private-source-detail"


def _vendor(body: str, threshold: float = 1.0) -> NvidiaEngine:
    return NvidiaEngine(
        "http://vendor",
        "http://ingest",
        answerable_coverage=threshold,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, text=body)),
    )


@pytest.mark.parametrize(
    "grade",
    [
        "true",
        "false",
        "null",
        "-0.01",
        "1.01",
        '"1.0"',
        '"Infinity"',
        "NaN",
        "1e999",
        "9" * 500,
        "[]",
        "{}",
        json.dumps(_MARKER),
    ],
)
def test_invalid_grade_is_neither_a_yes_nor_a_refusal(grade: str) -> None:
    engine = _vendor('{"data":{"coverage":' + grade + ',"uncovered_entities":["Carrier"]}}')
    with pytest.raises(EngineUnavailableError) as error:
        engine.check_answerable("Which carriers arrived?", CATALOG)
    assert _MARKER not in str(error.value)


@pytest.mark.parametrize(
    "data",
    [
        "{}",
        '{"coverage":0.2}',
        '{"coverage":0.4,"uncovered_entities":[]}',
        '{"coverage":1,"uncovered_entities":["Carrier"]}',
        '{"coverage":1,"uncovered_entities":null}',
        '{"coverage":0.4,"uncovered_entities":"Lead"}',
        '{"coverage":0.4,"uncovered_entities":{"Carrier":true}}',
        '{"coverage":0.4,"uncovered_entities":["Carrier","   "]}',
        '{"coverage":0.4,"uncovered_entities":["Carrier",null]}',
        '{"coverage":0.4,"uncovered_entities":[1]}',
        '{"coverage":0,"coverage":1}',
        '{"coverage":1,"uncovered_entities":["Lead"],"uncovered_entities":[]}',
    ],
)
def test_incoherent_coverage_is_unavailable(data: str) -> None:
    with pytest.raises(EngineUnavailableError):
        _vendor('{"data":' + data + "}").check_answerable("What is the lead time?", CATALOG)


@pytest.mark.parametrize("threshold", [True, -0.01, 1.01, float("nan"), float("inf")])
def test_bad_configuration_does_not_change_the_verdict(threshold: float) -> None:
    with pytest.raises(ValueError):
        _vendor("{}", threshold)


@pytest.mark.parametrize(
    ("data", "threshold", "expected", "gaps"),
    [
        ({"coverage": 1}, 1.0, True, ()),
        ({"coverage": 0.8, "uncovered_entities": []}, 0.8, True, ()),
        ({"coverage": 0, "uncovered_entities": [" Route ", " Carrier"]}, 1.0, False, ("Route", "Carrier")),
        ({"coverage": 0.9, "uncovered_entities": ["Route"]}, 0.8, False, ("Route",)),
    ],
)
def test_named_gaps_take_precedence_over_a_relaxed_threshold(
    data: dict[str, Any], threshold: float, expected: bool, gaps: tuple[str, ...]
) -> None:
    verdict = _vendor(json.dumps({"data": data}), threshold).check_answerable("Where?", CATALOG)
    assert (verdict.answerable, verdict.missing, verdict.coverage) == (expected, gaps, data["coverage"])


@pytest.mark.parametrize("score", [True, -0.1, 1.01, "1.0", "Infinity", float("nan"), 10**500])
def test_invalid_optional_confidence_is_discarded(score: object) -> None:
    model = FakeModel([{"answerable": True, "sql": GOOD_SQL, "confidence": score}])
    draft = NativeEngine(model, _source()).draft_query("How many?", CATALOG)
    assert isinstance(draft, DraftedQuery) and draft.confidence is None


@pytest.mark.parametrize("flag", [True, False])
def test_verdict_only_cannot_supply_a_query(flag: bool) -> None:
    model = FakeModel([{"answerable": flag, "sql": GOOD_SQL, "missing": [] if flag else ["Route"]}])
    with pytest.raises(EngineUnavailableError):
        NativeEngine(model, _source()).check_answerable("Where?", CATALOG)


def test_planner_errors_do_not_pass_source_text_to_a_model() -> None:
    source = _source()
    source.plan_errors = [_MARKER]
    model = FakeModel([{"answerable": True, "sql": GOOD_SQL}] * 2)
    result = NativeEngine(model, source).draft_query("How many?", CATALOG)
    assert isinstance(result, DraftedQuery) and result.attempts == 2
    assert "planner" in model.prompts[1] and _MARKER not in model.prompts[1]


def test_transport_errors_never_expose_source_text(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(client: httpx.Client, request: httpx.Request, **kwargs: object) -> httpx.Response:
        raise httpx.ReadError(_MARKER)

    monkeypatch.setattr(httpx.Client, "send", fail)
    native = NativeEngine(OpenAICompatibleChatModel("http://model", "local"), _source())
    vendor = NvidiaEngine("http://vendor", "http://ingest")
    for engine in (vendor, native):
        with pytest.raises(EngineUnavailableError) as error:
            engine.check_answerable("How many?", CATALOG)
        assert _MARKER not in str(error.value)
    with pytest.raises(EngineUnavailableError) as error:
        vendor.draft_query("How many?", CATALOG)
    assert _MARKER not in str(error.value)
    health = vendor.health()
    assert not health.available and _MARKER not in health.detail
    draft = native.draft_query("How many?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and draft.attempts == 1
    assert _MARKER not in draft.reason and not draft.missing


@pytest.mark.parametrize(
    "payload", ["{", '{"type":"error","type":"result","answer":{"sql_code":"SELECT 1"}}']
)
def test_unreadable_or_ambiguous_stream_is_unavailable(payload: str) -> None:
    with pytest.raises(EngineUnavailableError):
        _vendor("data: " + payload + "\n\n").draft_query("How many?", CATALOG)


@pytest.mark.parametrize("grade", ["1.00000000000000001", "0.99999999999999999", "0.79999999999999999"])
def test_rounding_cannot_create_a_coverage_pass(grade: str) -> None:
    threshold = 0.8 if grade.startswith("0.7") else 1.0
    with pytest.raises(EngineUnavailableError):
        _vendor('{"data":{"coverage":' + grade + "}}", threshold).check_answerable("Where?", CATALOG)


@pytest.mark.parametrize("marker", [{"failed": True}, {"error": _MARKER}])
@pytest.mark.parametrize("level", ["envelope", "choice", "message", "answer"])
def test_errors_override_complete_native_text(
    monkeypatch: pytest.MonkeyPatch, level: str, marker: dict[str, object]
) -> None:
    def send(client: httpx.Client, request: httpx.Request, **kwargs: object) -> httpx.Response:
        answer: dict[str, object] = {"answerable": True, "sql": GOOD_SQL}
        message: dict[str, object] = {}
        choice = {"message": message}
        envelope = {"choices": [choice]}
        levels: dict[str, dict[str, Any]] = {
            "envelope": envelope,
            "choice": choice,
            "message": message,
            "answer": answer,
        }
        levels[level].update(marker)
        message["content"] = json.dumps(answer)
        return httpx.Response(200, json=envelope, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    source = _source()
    native = NativeEngine(OpenAICompatibleChatModel("http://model", "local"), source)
    draft = native.draft_query("How many?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert _MARKER not in draft.reason and not source.planned and draft.attempts == 1


@pytest.mark.parametrize("marker", [{"failed": True}, {"error": _MARKER}])
def test_failure_markers_disqualify_a_named_native_gap(marker: dict[str, object]) -> None:
    answer = {"answerable": False, "missing": ["Route"], **marker}
    native = NativeEngine(FakeModel([answer, answer]), _source())
    draft = native.draft_query("Where?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    with pytest.raises(EngineUnavailableError):
        native.check_answerable("Where?", CATALOG)


@pytest.mark.parametrize("marker", [{"failed": True}, {"error": _MARKER}])
@pytest.mark.parametrize("nested", [False, True])
def test_vendor_error_disqualifies_both_coverage_and_sql(nested: bool, marker: dict[str, object]) -> None:
    data: dict[str, Any] = {"coverage": 1}
    payload: dict[str, Any] = {"data": data}
    answer: dict[str, Any] = {"sql_code": GOOD_SQL}
    event: dict[str, Any] = {"type": "result", "answer": answer}
    (data if nested else payload).update(marker)
    (answer if nested else event).update(marker)
    with pytest.raises(EngineUnavailableError) as error:
        _vendor(json.dumps(payload)).check_answerable("How many?", CATALOG)
    assert _MARKER not in str(error.value)
    with pytest.raises(EngineUnavailableError) as error:
        _vendor("data: " + json.dumps(event) + "\n\n").draft_query("How many?", CATALOG)
    assert _MARKER not in str(error.value)


@pytest.mark.parametrize(
    ("literal", "threshold", "display"),
    [
        ("0.99999999999999999", 1.0, None),
        ("1e-500", 1.0, None),
        ("0.79999999999999999", 0.8, None),
        ("0.45", 1.0, 0.45),
        ("0", 1.0, 0.0),
    ],
)
def test_display_cannot_round_a_gap_up_to_full_coverage(
    literal: str, threshold: float, display: float | None
) -> None:
    body = '{"data":{"coverage":' + literal + ',"uncovered_entities":["Carrier"]}}'
    verdict = _vendor(body, threshold).check_answerable("Where?", CATALOG)
    assert not verdict.answerable and verdict.missing == ("Carrier",)
    assert verdict.coverage == display
