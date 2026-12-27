"""The drafting route on the saved replies: its interface, its strict reading, and the figures it
gave on every measured set. Nothing here calls a model; a reply that is not saved is no reply."""

from __future__ import annotations

from functools import cache

import pytest

from tests.span_draft_sets import Row, judge, measure, refused, sets, tally
from tests.test_span_draft_set_p import FIRST_RUN, NOT_ANSWERED
from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_path
from trial.framework_compare import payload
from trial.span_draft_model import Saved, text
from trial.span_draft_path import CHOSEN, Checks, Path, read

SAVED = Saved()
ORDER = ("calc", "exact", "wrong", "unanswered", "false_missing", "absent", "named", "skipped", "calculated")

# Per set: calculations, exact, wrong, not answered, falsely missing; absent facts, named, skipped,
# calculated. First without a check, then with the chosen checks.
UNGUARDED = {
    "A": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "B": (12, 11, 1, 0, 0, 3, 3, 0, 0),
    "C": (12, 11, 0, 1, 0, 3, 3, 0, 0),
    "D": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "E": (12, 12, 0, 0, 0, 3, 2, 1, 0),
    "F": (24, 23, 0, 1, 0, 6, 6, 0, 0),
    "G": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "H": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "I": (24, 24, 0, 0, 0, 6, 5, 0, 1),
    "J": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "K": (24, 22, 0, 2, 0, 6, 6, 0, 0),
    "X": (42, 41, 0, 1, 0, 0, 0, 0, 0),
    "Y": (42, 38, 4, 0, 0, 0, 0, 0, 0),
    "Z": (42, 42, 0, 0, 0, 0, 0, 0, 0),
    "F2": (36, 35, 1, 0, 0, 0, 0, 0, 0),
    "N": (40, 40, 0, 0, 0, 8, 8, 0, 0),
    "P": (44, 41, 0, 3, 0, 8, 8, 0, 0),
    "L": (7, 7, 0, 0, 0, 3, 3, 0, 0),
    "M": (17, 16, 1, 0, 0, 18, 18, 0, 0),
    "W": (0, 0, 0, 0, 0, 90, 89, 0, 1),
    "V2": (0, 0, 0, 0, 0, 36, 36, 0, 0),
}
GUARDED = {
    **UNGUARDED,
    "B": (12, 11, 0, 1, 0, 3, 3, 0, 0),
    "Y": (42, 38, 2, 2, 0, 0, 0, 0, 0),
    "F2": (36, 34, 1, 1, 0, 0, 0, 0, 0),
}
# Every plan that gave a figure where the recorded truth gives another, or where the fact is
# recorded as absent, and whether the chosen checks refuse it.
WRONG = {
    "B81-2": True,
    "Y51-14": True,
    "Y53-8": True,
    "Y52-14": False,
    "Y53-9": False,
    "F2a-3": False,
    "M3-10": False,
    "I53a-5": False,
    "W51-20": False,
}


@cache
def rows(name: str) -> tuple[Row, ...]:
    return tuple(measure(case, SAVED) for case in sets()[name])


@pytest.mark.parametrize("name", list(UNGUARDED))
def test_the_figures_of_a_set_without_a_check_and_with_the_chosen_checks(name: str) -> None:
    found = list(rows(name))
    assert all(row.outcome != "none" for row in found), "a draft reply is not saved"
    bare, guarded = tally(found, Checks()), tally(found, CHOSEN)
    assert tuple(bare[k] for k in ORDER) == UNGUARDED[name]
    assert tuple(guarded[k] for k in ORDER) == GUARDED[name]


def test_every_wrong_figure_is_listed_with_what_the_chosen_checks_do_to_it() -> None:
    found = {
        row.key: refused(row, CHOSEN)
        for name in UNGUARDED
        for row in rows(name)
        if row.outcome in ("wrong", "plan")
    }
    assert found == WRONG


def test_the_first_run_of_set_p_is_the_one_recorded() -> None:
    found = list(rows("P"))
    guarded = tally(found, CHOSEN)
    assert {k: guarded[k] for k in FIRST_RUN} == FIRST_RUN
    assert tuple(row.key for row in found if row.outcome == "invalid") == NOT_ANSWERED
    assert not any(row.outcome == "vacuous" for row in found)


def test_no_calculation_of_any_set_is_answered_with_a_missing_fact() -> None:
    assert sum(UNGUARDED[name][4] for name in UNGUARDED) == 0
    assert sum(GUARDED[name][2] for name in GUARDED) == 4
    assert sum(GUARDED[name][1] for name in GUARDED) == 446


