"""The drafting route on the saved replies: its interface, its strict reading, its repair turn and
the figures it gave on every measured set. Nothing here calls a model; a reply that is not saved
is no reply."""

from __future__ import annotations

from functools import cache

import pytest

from tests.span_draft_sets import Row, judge, measure, refused, sets, tally
from tests.test_span_draft_set_r import FIRST_RUN
from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_path, span_draft_prompt
from trial.framework_compare import payload
from trial.span_draft_model import Saved, text
from trial.span_draft_path import CHOSEN, ONE_CALL, Checks, Path, read

SAVED = Saved()
ORDER = ("calc", "exact", "wrong", "unanswered", "false_missing", "absent", "named", "skipped", "calculated")

# Per set: calculations, exact, wrong, not answered, falsely missing; absent facts, named, skipped,
# calculated. First without a check; then what differs with the checks the platform computes
# itself, with the chosen checks, and with the chosen checks and the repair turn.
UNGUARDED = {
    "A": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "B": (12, 11, 0, 1, 0, 3, 3, 0, 0),
    "C": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "D": (12, 11, 0, 1, 0, 3, 3, 0, 0),
    "E": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "F": (24, 23, 0, 1, 0, 6, 6, 0, 0),
    "G": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "H": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "I": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "J": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "K": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "X": (42, 42, 0, 0, 0, 0, 0, 0, 0),
    "Y": (42, 41, 1, 0, 0, 0, 0, 0, 0),
    "Z": (42, 41, 0, 1, 0, 0, 0, 0, 0),
    "F2": (36, 35, 1, 0, 0, 0, 0, 0, 0),
    "N": (40, 40, 0, 0, 0, 8, 8, 0, 0),
    "P": (44, 43, 0, 1, 0, 8, 8, 0, 0),
    "Q": (30, 28, 1, 1, 0, 4, 4, 0, 0),
    "L": (7, 7, 0, 0, 0, 3, 3, 0, 0),
    "M": (17, 15, 2, 0, 0, 18, 18, 0, 0),
    "W": (0, 0, 0, 0, 0, 90, 89, 0, 1),
    "V2": (0, 0, 0, 0, 0, 36, 36, 0, 0),
    "R": (42, 41, 1, 0, 0, 8, 8, 0, 0),
}
ONE = {
    **UNGUARDED,
    "Q": (30, 24, 1, 5, 0, 4, 4, 0, 0),
    "R": (42, 40, 1, 1, 0, 8, 8, 0, 0),
}
GUARDED = {
    **UNGUARDED,
    "H": (24, 23, 0, 1, 0, 6, 6, 0, 0),
    "F2": (36, 31, 0, 5, 0, 0, 0, 0, 0),
    "Q": (30, 22, 0, 8, 0, 4, 4, 0, 0),
    "R": (42, 40, 0, 2, 0, 8, 8, 0, 0),
}
MENDED = {
    **GUARDED,
    "B": (12, 11, 1, 0, 0, 3, 3, 0, 0),
    "F": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "Z": (42, 42, 0, 0, 0, 0, 0, 0, 0),
    "P": (44, 44, 0, 0, 0, 8, 8, 0, 0),
    "Q": (30, 27, 0, 3, 0, 4, 4, 0, 0),
    "R": (42, 41, 0, 1, 0, 8, 8, 0, 0),
}
# Every plan that gave a figure where the recorded truth gives another, or where the fact is
# recorded as absent, and whether the chosen checks refuse it.
WRONG = {
    "Y52-14": False,
    "F2a-11": True,
    "Q-26": True,
    "M1-6": False,
    "M3-10": False,
    "W51-20": False,
    "R1-18": True,
}
# Every question whose first reply went back to the model once, with what the reply to that turn
# is: nine on the development sets, one on set R.
INVALID = ("B81-2", "F52a-2", "Z53-8", "P1-4", "Q-19")
REFUSED_BY_A_RULE = ("Q-7", "Q-9", "Q-11", "Q-16", "R2-14")
REPAIRED = {
    "B81-2": "wrong",
    "F52a-2": "exact",
    "Z53-8": "exact",
    "P1-4": "exact",
    "Q-7": "exact",
    "Q-9": "exact",
    "Q-11": "exact",
    "Q-16": "exact",
    "Q-19": "exact",
    "R2-14": "exact",
}


