"""The drafting route on the saved replies: its interface, its strict reading, its repair turn and
the figures it gave on every measured set. Nothing here calls a model; a reply that is not saved
is no reply.

The figures are those of the request that names a missing fact in the model's own words
(`naming="own"`), under which every set was drafted; `tests/test_span_draft_names.py` holds the
sets drafted again under the request that names it by the words of the question."""

from __future__ import annotations

from functools import cache

import pytest

from tests.span_draft_sets import Row, judge, measure, refused, sets, tally
from tests.test_span_draft_set_g4 import SET_G4
from tests.test_span_draft_set_g5 import SET_G5
from tests.test_span_draft_set_g9 import SET_G9
from tests.test_span_draft_set_s import FIRST_RUN
from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_path, span_draft_prompt
from trial.framework_compare import payload
from trial.span_draft_model import Saved, text
from trial.span_draft_path import CHOSEN, ONE_CALL, Checks, Path, read

SAVED = Saved()
ORDER = ("calc", "exact", "wrong", "unanswered", "false_missing", "absent", "named", "skipped", "calculated")

# Per set: calculations, exact, wrong, not answered, falsely missing; absent facts, named, skipped,
# calculated. First without a check; then what differs with the rules the platform computes
# itself on the one call, and with those rules and the repair turn. The comparison call was
# made for every plan of the sets of COMPARED and for no other set: for those, the figures with
# the chosen checks, and with the chosen checks and the repair turn.
UNGUARDED = {
    "A": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "B": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "C": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "D": (12, 11, 0, 1, 0, 3, 3, 0, 0),
    "E": (12, 12, 0, 0, 0, 3, 2, 0, 1),
    "F": (24, 22, 1, 1, 0, 6, 6, 0, 0),
    "G": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "H": (24, 23, 0, 1, 0, 6, 6, 0, 0),
    "I": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "J": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "K": (24, 23, 0, 1, 0, 6, 6, 0, 0),
    "X": (42, 42, 0, 0, 0, 0, 0, 0, 0),
    "Y": (42, 41, 1, 0, 0, 0, 0, 0, 0),
    "Z": (42, 42, 0, 0, 0, 0, 0, 0, 0),
    "F2": (36, 34, 1, 1, 0, 0, 0, 0, 0),
    "N": (40, 40, 0, 0, 0, 8, 8, 0, 0),
    "P": (44, 43, 0, 1, 0, 8, 8, 0, 0),
    "Q": (30, 30, 0, 0, 0, 4, 4, 0, 0),
    "R": (42, 41, 0, 1, 0, 8, 8, 0, 0),
    "S": (42, 40, 1, 1, 0, 8, 8, 0, 0),
    "T": (28, 27, 0, 1, 0, 0, 0, 0, 0),
    "L": (7, 7, 0, 0, 0, 3, 3, 0, 0),
    "M": (17, 16, 1, 0, 0, 18, 18, 0, 0),
    "W": (0, 0, 0, 0, 0, 90, 89, 0, 1),
    "V2": (0, 0, 0, 0, 0, 36, 36, 0, 0),
}
ONE = {
    **UNGUARDED,
    "E": (12, 12, 0, 0, 0, 3, 2, 1, 0),
    "F": (24, 22, 0, 2, 0, 6, 6, 0, 0),
    "Y": (42, 41, 0, 1, 0, 0, 0, 0, 0),
    "F2": (36, 34, 0, 2, 0, 0, 0, 0, 0),
    "Q": (30, 26, 0, 4, 0, 4, 4, 0, 0),
    "R": (42, 41, 0, 1, 0, 8, 8, 0, 0),
}
ONE_MENDED = {
    **ONE,
    "F": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "H": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "K": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "Y": (42, 42, 0, 0, 0, 0, 0, 0, 0),
    "F2": (36, 36, 0, 0, 0, 0, 0, 0, 0),
    "P": (44, 44, 0, 0, 0, 8, 8, 0, 0),
    "Q": (30, 30, 0, 0, 0, 4, 4, 0, 0),
    "R": (42, 42, 0, 0, 0, 8, 8, 0, 0),
    "S": (42, 41, 1, 0, 0, 8, 8, 0, 0),
}
GUARDED = {
    "B": (12, 12, 0, 0, 0, 3, 3, 0, 0),
    "D": (12, 11, 0, 1, 0, 3, 3, 0, 0),
    "E": (12, 12, 0, 0, 0, 3, 2, 1, 0),
    "F": (24, 22, 0, 2, 0, 6, 6, 0, 0),
    "H": (24, 23, 0, 1, 0, 6, 6, 0, 0),
    "F2": (36, 31, 0, 5, 0, 0, 0, 0, 0),
    "P": (44, 43, 0, 1, 0, 8, 8, 0, 0),
    "Q": (30, 24, 0, 6, 0, 4, 4, 0, 0),
    "R": (42, 41, 0, 1, 0, 8, 8, 0, 0),
    "S": (42, 40, 0, 2, 0, 8, 8, 0, 0),
    "T": (28, 24, 0, 4, 0, 0, 0, 0, 0),
    "L": (7, 7, 0, 0, 0, 3, 3, 0, 0),
    "M": (17, 16, 1, 0, 0, 18, 18, 0, 0),
}
MENDED = {
    **GUARDED,
    "F": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "H": (24, 24, 0, 0, 0, 6, 6, 0, 0),
    "F2": (36, 33, 0, 3, 0, 0, 0, 0, 0),
    "P": (44, 44, 0, 0, 0, 8, 8, 0, 0),
    "Q": (30, 28, 0, 2, 0, 4, 4, 0, 0),
    "R": (42, 42, 0, 0, 0, 8, 8, 0, 0),
    "S": (42, 41, 0, 1, 0, 8, 8, 0, 0),
}
COMPARED = tuple(GUARDED)
# The figures above are those of the comparison of one call. The chosen checks add the second look
# at a difference where a call is left; its replies are saved for the plans whose rendering under
# "own" is that of the later requests, and in set F2 it admits two right plans the comparison
# refused (F2a-9, F2c-1), on the first reply and on the reply of a question that took no turn.
COMPARED_ONCE = Checks(cover=ONE_CALL.cover, same=True)
LOOKED_AGAIN = {"F2": (36, 33, 0, 3, 0, 0, 0, 0, 0)}
LOOKED_AGAIN_MENDED = {"F2": (36, 35, 0, 1, 0, 0, 0, 0, 0)}
# Every plan that gave a figure where the recorded truth gives another, or where the fact is
# recorded as absent, and whether the rules of the one call refuse it.
WRONG = {
    "E93-5": True,
    "F52b-4": True,
    "Y52-14": True,
    "F2c-9": True,
    "S1-20": False,
    "M3-10": False,
    "W51-20": False,
}
# Of those the rules let pass, the ones the comparison call refuses.
COMPARISON_REFUSES = ("S1-20",)
# Every question whose first reply went back to the model once, with what the reply to that turn
# is.
INVALID = ("F53b-1", "H53a-2", "K51a-4", "F2c-6", "P1-4", "R2-25", "S2-11", "T-10")
REFUSED_BY_A_RULE = ("E93-5", "F52b-4", "Y52-14", "F2c-9", "Q-7", "Q-9", "Q-11", "Q-16")
REPAIRED = {
    "E93-5": "plan",
    "F52b-4": "exact",
    "F53b-1": "exact",
    "H53a-2": "exact",
    "K51a-4": "exact",
    "Y52-14": "exact",
    "F2c-6": "exact",
    "F2c-9": "exact",
    "P1-4": "exact",
    "Q-7": "exact",
    "Q-9": "exact",
    "Q-11": "exact",
    "Q-16": "exact",
    "R2-25": "exact",
    "S2-11": "exact",
    "T-10": "invalid",
}


