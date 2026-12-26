"""One final answer is required at every step from the provider to trial replay."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import PropertyBinding
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import OpenAICompatibleChatModel
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_draft_evidence import _QUERY, _REFUSAL
from tests.test_native_engine import FakeModel
from tests.test_text_keys import CATALOG, GOOD, LOSSY, START, Source
from tests.test_trial_drafting import CATALOG as ORDERS
from tests.test_trial_drafting import COUNT, GAP
from trial import hybrid
from trial.score_drafting import correct_answer, score_draft

GAP_REPLY = {"answerable": False, "missing": ["Payment"]}
SQL_REPLY = {"answerable": True, "sql": START + GOOD}
REJECTED = {"answerable": True, "sql": START + LOSSY}
PRIVATE = "internal planner detail"
FAILURES = [
    {"status": "incomplete"},
    {"run_error": PRIVATE},
    {"finish_reason": "length"},
    {"role": "system"},
    {"success": False},
    {"errors": [{"message": PRIVATE}]},
    {"incomplete_details": {"reason": "length"}},
    {"refusal": PRIVATE},
    {"tool_calls": [{"id": "lookup"}]},
    {"function_call": {"name": "lookup"}},
]
CONFLICTS = [
    {"sql_code": START + GOOD},
    {"answer": "9"},
    {"query": START + GOOD},
    {"executed": True},
    {"is_answerable": False},
    {"missing_concepts": ["Unknown"]},
    {"result": {"number": 0}},
]


@pytest.mark.parametrize("stage", ["first", "validation", "plan"])
@pytest.mark.parametrize(
    "extra",
    FAILURES
    + CONFLICTS
    + [
        {"figure": 0},
        {"executed_by_engine": True},
        {"plan_validated": True},
        {"catalog_errors": [PRIVATE]},
        {"in_release_catalog": False},
    ],
)
def test_a_contradictory_gap_is_never_an_answer(stage: str, extra: dict[str, Any]) -> None:
    source = Source()
    sequence: list[dict[str, Any]] = []
    if stage == "validation":
        sequence.append(REJECTED)
    if stage == "plan":
        source.plan_errors.append(PRIVATE)
        sequence.append(SQL_REPLY)
    answer = {**GAP_REPLY, **extra}
    model = FakeModel([*sequence, answer, answer])
    engine = NativeEngine(model, source)
    draft = engine.draft_query(GAP.text, CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert draft.attempts == 1 + len(sequence) and PRIVATE not in draft.reason
    row = score_draft(GAP, draft, CATALOG, source)
    assert not row["correct"] and not row["refused"] and PRIVATE not in str(row)
    with pytest.raises(EngineUnavailableError):
        engine.check_answerable(GAP.text, CATALOG)
    assert all(PRIVATE not in prompt for prompt in model.prompts)
    assert source.planned == ([START + GOOD] if stage == "plan" else [])


@pytest.mark.parametrize("extra", FAILURES + CONFLICTS)
@pytest.mark.parametrize("sql", [False, True])
def test_recorded_conflict_never_earns_credit_or_survives_replay(sql: bool, extra: dict[str, Any]) -> None:
    question, original = (COUNT, _QUERY) if sql else (GAP, _REFUSAL)
    row = {**original, **extra}
    assert not correct_answer(question, row)
    draft = hybrid.read_draft(row, "native")
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing


@pytest.mark.parametrize("where", ["outer", "choice", "message", "decoded"])
@pytest.mark.parametrize("extra", FAILURES)
def test_incomplete_sql_does_not_reach_planning_or_answerability(
    monkeypatch: pytest.MonkeyPatch, where: str, extra: dict[str, Any]
) -> None:
    def send(client: httpx.Client, request: httpx.Request, **kwargs: object) -> httpx.Response:
        decoded = SQL_REPLY.copy() if not requests else {"answerable": True}
        requests.append(request)
        message: dict[str, Any] = {"role": "assistant"}
        choice: dict[str, Any] = {"message": message}
        outer: dict[str, Any] = {"choices": [choice]}
        levels = {"outer": outer, "choice": choice, "message": message, "decoded": decoded}
        levels[where].update(extra)
        message["content"] = json.dumps(decoded)
        return httpx.Response(200, json=outer, request=request)

    requests: list[httpx.Request] = []
    monkeypatch.setattr(httpx.Client, "send", send)
    source = Source()
    engine = NativeEngine(OpenAICompatibleChatModel("http://model", "local"), source)
    draft = engine.draft_query("How many bookings?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    with pytest.raises(EngineUnavailableError):
        engine.check_answerable("How many bookings?", CATALOG)
    assert len(requests) == 2 and not source.planned


@pytest.mark.parametrize("name", [" Parcel ", "booking", "PARCEL BELONGS TO BOOKING", "Code", "Parcel.Code"])
def test_a_visible_name_cannot_be_confirmed_missing_on_retry(name: str) -> None:
    catalog = CATALOG.model_copy(
        update={"properties": (PropertyBinding(concept="Parcel", property="Code", column="booking_ref"),)}
    )
    response = {"answerable": False, "missing": [name]}
    model = FakeModel([REJECTED, response, response])
    source = Source()
    engine = NativeEngine(model, source)
    draft = engine.draft_query("How many bookings?", catalog)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    with pytest.raises(EngineUnavailableError):
        engine.check_answerable("How many bookings?", catalog)
    assert not source.planned


@pytest.mark.parametrize("optional", [{}, {"sql": None}, {"sql": "", "failed": False, "error": None}])
def test_an_absent_name_can_be_identified_after_a_rejected_draft(optional: dict[str, Any]) -> None:
    # A property outside this projection cannot contradict a gap or enter the prompt.
    catalog = CATALOG.model_copy(
        update={
            "properties": (PropertyBinding(concept="Ledger", property="Payment", column="private_field"),)
        }
    )
    answer = {
        **GAP_REPLY,
        **optional,
        "status": "completed",
        "finish_reason": "stop",
        "success": True,
        "tool_calls": [],
        "refusal": None,
        "errors": [],
    }
    source = Source()
    model = FakeModel([REJECTED, answer, answer])
    engine = NativeEngine(model, source)
    draft = engine.draft_query(GAP.text, catalog)
    assert isinstance(draft, DraftRefused) and not draft.failed and draft.missing == ("Payment",)
    assert draft.attempts == 2 and score_draft(GAP, draft, catalog, source)["correct"]
    assert engine.check_answerable(GAP.text, catalog).missing == ("Payment",)
    assert all("private_field" not in p for p in model.prompts) and not source.planned


@pytest.mark.parametrize(
    "extra",
    CONFLICTS
    + [
        {"executed_by_engine": True},
        {"figure": "3"},
        {"plan_validated": False},
        {"in_release_catalog": False},
        {"catalog_errors": [PRIVATE]},
        {"refused": PRIVATE},
    ],
)
def test_answer_conflicts_stop_before_planning(extra: dict[str, Any]) -> None:
    model = FakeModel([{**SQL_REPLY, **extra}, {"answerable": True, **extra}])
    source = Source()
    engine = NativeEngine(model, source)
    draft = engine.draft_query("How many bookings?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not source.planned
    with pytest.raises(EngineUnavailableError):
        engine.check_answerable("How many bookings?", CATALOG)


@pytest.mark.parametrize("status", [{"errors": [PRIVATE]}, {"success": False}, {"status": "failed"}])
def test_failed_completion_cannot_send_its_sql_to_the_next_prompt(status: dict[str, Any]) -> None:
    source = Source()
    model = FakeModel([{**REJECTED, **status, "sql": START + LOSSY + " -- " + PRIVATE}, SQL_REPLY])
    draft = NativeEngine(model, source).draft_query("How many bookings?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and draft.attempts == 1
    assert len(model.prompts) == 1 and not source.planned


@pytest.mark.parametrize("label", ["Payment", "Payments", "Payment key", "Invoice payment date"])
def test_the_checker_cannot_confirm_a_gap_already_in_the_release(label: str) -> None:
    binding = ORDERS.concepts[0].model_copy(update={"concept": "Payment"})
    active = ORDERS.model_copy(update={"concepts": (binding,)})
    proposed = DraftRefused(engine="trial", missing=(label,), reason="Missing information")
    row = score_draft(GAP, proposed, active, Source())
    assert row["correct"] is False and row["refused"] is None and row["run_error"]


def test_a_second_rejection_keeps_the_key_rule_without_repeating_old_sql_or_planner_details() -> None:
    source = Source()
    source.plan_errors = [PRIVATE, None]
    model = FakeModel([REJECTED, SQL_REPLY, SQL_REPLY])
    draft = NativeEngine(model, source).draft_query("How many bookings?", CATALOG)
    assert isinstance(draft, DraftedQuery) and draft.attempts == 3
    assert source.planned == [START + GOOD, START + GOOD]
    final = model.prompts[-1]
    assert "the planner refused it" in final and "preserve the text reference" in final
    assert LOSSY not in final and PRIVATE not in final


@pytest.mark.parametrize("where", ["outer", "choice", "message"])
@pytest.mark.parametrize(
    "conflict",
    [
        {"answerable": True},
        {"missing": ["Route"]},
        {"figure": "9"},
        {"refused": PRIVATE},
        {"sql": START + GOOD},
        {"executed_by_engine": True},
        {"catalog_errors": [PRIVATE]},
        {"in_release_catalog": False},
        {"plan_validated": False},
    ],
)
def test_one_answer_only_in_message_content(
    monkeypatch: pytest.MonkeyPatch, where: str, conflict: dict[str, Any]
) -> None:
    def send(client: httpx.Client, request: httpx.Request, **kwargs: object) -> httpx.Response:
        message: dict[str, Any] = {"role": "assistant", "content": json.dumps(GAP_REPLY)}
        choice: dict[str, Any] = {"message": message}
        outer: dict[str, Any] = {"choices": [choice]}
        levels = {"outer": outer, "choice": choice, "message": message}
        levels[where].update(conflict)
        return httpx.Response(200, json=outer, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    source = Source()
    engine = NativeEngine(OpenAICompatibleChatModel("http://model", "local"), source)
    draft = engine.draft_query(GAP.text, CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert not score_draft(GAP, draft, CATALOG, source)["correct"]
    with pytest.raises(EngineUnavailableError):
        engine.check_answerable(GAP.text, CATALOG)
    assert not source.planned


def test_a_repeated_gap_is_ambiguous_but_another_concepts_missing_field_is_distinct() -> None:
    catalog = CATALOG.model_copy(
        update={"properties": (PropertyBinding(concept="Parcel", property="Code", column="booking_ref"),)}
    )
    model = FakeModel(
        [
            {"answerable": False, "missing": gaps}
            for gaps in [
                ["Cost", "  COST "],
                ["Booking.Code"],
            ]
        ]
    )
    engine = NativeEngine(model, Source())
    with pytest.raises(EngineUnavailableError):
        engine.check_answerable("Is there a cost?", catalog)
    assert engine.check_answerable("Which bookings have a code?", catalog).missing == ("Booking.Code",)
    assert "Concept.Property" in model.systems[1]


@pytest.mark.parametrize(
    ("label", "accepted"),
    [
        ("Invoice.Payment date", True),
        ("Invoice payment date", True),
        ("Invoice payment date or payment record indicating when an invoice was paid", True),
        ("Order.Payment date", False),
        ("Invoice..Payment date", False),
        ("Invoice.Payment date?", False),
    ],
)
def test_a_qualified_gap_must_belong_to_the_expected_parent_and_still_be_missing(
    label: str, accepted: bool
) -> None:
    invoice = ORDERS.concepts[0].model_copy(update={"concept": "Invoice"})
    release = ORDERS.model_copy(update={"concepts": (invoice,)})
    field = PropertyBinding(concept="Invoice", property="Payment date", column="paid_at")
    linked = release.model_copy(update={"properties": (field,)})
    draft = DraftRefused(engine="trial", missing=(label,), reason="No date")
    assert score_draft(GAP, draft, release, Source())["correct"] is accepted
    assert not score_draft(GAP, draft, linked, Source())["correct"]
    if label == "Invoice.Payment date":
        assert not score_draft(GAP, draft, ORDERS, Source())["correct"]