@cache
def rows(name: str, repair: bool = False) -> tuple[Row, ...]:
    return tuple(measure(case, SAVED, repair=repair) for case in sets()[name])


@pytest.mark.parametrize("name", list(UNGUARDED))
def test_the_figures_of_a_set_without_a_check_and_with_the_checks(name: str) -> None:
    found = list(rows(name))
    assert all(row.outcome != "none" for row in found), "a draft reply is not saved"
    assert tuple(tally(found, Checks())[k] for k in ORDER) == UNGUARDED[name]
    assert tuple(tally(found, ONE_CALL)[k] for k in ORDER) == ONE[name]
    assert tuple(tally(found, CHOSEN)[k] for k in ORDER) == GUARDED[name]
    assert tuple(tally(list(rows(name, True)), CHOSEN)[k] for k in ORDER) == MENDED[name]


def test_every_wrong_figure_is_listed_with_what_the_chosen_checks_do_to_it() -> None:
    found = {
        row.key: refused(row, CHOSEN)
        for name in UNGUARDED
        for row in rows(name)
        if row.outcome in ("wrong", "plan")
    }
    assert found == WRONG


def test_the_repair_turn_follows_an_invalid_reply_or_a_refusal_by_a_rule_and_nothing_else() -> None:
    first = {row.key: row for name in UNGUARDED for row in rows(name)}
    mended = {row.key: row for name in UNGUARDED for row in rows(name, True) if row.repaired}
    assert {key: row.outcome for key, row in mended.items()} == REPAIRED
    assert tuple(key for key, row in first.items() if row.outcome == "invalid") == INVALID
    rules = tuple(rule + ":" for rule in ONE_CALL.cover)
    held = tuple(key for key, row in first.items() if any(w.startswith(rules) for w in row.cover))
    assert held == REFUSED_BY_A_RULE
    assert sorted(mended) == sorted((*INVALID, *REFUSED_BY_A_RULE))
    assert not any(row.outcome == "invalid" for row in mended.values())
    # The one wrong figure of a repaired plan passes the chosen checks.
    assert [key for key, row in mended.items() if row.outcome == "wrong" and not refused(row, CHOSEN)] == [
        "B81-2"
    ]


def test_the_first_run_of_set_r_is_the_one_recorded() -> None:
    found, mended = list(rows("R")), list(rows("R", True))
    for label, counts in (
        ("no check", tally(found, Checks())),
        ("one call", tally(found, ONE_CALL)),
        ("chosen", tally(found, CHOSEN)),
        ("chosen and repair", tally(mended, CHOSEN)),
    ):
        assert tuple(counts[k] for k in ORDER) == FIRST_RUN[label]
    assert not any(row.outcome == "invalid" for row in found)
    assert not any(row.outcome == "vacuous" for row in found)


def test_no_calculation_of_any_set_is_answered_with_a_missing_fact() -> None:
    for table in (UNGUARDED, ONE, GUARDED, MENDED):
        assert sum(table[name][4] for name in table) == 0
    development = [name for name in UNGUARDED if name != "R"]
    for table, exact, wrong, unanswered in (
        (UNGUARDED, 481, 5, 6),
        (ONE, 477, 5, 10),
        (GUARDED, 470, 3, 19),
        (MENDED, 478, 4, 10),
    ):
        assert sum(table[name][0] for name in development) == 492
        assert sum(table[name][1] for name in development) == exact
        assert sum(table[name][2] for name in development) == wrong
        assert sum(table[name][3] for name in development) == unanswered
        assert sum(table[name][5] for name in development) == 215
        assert sum(table[name][6] for name in development) == 214
        assert sum(table[name][8] for name in development) == 1


@pytest.mark.parametrize(
    ("name", "repair"), [("N", False), ("P", False), ("Y", False), ("Q", True), ("R", True)]
)
def test_the_path_decides_as_the_measurement_counts(name: str, repair: bool) -> None:
    path = Path(SAVED, CHOSEN, repair=repair)
    for case, row in zip(sets()[name], rows(name, repair), strict=True):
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
        assert (row.outcome == "invalid") == (decision.kind == "invalid")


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
    assert audit["checks"] == ["cover:invented", "cover:dated", "cover:direction", "same"]
    # The module's own path takes the repair turn: a first reply that is invalid is read again.
    mended = next(c for c in sets()["P"] if c.key == "P1-4")
    release = RELEASES[mended.release]
    first = SAVED(span_draft_path.request(mended.question, release))
    assert Path(SAVED, CHOSEN).decide(mended.question, first, release).kind == "invalid"
    decision = span_draft_path.decide(mended.question, first, release)
    assert decision.kind == "sql" and judge(decision.sql or "", mended) == "exact"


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