@cache
def rows(name: str, repair: bool = False) -> tuple[Row, ...]:
    return tuple(measure(case, SAVED, repair=repair, naming="own") for case in sets()[name])


@pytest.mark.parametrize("name", list(UNGUARDED))
def test_the_figures_of_a_set_without_a_check_and_with_the_checks(name: str) -> None:
    found, mended = list(rows(name)), list(rows(name, True))
    assert all(row.outcome != "none" for row in found), "a draft reply is not saved"
    assert tuple(tally(found, Checks())[k] for k in ORDER) == UNGUARDED[name]
    assert tuple(tally(found, ONE_CALL)[k] for k in ORDER) == ONE[name]
    assert tuple(tally(mended, ONE_CALL)[k] for k in ORDER) == ONE_MENDED[name]
    if name in COMPARED:
        assert all(row.same is not None for row in (*found, *mended) if _passes(row))
        assert tuple(tally(found, COMPARED_ONCE)[k] for k in ORDER) == GUARDED[name]
        assert tuple(tally(mended, COMPARED_ONCE)[k] for k in ORDER) == MENDED[name]
        chosen = tuple(tally(found, CHOSEN)[k] for k in ORDER)
        assert chosen == LOOKED_AGAIN.get(name, GUARDED[name])
        chosen_mended = tuple(tally(mended, CHOSEN)[k] for k in ORDER)
        assert chosen_mended == LOOKED_AGAIN_MENDED.get(name, MENDED[name])


