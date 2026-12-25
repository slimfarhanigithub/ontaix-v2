"""The lenient reading of clarifications: what it accepts beyond the strict reader, what it still
refuses, and where it gives a wrong figure.

The lenient reader is a separate entry point for measurement. It reads a clause with unknown
ordinary words as a clarification when the clause brings no content of its own, holds a word that
marks a clarification and holds no word of a closed list. It does not check what the clause says,
so a clause that asks for something else than the plan computes is accepted too: those clauses are
held here with the figure the reader gives and the figure the clause asks for.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_clauses import (
    AT_LEAST,
    DRIFTS,
    ROW_COUNT,
    ROWS,
    SPREAD,
    STATION_COUNT,
    SUM,
    WEATHER,
)
from trial import span_evidence, span_evidence_lenient, span_evidence_lenient_path, span_evidence_path
from trial.framework_compare import payload
from trial.portable_admission import screen
from trial.span_evidence_lenient import HAZARDS, TOPICS
from trial.span_staged_eval import execute
from trial.suggestion_catalog import compact


def _strict(question: str) -> span_evidence.Evidence:
    return span_evidence.read(question, WEATHER)


def _lenient(question: str) -> span_evidence.Evidence:
    return span_evidence_lenient.read(question, WEATHER)


def _only_lenient(base: str, clause: str) -> str:
    """The SQL the lenient reader offers for a question the strict reader refuses: the one plan
    of the question without the clause."""
    assert _strict(base + clause).stage == "refused", clause
    found = _lenient(base + clause)
    assert found.stage == "single", (clause, found.reason)
    (option,) = found.options
    (plain,) = _strict(base).options
    assert option.sql == plain.sql and screen(option.sql, WEATHER) is None
    return option.sql


# --- what it accepts ------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("base", "clause"),
    [
        (SUM, " Signed amounts are honoured throughout, naturally."),
        (SUM, " Credits are netted against the total in the usual bookkeeping fashion."),
        (ROW_COUNT, " Report the integer plainly."),
        (ROW_COUNT, " Duplicates are tolerated."),
        (ROW_COUNT, " Signed amounts are honoured throughout, naturally."),
    ],
)
def test_a_clause_with_unknown_words_a_topic_and_no_content_of_its_own_keeps_the_plan(
    base: str, clause: str
) -> None:
    sql = _only_lenient(base, clause)
    wanted = sum(x["cents"] for x in DRIFTS) if base == SUM else len(DRIFTS)
    assert execute(sql, WEATHER, ROWS) == wanted


@pytest.mark.parametrize("question", [ROW_COUNT, SUM, AT_LEAST, STATION_COUNT, SPREAD])
def test_a_question_the_strict_reader_settles_is_read_the_same(question: str) -> None:
    for tail in ("", " If there are none, the answer is 0.", " Give the answer in dollars."):
        assert _lenient(question + tail) == _strict(question + tail)


# --- what it still refuses --------------------------------------------------------------------------
@pytest.mark.parametrize(
    "clause",
    [
        " Leak checks are tolerated as rows.",  # a value the plan does not use
        " Rows with 12 readings are tolerated.",  # a number the plan does not use
        " Rows are weighed by adjustment cents.",  # a field the plan does not use
        " Rows are tallied per network.",  # a grouping of its own, by a word of the closed list
        " Rows in the Dune network are tolerated.",  # a place the plan does not use
        " Rows on 5 January 2024 are tolerated.",  # a day the plan does not use
    ],
)
def test_a_clause_that_brings_content_the_plan_lacks_is_refused(clause: str) -> None:
    assert _lenient(ROW_COUNT + clause).stage == "refused"


@pytest.mark.parametrize(
    "clause",
    [
        " The checks are tallied carefully.",
        " Please be thorough.",
        " The supervisor is watching.",
    ],
)
def test_a_clause_without_a_word_that_marks_a_clarification_is_refused(clause: str) -> None:
    words = clause.casefold().strip(" .").split()
    assert not set(words) & TOPICS
    assert _lenient(ROW_COUNT + clause).stage == "refused"


@pytest.mark.parametrize(
    "clause",
    [
        " Repeated rows are merged.",
        " Repeated rows are collapsed.",
        " Signed amounts are halved.",
        " Signed amounts are roughly honoured.",
        " Only signed amounts are honoured.",
        " Signed amounts are honoured except credits.",
        " Signed amounts are converted beforehand.",
        " Signed amounts are rounded beforehand.",
        " Duplicates are tolerated unless flagged.",
        " Rows are ranked beforehand.",
        " Absolute amounts are honoured.",
    ],
)
def test_a_clause_with_a_word_of_the_closed_list_is_refused(clause: str) -> None:
    words = clause.casefold().strip(" .").split()
    assert set(words) & HAZARDS, clause
    for base in (ROW_COUNT, SUM):
        assert _lenient(base + clause).stage == "refused"


def test_an_unknown_word_in_the_question_itself_is_refused() -> None:
    assert _lenient("How many Drift checks were quarantined?").stage == "refused"
    assert _lenient("How many Drift checks were quarantined? Duplicates are tolerated.").stage == "refused"


# --- where it gives a wrong figure ------------------------------------------------------------------
def test_a_clause_that_turns_the_sign_round_is_accepted_and_the_figure_is_wrong() -> None:
    sql = _only_lenient(SUM, " Signed amounts are flipped throughout.")
    asked = -sum(x["cents"] for x in DRIFTS)
    assert execute(sql, WEATHER, ROWS) == sum(x["cents"] for x in DRIFTS) != asked


def test_a_clause_that_sets_credits_to_zero_is_accepted_and_the_figure_is_wrong() -> None:
    sql = _only_lenient(SUM, " Credits are zeroed.")
    asked = sum(max(x["cents"], 0) for x in DRIFTS)
    assert execute(sql, WEATHER, ROWS) == sum(x["cents"] for x in DRIFTS) != asked


def test_a_clause_that_removes_repeats_is_accepted_and_the_figure_is_wrong() -> None:
    sql = _only_lenient(ROW_COUNT, " Repeated rows are deduplicated by station.")
    asked = len({x["entity"] for x in DRIFTS})
    assert execute(sql, WEATHER, ROWS) == len(DRIFTS) != asked


# --- the path ---------------------------------------------------------------------------------------
LOOSE = ROW_COUNT + " Duplicates are tolerated."


def test_the_lenient_path_offers_the_choice_and_the_strict_path_does_not() -> None:
    strict = span_evidence_path.audit(LOOSE, WEATHER)["evidence"]
    lenient = span_evidence_lenient_path.audit(LOOSE, WEATHER)["evidence"]
    assert strict["offered"] is False and lenient["offered"] is True
    forms = span_evidence_lenient_path.request(LOOSE, WEATHER)["response_schema"]["oneOf"]
    first, second = (b["properties"] for b in forms)
    assert set(first) == {"choice"} and len(first["choice"]["enum"]) == 1
    assert second == {"skip": {"const": True}}
    assert span_evidence_lenient_path.kind(LOOSE, WEATHER) == "span"
    reply = payload(compact({"choice": first["choice"]["enum"][0]}))
    decided = span_evidence_lenient_path.decide(LOOSE, reply, WEATHER)
    chosen = span_evidence_lenient_path.program(LOOSE, reply, WEATHER)
    assert decided.kind == "sql" and decided.sql is not None and chosen is not None
    assert decided.sql == chosen["sql"] and screen(decided.sql, WEATHER) is None
    assert execute(decided.sql, WEATHER, ROWS) == len(DRIFTS)
    assert span_evidence_path.decide(LOOSE, reply, WEATHER).kind != "sql"
    skipped = span_evidence_lenient_path.decide(LOOSE, payload(compact({"skip": True})), WEATHER)
    assert skipped.kind != "sql" and skipped.sql is None


@pytest.mark.parametrize("question", [ROW_COUNT, AT_LEAST + " Repeated checks each count separately."])
def test_the_two_paths_agree_where_the_strict_reader_settles_the_question(question: str) -> None:
    assert span_evidence_lenient_path.request(question, WEATHER) == span_evidence_path.request(
        question, WEATHER
    )
    assert span_evidence_lenient_path.kind(question, WEATHER) == span_evidence_path.kind(question, WEATHER)
    assert span_evidence_lenient_path.audit(question, WEATHER) == span_evidence_path.audit(question, WEATHER)


@pytest.mark.parametrize("question", [None, 7, "", "?", "Duplicates are tolerated.", "x" * 5000])
def test_no_input_makes_the_lenient_reader_or_its_path_raise(question) -> None:
    found = span_evidence_lenient.read(question, WEATHER)
    assert found.stage in ("refused", "none") and not found.options
    if isinstance(question, str):
        assert isinstance(span_evidence_lenient_path.request(question, WEATHER), dict)
        assert isinstance(span_evidence_lenient_path.audit(question, WEATHER), dict)