@pytest.mark.parametrize("name", ["N", "P", "Y"])
def test_the_path_decides_as_the_measurement_counts(name: str) -> None:
    path = Path(SAVED, CHOSEN)
    for case, row in zip(sets()[name], rows(name), strict=True):
        release = RELEASES[case.release]
        assert path.kind(case.question, release) == "draft"
        reply = SAVED(path.request(case.question, release))
        assert reply is not None
        decision = path.decide(case.question, reply, release)
        wrapped = path.decide(case.question, payload(text(reply) or ""), release)
        assert (wrapped.kind, wrapped.sql, wrapped.missing) == (decision.kind, decision.sql, decision.missing)
        planned = row.outcome in ("exact", "vacuous", "wrong", "plan")
        if row.outcome == "missing":
            assert decision.kind == "gap" and decision.missing == (row.missing,) and not decision.attempted
        elif planned and not refused(row, CHOSEN):
            assert decision.kind == "sql" and decision.sql is not None
            if case.kind != "absent":
                assert judge(decision.sql, case) in ("exact", "vacuous") or case.key in WRONG
            program = path.program(case.question, reply, release)
            assert program is not None and program["sql"] == decision.sql and program["explanation"]
        elif planned:
            assert decision.kind == "blocked" and decision.attempted and decision.sql is None
        else:
            assert decision.kind in ("invalid", "blocked") and decision.sql is None
            assert path.program(case.question, reply, release) is None


def test_the_module_runs_the_chosen_checks_on_the_saved_replies() -> None:
    case = sets()["N"][0]
    release = RELEASES[case.release]
    assert span_draft_path.kind(case.question, release) == "draft"
    body = span_draft_path.request(case.question, release)
    assert body["messages"][1]["content"].endswith(case.question)
    assert "portable_" not in str(body)
    decision = span_draft_path.decide(case.question, SAVED(body), release)
    assert decision.kind == "sql" and judge(decision.sql or "", case) == "exact"
    audit = span_draft_path.audit(case.question, release)
    assert audit["route"] == "draft" and audit["reply"] == "sql"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "SELECT COUNT(*) FROM portable_51_dye_treatments",
        '{"sql": "SELECT 1"}',
        '{"plan": {"steps": [], "answer": 1, "empty": 0}, "missing": "the shift"}',
        '{"plan": {"steps": [], "answer": 1, "empty": 0}, "plan": {"steps": [], "answer": 2, "empty": 0}}',
        '{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0, "note": "x"}}',
        '{"plan": {"steps": [], "answer": ["from", "rows", ["count", ["eq", "process_code", "Dyed"]]]}}',
        '{"missing": ""}',
        '{"missing": 7}',
        '[{"plan": {"steps": [], "answer": 1, "empty": 0}}]',
    ],
)
def test_a_reply_that_is_not_exactly_one_form_is_cannot_answer_and_is_never_repaired(raw: str) -> None:
    release = RELEASES["textile"]
    assert read(raw, release).kind == "invalid"
    decision = Path(SAVED, Checks()).decide("How many treatments are there?", payload(raw), release)
    assert decision.kind == "invalid" and decision.sql is None and not decision.missing


def test_a_reply_cut_short_or_of_another_shape_is_incomplete() -> None:
    release = RELEASES["textile"]
    path = Path(SAVED, Checks())
    cut = payload('{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}')
    cut["choices"][0]["finish_reason"] = "length"
    for response in (None, {}, {"choices": []}, cut, "text"):
        assert path.decide("How many treatments are there?", response, release).kind == "incomplete"


def test_a_check_without_a_saved_reply_refuses() -> None:
    release = RELEASES["textile"]
    question = "How many treatments are there, counted for this test only?"
    reply = payload('{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}')
    assert Path(SAVED, Checks()).decide(question, reply, release).kind == "sql"
    held = Path(SAVED, CHOSEN).decide(question, reply, release)
    assert held.kind == "blocked" and held.attempted and held.sql is None
    assert Path(lambda body: None, Checks(second=True)).decide(question, reply, release).kind == "blocked"


def test_the_checks_use_the_model_call_they_are_given() -> None:
    release = RELEASES["textile"]
    question = "How many treatments are there, counted for this test only?"
    reply = payload('{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}')
    seen: list[str] = []

    def says(verdict: str):
        def model(body: dict) -> dict:
            seen.append(body["messages"][1]["content"])
            return payload(verdict)

        return model

    only_same = Checks(same=True)
    assert Path(says('{"same": true}'), only_same).decide(question, reply, release).kind == "sql"
    assert "portable_" not in seen[0] and "the number of rows" in seen[0] and question in seen[0]
    differs = '{"same": false, "difference": "it counts rows of every process"}'
    assert Path(says(differs), only_same).decide(question, reply, release).kind == "blocked"
    assert Path(says("yes"), only_same).decide(question, reply, release).kind == "blocked"
    assert (
        Path(says('{"same": true, "note": "x"}'), only_same).decide(question, reply, release).kind
        == "blocked"
    )