def _passes(row: Row) -> bool:
    """Whether a row holds a plan that the rules of the one call let pass."""
    return row.outcome in ("exact", "vacuous", "wrong", "plan") and not refused(row, ONE_CALL)


def test_every_wrong_figure_is_listed_with_what_the_checks_do_to_it() -> None:
    found = {row.key: row for name in UNGUARDED for row in rows(name) if row.outcome in ("wrong", "plan")}
    assert {key: refused(row, ONE_CALL) for key, row in found.items()} == WRONG
    passed = [key for key, row in found.items() if not refused(row, ONE_CALL)]
    assert tuple(key for key in passed if refused(found[key], CHOSEN)) == COMPARISON_REFUSES


def test_the_repair_turn_follows_an_invalid_reply_or_a_refusal_by_a_rule_and_nothing_else() -> None:
    first = {row.key: row for name in UNGUARDED for row in rows(name)}
    mended = {row.key: row for name in UNGUARDED for row in rows(name, True) if row.repaired}
    assert {key: row.outcome for key, row in mended.items()} == REPAIRED
    assert tuple(key for key, row in first.items() if row.outcome == "invalid") == INVALID
    rules = tuple(rule + ":" for rule in ONE_CALL.cover)
    held = tuple(key for key, row in first.items() if any(w.startswith(rules) for w in row.cover))
    assert held == REFUSED_BY_A_RULE
    assert sorted(mended) == sorted((*INVALID, *REFUSED_BY_A_RULE))
    # No repaired plan gives a wrong figure, and the one that calculates on an absent fact is
    # refused again by the same rule.
    assert not any(row.outcome == "wrong" for row in mended.values())
    assert [key for key, row in mended.items() if row.outcome == "plan"] == ["E93-5"]
    assert refused(mended["E93-5"], ONE_CALL)


def test_the_one_run_of_set_s_is_the_one_recorded() -> None:
    found, mended = list(rows("S")), list(rows("S", True))
    for label, counts in (
        ("no check", tally(found, Checks())),
        ("one call", tally(found, ONE_CALL)),
        ("one call and repair", tally(mended, ONE_CALL)),
        ("chosen", tally(found, CHOSEN)),
        ("chosen and repair", tally(mended, CHOSEN)),
    ):
        assert tuple(counts[k] for k in ORDER) == FIRST_RUN[label]
    assert [row.key for row in found if row.outcome == "invalid"] == ["S2-11"]
    assert not any(row.outcome == "vacuous" for row in found)


def test_no_calculation_of_any_set_is_answered_with_a_missing_fact() -> None:
    for table in (UNGUARDED, ONE, ONE_MENDED, GUARDED, MENDED):
        assert sum(table[name][4] for name in table) == 0
    development = [name for name in UNGUARDED if name != "S"]
    compared = [name for name in COMPARED if name != "S"]
    for table, names, figures in (
        (UNGUARDED, development, (562, 550, 4, 8, 0, 223, 221, 0, 2)),
        (ONE, development, (562, 546, 1, 15, 0, 223, 221, 1, 1)),
        (ONE_MENDED, development, (562, 559, 1, 2, 0, 223, 221, 1, 1)),
        (ONE_MENDED, compared, (288, 285, 1, 2, 0, 62, 61, 1, 0)),
        (GUARDED, compared, (288, 266, 1, 21, 0, 62, 61, 1, 0)),
        (MENDED, compared, (288, 277, 1, 10, 0, 62, 61, 1, 0)),
    ):
        assert tuple(sum(table[name][i] for name in names) for i in range(9)) == figures


