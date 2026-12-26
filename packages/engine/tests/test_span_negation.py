"""Negative scope over day domains and conjunctions, and day eligibility of signed peaks.

Questions are invented for QA (my own wordings) over the weather fixture. Every wrong plan is
evaluated on directed rows (negative amounts, sparse days) where it gives another number than
the question asks, then refused by the shared guard on every route: span options, inherited and
built choices, a decided reply, and a written program through span_path.check.
"""

import pytest

from tests.test_span_normal import _admitted, _blocked, _state
from trial import span_chart, span_path, stage_path
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_eval import evaluate, row
from trial.span_guard import violations
from trial.span_invariants import (
    negated_conjunction,
    negated_daily,
    signed_peak_broken,
    signed_peak_scope,
)
from trial.span_normal import wording

D, W = _state("D"), _state("W")
RIDGE = ["eq", "area", ["place", "Ridge"]]


def _tokens(q: str, r) -> list[str]:
    return stage_path._tokens(wording(q, r), r)


def _and(*items: list) -> list:
    return ["and", *items]


def _entities(outs: dict, cond: list, keys: list[str] | None = None) -> dict:
    return dict(steps=[["group", keys or ["entity"], outs], ["filter", cond]], result=["distinct", "entity"])


_DAILY_TEXT = "group entity+day; qualify n1(rows(p1)); report distinct(entity)"

# 1. A negative over a daily existential.

_NEVER_ROWS = [
    row("s1", 1, "D"),
    row("s1", 1, "D"),
    row("s1", 2, "D"),  # two on Monday, one on Tuesday: fails "never fewer than two in a day"
    *(row("s2", d, "D") for d in (1, 1, 2, 2)),  # two on each day: qualifies
    row("s3", 1, "D"),  # one: fails
]
NEGATED_DAY = (
    "How many weather stations never recorded fewer than two Drifts in a single day?",
    "How many weather stations never recorded fewer than two Drift checks on any one day?",
    "How many weather stations never had less than two Drift checks on a single day?",
    "How many weather stations did not record fewer than two Drift checks on any one day?",
)


@pytest.mark.parametrize("q", NEGATED_DAY)
def test_a_negated_daily_existential_is_refused_on_every_wire(q):
    r = binding(53)
    existential = _entities({"v0": ["count_if", D]}, ["ge", "v0", 2], ["entity", "day"])
    whole = _entities({"v0": ["count_if", D]}, ["ge", "v0", 2])
    assert evaluate(existential, _NEVER_ROWS) == 2 and evaluate(whole, _NEVER_ROWS) == 2  # right: 1
    assert negated_daily(_tokens(q, r))
    assert span_chart.read(q, r) is None and span_chart.refusal(q, r) == "negated-day"
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in (existential, whole):
        assert "unsupported:negated-day" in violations(q, r, plan) and _blocked(q, r, plan)
    found = span_path.check(q, _DAILY_TEXT, r)
    assert found["verdict"] != "admitted" and "typed" not in found


def test_the_positive_daily_and_the_plain_negative_readings_are_kept():
    r = binding(53)
    positive = "How many weather stations recorded at least two Drifts in a single day?"
    assert not negated_daily(_tokens(positive, r))
    admitted = _admitted(positive, r)
    assert admitted and all(evaluate(p, _NEVER_ROWS) == 2 for p in admitted)
    for q in (
        "How many weather stations never recorded a Leak check?",
        "How many weather stations recorded a Drift check not at Marsh on the same day?",
        "How many weather stations never recorded a Leak check, but recorded two or more Drift "
        "checks on a single day?",
    ):
        assert not negated_daily(_tokens(q, r)), q


_ANCHOR_ROWS = [
    row("s1", 1, "W"),
    row("s1", 1, "D"),
    row("s1", 2, "W"),  # Tuesday has a Leak and no Drift: qualifies
    row("s2", 1, "W"),
    row("s2", 1, "D"),  # its one Leak day also has a Drift: fails
    row("s3", 1, "D"),  # no Leak at all: fails
]


