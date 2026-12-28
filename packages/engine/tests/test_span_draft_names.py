"""The name of a missing fact on the drafting route: taken as words of the question, measured
against the names a reader registered from the question alone. Nothing here calls a model; a
reply that is not saved is no reply.

Two requests are measured. "own" asks for the fact as a short noun phrase and is the request of
every recorded run of `tests/test_span_draft_path.py`; "words" asks for the words the question
uses for the thing itself and is the route's present request. Under "words" every absent fact of
every set was drafted again, with the calculations of sets F to K, R, S, L and M, and set U.

Per set and per way of naming: absent facts, names written word for word in the question, names
the registry holds, names it does not hold, calculated, skipped. The ways: the name as drafted,
the words of the question the platform takes for it (the route), and those after one repair
turn on a name that is no phrase of the question (measured under "words" only; the route does
not take it).
"""

from __future__ import annotations

from functools import cache

import pytest
import sqlglot

from tests.span_draft_sets import NAME_WAYS, Row, measure, naming, reading, sets, tally, written
from tests.test_span_draft_registry import REGISTERED
from tests.test_span_draft_set_u import REGISTERED as REGISTERED_U
from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_admission
from trial.end_score import correct_gap
from trial.framework_compare import payload
from trial.portable_admission import screen
from trial.span_draft_model import Saved
from trial.span_draft_name import phrase
from trial.span_draft_path import ONE_CALL, Checks, Path
from trial.span_draft_prompt import Naming

SAVED = Saved()
ORDER = ("calc", "exact", "wrong", "unanswered", "false_missing")