@pytest.mark.parametrize(
    ("name", "repair"), [("P", False), ("F2", False), ("M", False), ("Q", True), ("R", True), ("S", True)]
)
def test_the_path_decides_as_the_measurement_counts(name: str, repair: bool) -> None:
    path = Path(SAVED, CHOSEN, repair=repair, naming="own")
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
    # The module drafts under the present request, "algebra"; this question is drafted under it.
    # The plan drafted for G9-3 crosses a step of the data with itself, grouped on no column: the
    # target writes each row's count of the rows it pairs with.
    crossed = next(c for c in SET_G9 if c.key == "G9-3")
    release = RELEASES[crossed.release]
    body = span_draft_path.request(crossed.question, release)
    decision = span_draft_path.decide(crossed.question, SAVED(body), release)
    assert decision.kind == "sql" and judge(decision.sql or "", crossed) == "exact"
    # The plan drafted for G4-11 crosses the data with the listed wings: the target writes it, and
    # the rule groups refuses it by name.
    refused = next(c for c in SET_G4 if c.key == "G4-11")
    release = RELEASES[refused.release]
    body = span_draft_path.request(refused.question, release)
    held = span_draft_path._SAVED.outcome(refused.question, SAVED(body), release)
    assert held.kind == "refused" and held.reasons[0].startswith("groups: ")
    # The plan drafted for G5-7 keeps rows by a semi join on a span of days after other rows of the
    # same work order: the target writes it as a frame of days.
    spanned = next(c for c in SET_G5 if c.key == "G5-7")
    release = RELEASES[spanned.release]
    body = span_draft_path.request(spanned.question, release)
    decision = span_draft_path.decide(spanned.question, SAVED(body), release)
    assert decision.kind == "sql" and judge(decision.sql or "", spanned) == "exact"
    case = next(c for c in sets()["G2"] if c.key == "G2-1")
    release = RELEASES[case.release]
    assert span_draft_path.kind(case.question, release) == "draft"
    body = span_draft_path.request(case.question, release)
    assert body["messages"][1]["content"].endswith(case.question)
    assert "portable_" not in str(body)
    assert '{"list": "places"}' in body["messages"][0]["content"]
    decision = span_draft_path.decide(case.question, SAVED(body), release)
    assert decision.kind == "sql" and judge(decision.sql or "", case) == "exact"
    audit = span_draft_path.audit(case.question, release)
    assert audit["route"] == "draft" and audit["reply"] == "sql"
    assert audit["checks"] == [
        "cover:invented",
        "cover:dated",
        "cover:direction",
        "cover:ends",
        "cover:left_out",
        "cover:pairs",
        "cover:repeated",
        "cover:one_row",
        "cover:nothing",
        "cover:groups",
        "cover:negative",
        "cover:spread",
        "cover:months",
        "cover:backward",
        "cover:shifted",
        "cover:years",
        "same",
    ]
    # A path with the repair turn reads a first reply that is invalid again. The first reply is the
    # one drafted for this question under "records"; the turn is that of "periods".
    mended = next(c for c in sets()["O2"] if c.key == "O2-12")
    release = RELEASES[mended.release]
    first = SAVED(span_draft_prompt.draft(mended.question, release, naming="records"))
    assert Path(SAVED, CHOSEN, naming="periods").decide(mended.question, first, release).kind == "invalid"
    decision = Path(SAVED, CHOSEN, repair=True, naming="periods").decide(mended.question, first, release)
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
    decision = Path(SAVED, Checks(), naming="periods").decide(
        "How many treatments are there?", payload(raw), release
    )
    assert decision.kind == "invalid" and decision.sql is None and not decision.missing


def test_a_reply_cut_short_or_of_another_shape_is_incomplete() -> None:
    release = RELEASES["textile"]
    path = Path(SAVED, Checks(), naming="periods")
    cut = payload('{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}')
    cut["choices"][0]["finish_reason"] = "length"
    for response in (None, {}, {"choices": []}, cut, "text"):
        assert path.decide("How many treatments are there?", response, release).kind == "incomplete"