def test_an_absence_on_the_day_of_a_positive_event_is_kept_and_its_mutations_are_refused():
    r = binding(53)
    q = "How many weather stations recorded a Leak check and no Drift check on the same day?"
    assert not negated_daily(_tokens(q, r))
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _ANCHOR_ROWS) == 1 for p in admitted)
    for mutated in (
        # The verb's own negation reaches the day.
        "How many weather stations never recorded a Leak check and no Drift check on the same day?",
        "How many weather stations did not record a Leak check and no Drift check on the same day?",
        # No earlier positive event names the day.
        "How many weather stations recorded no Drift check on the same day?",
        "How many weather stations recorded no Leak check and no Drift check on the same day?",
        # A day of its own is a domain the absence ranges over.
        "How many weather stations recorded a Leak check and no Drift check on any one day?",
        "How many weather stations recorded a Leak check and no Drift check in a single day?",
    ):
        assert negated_daily(_tokens(mutated, r)), mutated
        assert _admitted(mutated, r) == [], mutated


# 2. A negative over a written conjunction.

_BOTH_DAY_ROWS = [
    row("s1", 1, "D"),
    row("s1", 1, "W"),
    row("s1", 2, "W"),  # both on Monday: fails
    row("s2", 1, "D"),
    row("s2", 2, "W"),  # never both on one day: qualifies
    row("s3", 1, "W"),  # a Leak only: qualifies
]
_BOTH_ROWS = [
    row("s1", 1, "D"),
    row("s1", 2, "W"),  # both: fails
    row("s2", 1, "W"),  # a Leak only: qualifies
    row("s3", 1, "D"),
    row("s3", 2, "D"),  # Drifts only: qualifies
    row("s4", 1, "V"),  # neither: qualifies
]


_DW = {"v0": ["count_if", D], "v1": ["count_if", W]}
_DAY_LEAK_NO_DRIFT = _entities(_DW, _and(["eq", "v0", 0], ["ge", "v1", 1]), ["entity", "day"])
_NEITHER = _entities(_DW, _and(["eq", "v0", 0], ["eq", "v1", 0]))
_BOTH = _entities(_DW, _and(["ge", "v0", 1], ["ge", "v1", 1]))
_STEM = "How many weather stations"


@pytest.mark.parametrize(
    "q,rows,right,plans",
    [
        (
            f"{_STEM} never recorded both a Drift check and a Leak check on the same day?",
            _BOTH_DAY_ROWS,
            2,
            (_DAY_LEAK_NO_DRIFT, _NEITHER),
        ),
        (
            f"{_STEM} did not record both a Drift check and a Leak check on any one day?",
            _BOTH_DAY_ROWS,
            2,
            (_DAY_LEAK_NO_DRIFT,),
        ),
        (
            f"{_STEM} never recorded both a Drift check and a Leak check?",
            _BOTH_ROWS,
            3,
            (_NEITHER, _BOTH),
        ),
    ],
)
def test_a_negated_conjunction_is_refused_on_every_wire(q, rows, right, plans):
    r = binding(53)
    assert negated_conjunction(_tokens(q, r))
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in plans:
        assert evaluate(plan, rows) != right
        broken = violations(q, r, plan)
        assert "unsupported:negated-conjunction" in broken and _blocked(q, r, plan)


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations had no Drift check and no Leak check?",
        "How many weather stations never recorded a Drift check but recorded a Leak check?",
        "How many weather stations recorded both a Drift check and a Leak check?",
        "How many weather stations without a Drift but at least one Leak?",
    ],
)
def test_independent_exclusions_contrasts_and_positive_conjunctions_are_kept(q):
    assert not negated_conjunction(_tokens(q, binding(53)))


# 3. Peaks of a signed total: the groups the maximum ranges over.

_SUM = ["sum", "cents"]


def _peak(steps_before: list, outs: dict, between: list, peaked: str) -> dict:
    return dict(
        steps=[*steps_before, ["group", ["day"], outs], *between, ["group", [], {"vp": ["max", peaked]}]],
        result=["sum", "vp"],
    )


