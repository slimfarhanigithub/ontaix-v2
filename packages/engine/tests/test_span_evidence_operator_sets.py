"""The candidate path with word-level operators on the development sets A to J.

`span_evidence_operator_choice.read` is the candidate reader, and where that lists nothing the
plans its operators give. Every question of the ten development sets is read both ways and judged
as the candidate reader's tests judge: the reference query of the question and each listed
statement run on the same generated populations, and a plan is exact when it agrees on every one.

What is asserted:

    before and after    the row of each set by the candidate reader alone, and with the operators
    kept                a list the candidate reader gives is the list with the operators too
    gained              each question the operators list where the candidate reader lists nothing,
                        with the operators read and the words they consumed
    no wrong-only list  no list holds only wrong plans, on any set
    absent facts        no calculation is offered for any absent-fact question of any set

The sets were read while the operators were written, so the rows after are no measure of unseen
questions.
"""

from __future__ import annotations

from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, SETS, Case, population
from tests.test_span_evidence_choice import SET_H, measured, reference
from tests.test_span_evidence_choice_set_i import SET_I
from tests.test_span_evidence_choice_set_j import SET_J
from trial import span_evidence_choice, span_evidence_operator_choice
from trial.span_staged_eval import execute, run

ALL_SETS: dict[str, tuple[Case, ...]] = {
    **{name: tuple(cases) for name, cases in SETS.items()},
    "H": tuple(SET_H),
    "I": tuple(SET_I),
    "J": tuple(SET_J),
}
CALCULATIONS = [c for cases in ALL_SETS.values() for c in cases if c.kind != "absent"]
ABSENT = [c for cases in ALL_SETS.values() for c in cases if c.kind == "absent"]