def test_a_check_without_a_saved_reply_refuses() -> None:
    release = RELEASES["textile"]
    question = "How many treatments are there, counted for this test only?"
    reply = payload('{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}')
    assert Path(SAVED, Checks(), naming="periods").decide(question, reply, release).kind == "sql"
    held = Path(SAVED, CHOSEN, naming="periods").decide(question, reply, release)
    assert held.kind == "blocked" and held.attempted and held.sql is None
    assert (
        Path(lambda body: None, Checks(second=True), naming="periods").decide(question, reply, release).kind
        == "blocked"
    )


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
    assert (
        Path(says('{"same": true}'), only_same, naming="periods").decide(question, reply, release).kind
        == "sql"
    )
    assert "portable_" not in seen[0] and "the number of rows" in seen[0] and question in seen[0]
    differs = '{"same": false, "difference": "it counts rows of every process"}'
    assert Path(says(differs), only_same, naming="periods").decide(question, reply, release).kind == "blocked"
    assert Path(says("yes"), only_same, naming="periods").decide(question, reply, release).kind == "blocked"
    assert (
        Path(says('{"same": true, "note": "x"}'), only_same, naming="periods")
        .decide(question, reply, release)
        .kind
        == "blocked"
    )


VALID = '{"plan": {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}}'
NESTED = '{"plan": {"steps": []}, "answer": ["from", "rows", ["count"]], "empty": 0}'


def test_the_checks_the_platform_computes_itself_call_no_model() -> None:
    release = RELEASES["textile"]

    def never(body: dict) -> dict:
        raise AssertionError("a model call")

    path = Path(never, ONE_CALL, naming="periods")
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

    assert (
        Path(answers(VALID), Checks(), naming="periods").decide(question, payload(NESTED), release).kind
        == "invalid"
    )
    assert not seen
    mended = Path(answers(VALID), Checks(), repair=True, naming="periods").decide(
        question, payload(NESTED), release
    )
    assert mended.kind == "sql" and len(seen) == 1
    turn = seen[0]["messages"]
    assert turn[:2] == Path(answers(VALID), Checks(), naming="periods").request(question, release)["messages"]
    assert turn[2] == dict(role="assistant", content=NESTED)
    assert turn[3]["role"] == "user" and "not one of the three forms" in turn[3]["content"]
    assert "(found: answer, empty, plan)" in turn[3]["content"]
    # The reply to the turn is read exactly as a first one, and there is no second turn.
    for again in (NESTED, "SELECT 1", '{"plan": {"steps": [], "answer": 1.5}}'):
        seen.clear()
        held = Path(answers(again), Checks(), repair=True, naming="periods").decide(
            question, payload(NESTED), release
        )
        assert held.kind == "invalid" and held.sql is None and len(seen) == 1
    assert Path(answers(None), Checks(), repair=True, naming="periods").decide(
        question, payload(NESTED), release
    ).kind == ("invalid")
    named = Path(answers('{"missing": "the shift"}'), Checks(), repair=True, naming="periods").decide(
        question, payload(NESTED), release
    )
    # Under "facts" the name is trimmed of its leading determiner.
    assert named.kind == "gap" and named.missing == ("shift",)
    # A reply the platform can use is never sent back.
    seen.clear()
    assert (
        Path(answers(NESTED), Checks(), repair=True, naming="periods")
        .decide(question, payload(VALID), release)
        .kind
        == "sql"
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

    assert (
        Path(model, ONE_CALL, naming="periods").decide(question, payload(written), release).kind == "blocked"
    )
    assert not seen
    mended = Path(model, ONE_CALL, repair=True, naming="periods").decide(question, payload(written), release)
    assert mended.kind == "sql" and "DATE_ADD('day', (0 - 29), CAST('2025-06-30' AS DATE))" in (
        mended.sql or ""
    )
    assert len(seen) == 1 and "the plan writes the day 2025-06-01" in seen[0]
    # A plan that a rule still refuses after the turn stays refused.
    seen.clear()
    held = Path(lambda body: payload(written), ONE_CALL, repair=True, naming="periods").decide(
        question, payload(written), release
    )
    assert held.kind == "blocked" and held.sql is None