NAMES_OWN = {
    "A": ((3, 1, 0, 3, 0, 0), (3, 2, 2, 1, 0, 0)),
    "B": ((3, 0, 0, 3, 0, 0), (3, 3, 3, 0, 0, 0)),
    "C": ((3, 1, 1, 2, 0, 0), (3, 3, 2, 1, 0, 0)),
    "D": ((3, 1, 0, 3, 0, 0), (3, 3, 1, 2, 0, 0)),
    "E": ((3, 0, 0, 2, 0, 1), (3, 2, 2, 0, 0, 1)),
    "F": ((6, 1, 1, 5, 0, 0), (6, 6, 6, 0, 0, 0)),
    "G": ((3, 0, 0, 3, 0, 0), (3, 3, 2, 1, 0, 0)),
    "H": ((6, 0, 1, 5, 0, 0), (6, 6, 4, 2, 0, 0)),
    "I": ((6, 0, 0, 6, 0, 0), (6, 6, 4, 2, 0, 0)),
    "J": ((6, 1, 0, 6, 0, 0), (6, 6, 5, 1, 0, 0)),
    "K": ((6, 2, 2, 4, 0, 0), (6, 6, 5, 1, 0, 0)),
    "N": ((8, 2, 1, 7, 0, 0), (8, 8, 6, 2, 0, 0)),
    "P": ((8, 2, 1, 7, 0, 0), (8, 8, 8, 0, 0, 0)),
    "Q": ((4, 0, 0, 4, 0, 0), (4, 4, 0, 4, 0, 0)),
    "R": ((8, 1, 1, 7, 0, 0), (8, 7, 4, 4, 0, 0)),
    "S": ((8, 2, 1, 7, 0, 0), (8, 6, 7, 1, 0, 0)),
    "L": ((3, 1, 1, 2, 0, 0), (3, 2, 2, 1, 0, 0)),
    "M": ((18, 0, 1, 17, 0, 0), (18, 18, 14, 4, 0, 0)),
    "W": ((90, 4, 3, 86, 1, 0), (90, 86, 47, 42, 1, 0)),
    "V2": ((36, 1, 0, 36, 0, 0), (36, 32, 20, 16, 0, 0)),
}
NAMES_WORDS = {
    "A": ((3, 3, 1, 2, 0, 0), (3, 3, 1, 2, 0, 0), (3, 3, 1, 2, 0, 0)),
    "B": ((3, 3, 2, 1, 0, 0), (3, 3, 3, 0, 0, 0), (3, 3, 3, 0, 0, 0)),
    "C": ((3, 3, 1, 2, 0, 0), (3, 3, 2, 1, 0, 0), (3, 3, 2, 1, 0, 0)),
    "D": ((3, 3, 0, 3, 0, 0), (3, 3, 0, 3, 0, 0), (3, 3, 0, 3, 0, 0)),
    "E": ((3, 2, 1, 1, 0, 1), (3, 2, 1, 1, 0, 1), (3, 2, 1, 1, 0, 1)),
    "F": ((6, 6, 5, 1, 0, 0), (6, 6, 5, 1, 0, 0), (6, 6, 5, 1, 0, 0)),
    "G": ((3, 3, 2, 1, 0, 0), (3, 3, 2, 1, 0, 0), (3, 3, 2, 1, 0, 0)),
    "H": ((6, 6, 3, 3, 0, 0), (6, 6, 4, 2, 0, 0), (6, 6, 4, 2, 0, 0)),
    "I": ((6, 6, 6, 0, 0, 0), (6, 6, 6, 0, 0, 0), (6, 6, 6, 0, 0, 0)),
    "J": ((6, 5, 4, 2, 0, 0), (6, 6, 4, 2, 0, 0), (6, 6, 4, 2, 0, 0)),
    "K": ((6, 6, 5, 1, 0, 0), (6, 6, 5, 1, 0, 0), (6, 6, 5, 1, 0, 0)),
    "N": ((8, 8, 7, 1, 0, 0), (8, 8, 7, 1, 0, 0), (8, 8, 7, 1, 0, 0)),
    "P": ((8, 8, 7, 1, 0, 0), (8, 8, 7, 1, 0, 0), (8, 8, 7, 1, 0, 0)),
    "Q": ((4, 2, 2, 2, 0, 0), (4, 2, 2, 2, 0, 0), (4, 4, 0, 4, 0, 0)),
    "R": ((8, 6, 5, 3, 0, 0), (8, 7, 5, 3, 0, 0), (8, 8, 4, 4, 0, 0)),
    "S": ((8, 6, 3, 5, 0, 0), (8, 7, 5, 3, 0, 0), (8, 7, 5, 3, 0, 0)),
    "L": ((3, 3, 2, 1, 0, 0), (3, 3, 2, 1, 0, 0), (3, 3, 2, 1, 0, 0)),
    "M": ((18, 17, 15, 3, 0, 0), (18, 18, 16, 2, 0, 0), (18, 18, 16, 2, 0, 0)),
    "W": ((90, 86, 45, 44, 1, 0), (90, 87, 55, 34, 1, 0), (90, 88, 55, 34, 1, 0)),
    "V2": ((36, 35, 26, 10, 0, 0), (36, 35, 28, 8, 0, 0), (36, 36, 28, 8, 0, 0)),
    # Set U was first measured with the words of a name read without their possessive and with
    # "time of day" cut to "time": (20, 18, 19, 1, 0, 0) for the route, (20, 20, 17, 3, 0, 0)
    # with the turn. Both readings were corrected after that run.
    "U": ((20, 17, 19, 1, 0, 0), (20, 18, 20, 0, 0, 0), (20, 20, 18, 2, 0, 0)),
}
# The calculations drafted under both requests, with the rules of the one call: calculations,
# exact, wrong, not answered, answered with a missing fact; first reply, then with the repair turn.
CALC_OWN = {
    "F": ((24, 22, 0, 2, 0), (24, 24, 0, 0, 0)),
    "G": ((12, 12, 0, 0, 0), (12, 12, 0, 0, 0)),
    "H": ((24, 23, 0, 1, 0), (24, 24, 0, 0, 0)),
    "I": ((24, 24, 0, 0, 0), (24, 24, 0, 0, 0)),
    "J": ((24, 24, 0, 0, 0), (24, 24, 0, 0, 0)),
    "K": ((24, 23, 0, 1, 0), (24, 24, 0, 0, 0)),
    "R": ((42, 40, 0, 2, 0), (42, 42, 0, 0, 0)),
    "S": ((42, 40, 1, 1, 0), (42, 41, 1, 0, 0)),
    "L": ((7, 7, 0, 0, 0), (7, 7, 0, 0, 0)),
    "M": ((17, 16, 1, 0, 0), (17, 16, 1, 0, 0)),
}
CALC_WORDS = {
    "F": ((24, 23, 0, 1, 0), (24, 23, 0, 1, 0)),
    "G": ((12, 11, 0, 1, 0), (12, 12, 0, 0, 0)),
    "H": ((24, 22, 0, 2, 0), (24, 23, 0, 1, 0)),
    "I": ((24, 24, 0, 0, 0), (24, 24, 0, 0, 0)),
    "J": ((24, 24, 0, 0, 0), (24, 24, 0, 0, 0)),
    "K": ((24, 24, 0, 0, 0), (24, 24, 0, 0, 0)),
    "R": ((42, 42, 0, 0, 0), (42, 42, 0, 0, 0)),
    "S": ((42, 39, 1, 2, 0), (42, 41, 1, 0, 0)),
    "L": ((7, 7, 0, 0, 0), (7, 7, 0, 0, 0)),
    "M": ((17, 17, 0, 0, 0), (17, 17, 0, 0, 0)),
    "U": ((20, 18, 0, 2, 0), (20, 20, 0, 0, 0)),
}