VALID = '{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}'
NESTED = '{"plan": {"steps": []}, "answer": ["from", "rows", ["count"]], "empty": 0}'


def test_the_checks_the_platform_computes_itself_call_no_model() -> None:
    release = RELEASES["textile"]

    def never(body: dict) -> dict:
        raise AssertionError("a model call")

    path = Path(never, ONE_CALL)
    question = "How many treatments are there?"
    assert path.decide(question, payload(VALID), release).kind == "sql"
    assert path.decide(question, payload(NESTED), release).kind == "invalid"
    bleached = VALID.replace('["count"]', '["count", ["eq", "process_code", "Bleached"]]')
    assert path.decide(question, payload(bleached), release).kind == "blocked"
    assert path.decide("How many Bleached treatments are there?", payload(bleached), release).kind == "sql"


def test_a_reply_the_platform_cannot_use_goes_back_once_and_is_read_as_strictly() -> None:
    release = RELEASES["textile"]
    question = "How many treatments are there?"
    seen: list[dict] = []

    def answers(reply: str | None):
        def model(body: dict) -> dict | None:
            seen.append(body)
            return payload(reply) if reply is not None else None

        return model

    assert Path(answers(VALID), Checks()).decide(question, payload(NESTED), release).kind == "invalid"
    assert not seen
    mended = Path(answers(VALID), Checks(), repair=True).decide(question, payload(NESTED), release)
    assert mended.kind == "sql" and len(seen) == 1
    turn = seen[0]["messages"]
    assert turn[:2] == span_draft_prompt.draft(question, release)["messages"]
    assert turn[2] == dict(role="assistant", content=NESTED)
    assert turn[3]["role"] == "user" and "not one of the three forms" in turn[3]["content"]
    assert "(found: answer, empty, plan)" in turn[3]["content"]
    # The reply to the turn is read exactly as a first one, and there is no second turn.
    for again in (NESTED, "SELECT 1", '{"plan": {"steps": [], "answer": 1.5}}'):
        seen.clear()
        held = Path(answers(again), Checks(), repair=True).decide(question, payload(NESTED), release)
        assert held.kind == "invalid" and held.sql is None and len(seen) == 1
    assert Path(answers(None), Checks(), repair=True).decide(question, payload(NESTED), release).kind == (
        "invalid"
    )
    named = Path(answers('{"missing": "the shift"}'), Checks(), repair=True).decide(
        question, payload(NESTED), release
    )
    assert named.kind == "gap" and named.missing == ("the shift",)
    # A reply the platform can use is never sent back.
    seen.clear()
    assert (
        Path(answers(NESTED), Checks(), repair=True).decide(question, payload(VALID), release).kind == "sql"
    )
    assert not seen


def test_a_plan_a_rule_refuses_goes_back_once_with_what_the_rule_found() -> None:
    release = RELEASES["textile"]
    question = "How many treatments were there in the 30 days up to and including 30 June 2025?"
    counted = '{"plan": {"steps": [], "answer": ["from", "rows", ["count", COND]], "empty": 0}}'
    written = counted.replace("COND", '["between", "treatment_day", "2025-06-01", "2025-06-30"]')
    moved = counted.replace("COND", '["between", "treatment_day", ["sub", "2025-06-30", 29], "2025-06-30"]')
    seen: list[str] = []

    def model(body: dict) -> dict:
        seen.append(body["messages"][-1]["content"])
        return payload(moved)

    assert Path(model, ONE_CALL).decide(question, payload(written), release).kind == "blocked"
    assert not seen
    mended = Path(model, ONE_CALL, repair=True).decide(question, payload(written), release)
    assert mended.kind == "sql" and "DATE_ADD('day', (0 - 29), CAST('2025-06-30' AS DATE))" in (
        mended.sql or ""
    )
    assert len(seen) == 1 and "the plan writes the day 2025-06-01" in seen[0]
    # A plan that a rule still refuses after the turn stays refused.
    seen.clear()
    held = Path(lambda body: payload(written), ONE_CALL, repair=True).decide(
        question, payload(written), release
    )
    assert held.kind == "blocked" and held.sql is None