_ELIGIBLE_ROWS = [
    row("s1", 1, "V", "Ridge", cents=-50),
    row("s2", 1, "V", "Marsh", cents=100),  # day 1: -50 at Ridge
    row("s1", 2, "V", "Marsh", cents=30),  # day 2: no check at Ridge
]
_RIDGE_SUM = ["sum", ["if", RIDGE, "cents", 0]]
SCOPED = "What was the highest total adjustment at Ridge on a day with at least one check at Ridge?"


def test_an_explicit_day_condition_is_the_exact_eligibility_of_the_peak():
    r = binding(53)
    good = (
        _peak([["filter", RIDGE]], {"v0": _SUM}, [], "v0"),
        _peak([], {"v0": _RIDGE_SUM, "v1": ["count_if", RIDGE]}, [["filter", ["ge", "v1", 1]]], "v0"),
        _peak([["filter", RIDGE]], {"v0": _SUM, "v1": ["count"]}, [["filter", ["ge", "v1", 1]]], "v0"),
        _peak(
            [["filter", RIDGE]], {"v0": _SUM, "v1": ["count_if", RIDGE]}, [["filter", ["gt", "v1", 0]]], "v0"
        ),
    )
    wrong = (
        _peak([], {"v0": _RIDGE_SUM, "v1": ["count"]}, [["filter", ["ge", "v1", 1]]], "v0"),  # every day
        _peak([], {"v0": _RIDGE_SUM}, [], "v0"),  # zero-padded days
        _peak([], {"v0": _RIDGE_SUM, "v1": ["count_if", RIDGE]}, [["filter", ["ge", "v1", 2]]], "v0"),
    )
    t = _tokens(SCOPED, r)
    assert not signed_peak_scope(t)
    for plan in good:
        assert evaluate(plan, _ELIGIBLE_ROWS) == -50 and not signed_peak_broken(t, plan, r)
    for plan in wrong:
        assert signed_peak_broken(t, plan, r)
        assert "peak-eligibility" in violations(SCOPED, r, plan) and _blocked(SCOPED, r, plan)
    assert evaluate(wrong[0], _ELIGIBLE_ROWS) == 0 and evaluate(wrong[1], _ELIGIBLE_ROWS) == 0
    admitted = _admitted(SCOPED, r)
    assert admitted and all(evaluate(p, _ELIGIBLE_ROWS) == -50 for p in admitted)


@pytest.mark.parametrize(
    "q,pred",
    [
        ("What was the highest total adjustment of Drift checks on any one day?", D),
        ("What was the highest total adjustment at Ridge in a single day?", RIDGE),
        ("What was the highest total adjustment of Leaks recorded on a single day?", W),
    ],
)
def test_an_unresolved_day_eligibility_is_refused_on_every_wire(q, pred):
    r = binding(53)
    rows = [
        row("s1", 1, "D" if pred == D else "W", "Ridge", cents=-50),
        row("s1", 2, "V", "Marsh", cents=40),  # a day without the condition: zero or no total
    ]
    if pred == RIDGE:
        rows = [row("s1", 1, "V", "Ridge", cents=-50), row("s1", 2, "V", "Marsh", cents=40)]
    filtered = _peak([["filter", pred]], {"v0": _SUM}, [], "v0")
    padded = _peak([], {"v0": ["sum", ["if", pred, "cents", 0]]}, [], "v0")
    assert evaluate(filtered, rows) == -50 and evaluate(padded, rows) == 0
    assert signed_peak_scope(_tokens(q, r))
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in (filtered, padded):
        assert "unsupported:signed-peak-scope" in violations(q, r, plan) and _blocked(q, r, plan)


def test_an_unfiltered_signed_peak_is_kept():
    r = binding(53)
    q = "What was the highest total adjustment recorded on a single day?"
    rows = [row("s1", 1, "V", cents=-50), row("s2", 1, "V", cents=-20), row("s1", 2, "V", cents=-10)]
    right = _peak([], {"v0": _SUM}, [], "v0")
    t = _tokens(q, r)
    assert not signed_peak_scope(t) and not signed_peak_broken(t, right, r)
    assert evaluate(right, rows) == -10
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == -10 for p in admitted)
    filtered = _peak([["filter", D]], {"v0": _SUM}, [], "v0")
    assert signed_peak_broken(t, filtered, r) and _blocked(q, r, filtered)