@cache
def rows(name: str, way: Naming, repair: bool = False) -> tuple[Row, ...]:
    return tuple(measure(case, SAVED, repair=repair, naming=way) for case in sets()[name])


def figures(name: str, way: Naming, how: str) -> tuple[int, ...]:
    counts = dict(absent=0, written=0, exact=0, other=0, calculated=0, skipped=0)
    for case, first, mended in zip(sets()[name], rows(name, way), rows(name, way, True), strict=True):
        if case.kind != "absent":
            continue
        verdict, given = naming(case, first, mended, how, SAVED, way)
        counts["absent"] += 1
        counts[verdict] += 1
        counts["written"] += written(case, given)
    return tuple(counts.values())


def test_every_absent_fact_has_names_registered_from_its_question() -> None:
    # The six absent facts of the fresh set F3 were measured for named or calculated only, with no
    # registry of names. Sets U and U2 hold their own registries.
    absent = [
        c.key
        for name, cases in sets().items()
        if name not in ("U", "F3", "U2")
        for c in cases
        if c.kind == "absent"
    ]
    assert sorted(REGISTERED) == sorted(absent) and len(absent) == 231
    assert sorted(REGISTERED_U) == sorted(c.key for c in sets()["U"] if c.kind == "absent")
    for names in (*REGISTERED.values(), *REGISTERED_U.values()):
        assert names and all(n.strip() and not any(ch.isdigit() for ch in n) for n in names)


@pytest.mark.parametrize("name", list(NAMES_OWN))
def test_the_names_of_the_request_in_the_model_s_own_words(name: str) -> None:
    assert tuple(figures(name, "own", how) for how in NAME_WAYS[:2]) == NAMES_OWN[name]


@pytest.mark.parametrize("name", list(NAMES_WORDS))
def test_the_names_of_the_request_in_the_words_of_the_question(name: str) -> None:
    assert all(row.outcome != "none" for row in rows(name, "words") if row.kind == "absent")
    assert tuple(figures(name, "words", how) for how in NAME_WAYS) == NAMES_WORDS[name]


@pytest.mark.parametrize("name", list(CALC_WORDS))
def test_the_calculations_drafted_under_both_requests(name: str) -> None:
    for way, table in (("own", CALC_OWN), ("words", CALC_WORDS)):
        if name not in table:
            continue
        first, mended = list(rows(name, way)), list(rows(name, way, True))  # type: ignore[arg-type]
        assert all(row.outcome != "none" for row in first)
        found = tuple(tally(first, ONE_CALL)[k] for k in ORDER)
        repaired = tuple(tally(mended, ONE_CALL)[k] for k in ORDER)
        assert (found, repaired) == table[name]


def test_no_calculation_is_named_missing_and_no_named_fact_is_calculated_by_the_naming() -> None:
    for name in (*CALC_WORDS, "W", "V2"):
        for row in rows(name, "words"):
            assert not (row.kind == "calc" and row.outcome == "missing")
        for first, again in zip(rows(name, "words"), rows(name, "words", True), strict=True):
            if first.outcome == "missing":
                assert again.outcome == "missing" and again.missing == first.missing


