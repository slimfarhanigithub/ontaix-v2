"""Scoring and replay must agree on what evidence the engine actually returned."""

from dataclasses import replace
from typing import Any

import pytest

from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from tests.test_trial_drafting import COUNT, GAP
from trial import hybrid
from trial.score_drafting import correct_answer

_QUERY = {
    "sql": "SELECT COUNT(*) FROM orders",
    "figure": "2",
    "in_release_catalog": True,
    "executed_by_engine": False,
}
_REFUSAL = {
    "sql": None,
    "in_release_catalog": True,
    "refused": "The catalog cannot answer this question.",
    "missing": ["Payment"],
    "executed_by_engine": False,
}


@pytest.mark.parametrize(
    "extra",
    [
        {"failed": True},
        {"failed": 0},
        {"error": "Provider error"},
        {"run_error": "timeout"},
        {"catalog_errors": ["Unbound"]},
        {"in_release_catalog": False},
        {"executed_by_engine": None},
        {"executed_by_engine": 0},
        {"executed_by_engine": "false"},
        {"plan_validated": False},
    ],
)
@pytest.mark.parametrize("kind", ["number", "refusal"])
def test_failed_or_ambiguous_evidence_stays_failed_through_replay(kind: str, extra: dict[str, Any]) -> None:
    question, original = (COUNT, _QUERY) if kind == "number" else (GAP, _REFUSAL)
    row = {**original, **extra}
    assert not correct_answer(question, row)
    replayed = hybrid.read_draft(row, "native")
    assert isinstance(replayed, DraftRefused) and replayed.failed and not replayed.missing
    executed = row["executed_by_engine"]
    assert replayed.executed_by_engine is (executed if isinstance(executed, bool) else None)


@pytest.mark.parametrize("flag", [True, 1, None, "false"])
def test_a_positive_or_unreadable_verdict_cannot_confirm_a_gap(flag: object) -> None:
    row = {**_REFUSAL, "answerable": flag}
    assert not correct_answer(GAP, row)
    replayed = hybrid.read_draft(row, "native")
    assert isinstance(replayed, DraftRefused) and replayed.failed


@pytest.mark.parametrize(
    "extra",
    [{"plan_validated": True}, {"figure": "0"}, {"executed_by_engine": True}, {"sql": _QUERY["sql"]}],
)
def test_a_refusal_cannot_have_been_planned_read_or_executed(extra: dict[str, Any]) -> None:
    row = {**_REFUSAL, **extra}
    assert not correct_answer(GAP, row)
    replayed = hybrid.read_draft(row, "native")
    assert isinstance(replayed, DraftRefused) and replayed.failed
    assert replayed.executed_by_engine is row["executed_by_engine"]


@pytest.mark.parametrize(
    "extra",
    [
        {"missing": ["Order"]},
        {"missing": "Order"},
        {"missing": [""]},
        {"refused": "Catalog gap"},
        {"answerable": False},
        {"answerable": 1},
        {"answerable": None},
        {"plan_validated": None},
    ],
)
def test_a_matching_number_cannot_cancel_out_a_refusal(extra: dict[str, Any]) -> None:
    row = {**_QUERY, **extra}
    assert not correct_answer(COUNT, row)
    replayed = hybrid.read_draft(row, "native")
    assert isinstance(replayed, DraftRefused) and replayed.failed


@pytest.mark.parametrize("executed", [True, False])
def test_consistent_results_keep_their_execution_evidence(executed: bool) -> None:
    row = {**_QUERY, "answerable": True, "failed": False, "missing": [], "executed_by_engine": executed}
    assert correct_answer(COUNT, row)
    replayed = hybrid.read_draft(row, "trial")
    assert isinstance(replayed, DraftedQuery) and replayed.executed_by_engine is executed
    refusal = {**_REFUSAL, "answerable": False, "failed": False}
    assert correct_answer(GAP, refusal)
    rejected = hybrid.read_draft(refusal, "trial")
    assert isinstance(rejected, DraftRefused) and not rejected.failed and rejected.missing == ("Payment",)


@pytest.mark.parametrize(
    "missing",
    [
        ["Charge event", "Service fee"],
        ["Service fee", "Charge event"],
        ["Charge event or Service fee"],
        ["No missing charge event"],
        ["Charge event is available"],
        ["not Charge event, Shipping address"],
        ["SELECT * FROM charge_event"],
        ["discharge event"],
        ["Charge event count is 12"],
        ["Charge event?"],
        ["Charge event;"],
        ["Charge event #ID?"],
    ],
)
def test_a_reference_word_in_a_sentence_is_not_a_named_gap(missing: list[str]) -> None:
    question = replace(GAP, origin="gaps.Charge event: fees only")
    assert not correct_answer(question, {**_REFUSAL, "missing": missing})


@pytest.mark.parametrize("label", ["Charge event", "CHARGE-events", "charge_event_id", " charge  event "])
def test_new_reference_labels_and_key_names_are_supported(label: str) -> None:
    question = replace(GAP, origin="gaps.Charge event: fees only")
    assert correct_answer(question, {**_REFUSAL, "missing": [label]})


def test_one_list_of_known_gaps_cannot_answer_every_refusal() -> None:
    for label in ("Payment", "Penalty claim"):
        question = replace(GAP, origin=f"gaps.{label}")
        for missing in (["Payment", "Penalty claim"], ["Payment or Penalty claim"]):
            assert not correct_answer(question, {**_REFUSAL, "missing": missing})


@pytest.mark.parametrize("required", ["executed_by_engine", "in_release_catalog"])
def test_scoring_and_replay_both_need_explicit_evidence(required: str) -> None:
    for question, original in ((COUNT, _QUERY), (GAP, _REFUSAL)):
        row = {k: v for k, v in original.items() if k != required}
        assert not correct_answer(question, row)
        replayed = hybrid.read_draft(row, "trial")
        assert isinstance(replayed, DraftRefused) and replayed.failed


@pytest.mark.parametrize("attempts", [0, -1, True, 1.0, "1", None])
def test_an_impossible_attempt_count_cannot_support_a_verdict(attempts: object) -> None:
    for question, original in ((COUNT, _QUERY), (GAP, _REFUSAL)):
        row = {**original, "attempts": attempts}
        assert not correct_answer(question, row)
        replayed = hybrid.read_draft(row, "trial")
        assert isinstance(replayed, DraftRefused) and replayed.failed


@pytest.mark.parametrize("original", [_QUERY, _REFUSAL], ids=["query", "refusal"])
def test_hybrid_replay_preserves_known_attempts(original: dict[str, Any]) -> None:
    for attempts in (1, 2, 3):
        row = {**original, "attempts": attempts}
        assert hybrid.read_draft(row, "native").attempts == attempts
        assert hybrid.read_draft({**row, "run_error": "timeout"}, "native").attempts == attempts