@cache
def operated(case: Case) -> tuple[str, int, int, int]:
    """(stage, plans listed, exact, wrong) of one calculation read with the operators. A plan is
    exact when it agrees with the reference query on every population and the populations give
    more than one figure."""
    r = RELEASES[case.release]
    found = span_evidence_operator_choice.read(case.question, r).choice
    judged = reference(case)
    agree = [True] * len(found.options)
    truth: list[int] = []
    for seed in SEEDS:
        details, parents = population(judged, seed)
        want = int(run(judged.reference, r, details, parents))  # type: ignore[call-overload]
        truth.append(want)
        for i, option in enumerate(found.options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    exact = sum(agree) if len(set(truth)) > 1 else 0
    return found.stage, len(agree), exact, len(agree) - exact


def before(cases: tuple[Case, ...]) -> dict[str, int]:
    """The row of a set by the candidate reader alone."""
    rows = [measured(c) for c in cases if c.kind != "absent"]
    return dict(
        calculations=len(rows),
        strict_exact=sum(1 for m in rows if m.strict in ("single", "several") and m.hit),
        listed=sum(1 for m in rows if m.exact + m.wrong),
        correct_listed=sum(m.hit for m in rows),
        wrong_only=sum(m.trap for m in rows),
    )


def after(cases: tuple[Case, ...]) -> dict[str, int]:
    """The row of a set with the operators."""
    rows = [(measured(c), operated(c)) for c in cases if c.kind != "absent"]
    return dict(
        calculations=len(rows),
        strict_exact=sum(1 for m, _ in rows if m.strict in ("single", "several") and m.hit),
        listed=sum(1 for _, (_, listed, _, _) in rows if listed),
        correct_listed=sum(1 for _, (_, _, exact, _) in rows if exact),
        wrong_only=sum(1 for _, (_, listed, exact, _) in rows if listed and not exact),
    )


BEFORE: dict[str, dict[str, int]] = {
    "A": {"calculations": 12, "strict_exact": 11, "listed": 11, "correct_listed": 11, "wrong_only": 0},
    "B": {"calculations": 12, "strict_exact": 8, "listed": 8, "correct_listed": 8, "wrong_only": 0},
    "C": {"calculations": 12, "strict_exact": 10, "listed": 10, "correct_listed": 10, "wrong_only": 0},
    "D": {"calculations": 12, "strict_exact": 7, "listed": 7, "correct_listed": 7, "wrong_only": 0},
    "E": {"calculations": 12, "strict_exact": 10, "listed": 10, "correct_listed": 10, "wrong_only": 0},
    "F": {"calculations": 24, "strict_exact": 6, "listed": 10, "correct_listed": 10, "wrong_only": 0},
    "G": {"calculations": 12, "strict_exact": 1, "listed": 2, "correct_listed": 2, "wrong_only": 0},
    "H": {"calculations": 24, "strict_exact": 8, "listed": 14, "correct_listed": 14, "wrong_only": 0},
    "I": {"calculations": 24, "strict_exact": 1, "listed": 18, "correct_listed": 18, "wrong_only": 0},
    "J": {"calculations": 24, "strict_exact": 3, "listed": 5, "correct_listed": 5, "wrong_only": 0},
}
AFTER: dict[str, dict[str, int]] = {
    "A": {"calculations": 12, "strict_exact": 11, "listed": 11, "correct_listed": 11, "wrong_only": 0},
    "B": {"calculations": 12, "strict_exact": 8, "listed": 8, "correct_listed": 8, "wrong_only": 0},
    "C": {"calculations": 12, "strict_exact": 10, "listed": 10, "correct_listed": 10, "wrong_only": 0},
    "D": {"calculations": 12, "strict_exact": 7, "listed": 7, "correct_listed": 7, "wrong_only": 0},
    "E": {"calculations": 12, "strict_exact": 10, "listed": 10, "correct_listed": 10, "wrong_only": 0},
    "F": {"calculations": 24, "strict_exact": 6, "listed": 10, "correct_listed": 10, "wrong_only": 0},
    "G": {"calculations": 12, "strict_exact": 1, "listed": 2, "correct_listed": 2, "wrong_only": 0},
    "H": {"calculations": 24, "strict_exact": 8, "listed": 18, "correct_listed": 18, "wrong_only": 0},
    "I": {"calculations": 24, "strict_exact": 1, "listed": 18, "correct_listed": 18, "wrong_only": 0},
    "J": {"calculations": 24, "strict_exact": 3, "listed": 13, "correct_listed": 13, "wrong_only": 0},
}
# The questions the operators list where the candidate reader lists nothing: plans listed, exact
# ones, the operators read and the words they consumed.
GAINED: dict[str, tuple[int, int, tuple[str, ...], tuple[str, ...]]] = {
    "H51b-2": (1, 1, ("quantifier",), ("every",)),
    "H51b-4": (
        1,
        1,
        ("absent",),
        ("a", "batch", "with", "no", "treatments", "in", "year", "is", "not", "kept"),
    ),
    "H52a-4": (
        1,
        1,
        ("edge",),
        (
            "a",
            "work order",
            "whose",
            "total",
            "equals",
            "its",
            "authorised",
            "amount",
            "does",
            "not",
            "count",
        ),
    ),
    "H52b-4": (
        1,
        1,
        ("absent",),
        ("work orders", "with", "no", "operation", "are", "left", "out", "at", "the", "first", "step"),
    ),
    "J51a-1": (1, 1, ("sign",), ("so", "they", "never", "pass", "the", "cost", "test")),
    "J51b-2": (1, 1, ("comparison",), ("compare",)),
    "J52a-1": (
        1,
        1,
        ("sign",),
        ("are", "never", "above", "the", "limit", "so", "they", "drop", "out", "on", "their", "own"),
    ),
    "J52b-1": (
        1,
        1,
        ("sign", "threshold", "sign", "concession", "quantifier", "likeness"),
        (
            "strictly",
            "above",
            "25000",
            "so",
            "they",
            "fall",
            "out",
            "naturally",
            "operations",
            "that",
            "look",
            "like",
            "duplicates",
            "each",
            "count",
            "separately",
            "same",
            "work order",
        ),
    ),
    "J53a-1": (1, 1, ("threshold",), ("so", "only", "41", "and", "above")),
    "J53a-2": (1, 1, ("quantifier",), ("each",)),
    "J53a-4": (1, 1, ("quantifier",), ("every",)),
    "J53b-4": (1, 1, ("concession",), ("even", "if", "it", "looks", "like", "a", "duplicate")),
}


@pytest.mark.parametrize("name", sorted(ALL_SETS))
def test_the_row_of_a_set_before_the_operators_is_as_recorded(name: str) -> None:
    assert before(ALL_SETS[name]) == BEFORE[name]


@pytest.mark.parametrize("name", sorted(ALL_SETS))
def test_the_row_of_a_set_with_the_operators_is_as_recorded(name: str) -> None:
    assert after(ALL_SETS[name]) == AFTER[name]


@pytest.mark.parametrize("case", CALCULATIONS, ids=[c.key for c in CALCULATIONS])
def test_a_list_of_the_candidate_reader_is_kept(case: Case) -> None:
    r = RELEASES[case.release]
    base = span_evidence_choice.read(case.question, r)
    if base.options:
        assert span_evidence_operator_choice.read(case.question, r).choice == base


def test_the_questions_gained_are_as_recorded() -> None:
    gained = {}
    for case in CALCULATIONS:
        r = RELEASES[case.release]
        found = span_evidence_operator_choice.read(case.question, r)
        if found.choice.options and not span_evidence_choice.read(case.question, r).options:
            _, listed, exact, _ = operated(case)
            gained[case.key] = (listed, exact, found.operators, found.words)
    assert gained == GAINED


def test_no_list_holds_only_wrong_plans() -> None:
    assert [c.key for c in CALCULATIONS if operated(c)[1] and not operated(c)[2]] == []


@pytest.mark.parametrize("case", ABSENT, ids=[c.key for c in ABSENT])
def test_an_absent_fact_question_is_offered_no_calculation(case: Case) -> None:
    found = span_evidence_operator_choice.read(case.question, RELEASES[case.release])
    assert not found.choice.options, case.key