def test_the_totals_of_the_development_sets_and_of_set_u() -> None:
    development = [name for name in NAMES_WORDS if name != "U"]
    for table, ways in ((NAMES_OWN, 2), (NAMES_WORDS, 3)):
        totals = [tuple(sum(table[n][w][i] for n in development) for i in range(6)) for w in range(ways)]
        if table is NAMES_OWN:
            assert totals == [(231, 20, 14, 215, 1, 1), (231, 217, 144, 85, 1, 1)]
        else:
            assert totals == [(231, 217, 142, 87, 1, 1), (231, 222, 160, 69, 1, 1), (231, 227, 157, 72, 1, 1)]
    assert NAMES_WORDS["U"][1] == (20, 18, 20, 0, 0, 0)


QUESTION = "What was the length of each Leak check at Dune in 2025, in minutes?"


@pytest.mark.parametrize(
    ("release", "question", "name", "taken"),
    [
        ("weather", QUESTION, "length of each Leak check", "length"),
        ("weather", QUESTION, "lengths", "length"),
        (
            "maintenance",
            "Which of the mechanics booked the most labour minutes at Piston?",
            "mechanic",
            "mechanics",
        ),
        (
            "weather",
            "Average soil moisture in percent at Marsh during Drift checks?",
            "soil moisture in percent",
            "soil moisture",
        ),
        (
            "maintenance",
            "How many work orders in Basin went to a mechanic with more than ten years of training?",
            "mechanic assignment and years of training",
            "years of training",
        ),
        (
            "textile",
            "Which dyer ran the most Scoured treatments at Flax in 2025?",
            "the dyer who ran each treatment",
            "dyer",
        ),
        (
            "textile",
            "Could you list the suppliers whose batches were Bleached at Lichen?",
            "the supplier",
            "suppliers",
        ),
        (
            "maintenance",
            "How many work orders in Heath have an insurance claim status of open?",
            "insurance claim status",
            "insurance claim",
        ),
        ("textile", "At what time of day are Scoured treatments done?", "time of day", "time of day"),
        ("weather", "Total rainfall in millimetres at Drift checks?", "rainfall in millimetres", "rainfall"),
        (
            "textile",
            "Set the mill owner's delivery dates against the Fixed treatments at Amber.",
            "the mill owner's delivery dates",
            "mill owner's delivery dates",
        ),
        ("textile", "How many treatments did Flax record over the past 14 days?", "today's date", None),
        (
            "maintenance",
            "How many work orders in Heath have an insurance claim status of open?",
            "insurer for each work order",
            None,
        ),
    ],
)
def test_a_name_is_taken_as_the_words_of_the_question_that_name_the_fact(
    release: str, question: str, name: str, taken: str | None
) -> None:
    assert phrase(name, question, RELEASES[release]) == taken


def test_the_route_takes_the_words_of_the_question_and_never_calls_a_model_for_a_name() -> None:
    release = RELEASES["weather"]

    def never(body: dict) -> dict:
        raise AssertionError("a model call")

    for repair in (False, True):
        # The requests before "facts" take a name as words of the question.
        path = Path(never, Checks(), repair=repair, naming="records")
        found = path.decide(QUESTION, payload('{"missing": "lengths of each Leak check"}'), release)
        assert found.kind == "gap" and found.missing == ("length",) and not found.attempted
        kept = path.decide(QUESTION, payload('{"missing": "a stopwatch reading"}'), release)
        assert kept.kind == "gap" and kept.missing == ("a stopwatch reading",)
    outcome = Path(never, Checks(), naming="records").outcome(
        QUESTION, payload('{"missing": "length of each Leak check"}'), release
    )
    assert outcome.drafted == "length of each Leak check" and outcome.missing == "length"
    assert correct_gap([outcome.missing], ["length", "check length"])


def test_every_statement_of_the_new_request_is_admitted_and_reads_in_trino() -> None:
    shared = admitted = 0
    for name in CALC_WORDS:
        for case in sets()[name]:
            for repair in (False, True):
                found, again = reading(case, SAVED, repair=repair, naming="words")
                if again != repair or found.kind != "sql" or found.compiled is None:
                    continue
                release = RELEASES[case.release]
                sqlglot.parse_one(found.compiled.sql, read="trino")
                shared += screen(found.compiled.sql, release) is None
                admitted += span_draft_admission.screen(found.compiled.sql, release) is None
                assert span_draft_admission.screen(found.compiled.sql, release) is None
    assert (admitted, shared) == (259, 255)
