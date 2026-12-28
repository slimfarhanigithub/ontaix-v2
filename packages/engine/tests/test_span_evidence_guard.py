"""The rules that keep a candidate list from being wrong as a whole.

Each case below was a list of the candidate reader as first built that held only a wrong plan, or
a plan whose figure depends on a word the reader never read. Every figure is computed from rows:
the listed plans run beside a plain SQLite query on the populations of the breadth test.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from trial import span_evidence_choice, span_evidence_guard
from trial.span_evidence_terms import lex
from trial.span_staged_eval import execute, run
from trial.span_staged_spec import Rows, Spec

WEATHER = RELEASES["weather"]
MAINTENANCE = RELEASES["maintenance"]
SCOPE53 = (
    "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
    "('Dune','Marsh','Ridge','Prairie','Estuary'))"
)
SCOPE52 = (
    "(SELECT o.*, w.request_day FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w "
    "ON w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)


def figures(case: Case) -> list[tuple[bool, str]]:
    """For each listed plan: whether it agrees with the query on every population, its sentence."""
    r = RELEASES[case.release]
    found = span_evidence_choice.read(case.question, r)
    out = []
    for option in found.options:
        ok = True
        for seed in SEEDS:
            details, parents = population(case, seed)
            want = int(run(case.reference, r, details, parents))  # type: ignore[call-overload]
            ok = ok and execute(option.sql, r, details, parents) == want
        out.append((ok, option.text))
    return out


# Questions whose list held only the plan with the marker true, or ignored a negation.
NEGATED = [
    Case(
        "N1",
        "weather",
        "flag",
        "Looking only at checks that are not marked with the exact hold marker and whose check_day is "
        "in March 2026, what is the total reading_count? Negative counts lower the total. Return 0 when "
        "nothing qualifies.",
        "",
        f"SELECT COALESCE(SUM(reading_count), 0) FROM {SCOPE53} WHERE exact_hold = 0 AND check_day "
        "BETWEEN '2026-03-01' AND '2026-03-31'",
    ),
    Case(
        "N2",
        "weather",
        "flag",
        "For checks that do not carry the exact hold marker and whose check_day is in March 2026, what "
        "is the total reading_count? Negative counts lower the total. Return 0 when nothing qualifies.",
        "",
        f"SELECT COALESCE(SUM(reading_count), 0) FROM {SCOPE53} WHERE exact_hold = 0 AND check_day "
        "BETWEEN '2026-03-01' AND '2026-03-31'",
    ),
    Case(
        "N3",
        "weather",
        "flag",
        "How many checks in March 2026 fail to carry the exact hold marker? Return 0 when nothing qualifies.",
        "",
        f"SELECT COUNT(*) FROM {SCOPE53} WHERE exact_hold = 0 AND check_day BETWEEN '2026-03-01' AND "
        "'2026-03-31'",
    ),
    Case(
        "N4",
        "weather",
        "flag",
        "Considering checks in March 2026, but leaving out any check that carries the exact hold marker, "
        "how many checks were there? Return 0 when nothing qualifies.",
        "",
        f"SELECT COUNT(*) FROM {SCOPE53} WHERE exact_hold = 0 AND check_day BETWEEN '2026-03-01' AND "
        "'2026-03-31'",
    ),
    Case(
        "N5",
        "weather",
        "state",
        "How many checks in March 2026 found something other than a Drift? Return 0 when nothing qualifies.",
        "",
        f"SELECT COUNT(*) FROM {SCOPE53} WHERE diagnosis_code <> 'D' AND check_day BETWEEN '2026-03-01' "
        "AND '2026-03-31'",
    ),
    Case(
        "N6",
        "weather",
        "place",
        "How many Drift checks in March 2026 were done anywhere except the Dune network? Return 0 when "
        "nothing qualifies.",
        "",
        f"SELECT COUNT(*) FROM {SCOPE53} WHERE diagnosis_code = 'D' AND network_name <> 'Dune' AND "
        "check_day BETWEEN '2026-03-01' AND '2026-03-31'",
    ),
]


@pytest.mark.parametrize("case", NEGATED, ids=[c.key for c in NEGATED])
def test_a_negation_is_applied_or_nothing_is_listed(case: Case) -> None:
    for ok, text in figures(case):
        assert ok, (case.key, text)


def test_the_negated_marker_of_the_reproduction_is_read_as_false() -> None:
    for case in NEGATED[:2]:
        found = span_evidence_choice.read(case.question, WEATHER)
        assert [o.text for o in found.options], case.key
        assert all("exact_hold is false" in o.text for o in found.options)


# Words that change what a question asks, each in a clause the scan does not read.
SPOILED = [
    ("How many Drift checks were done in March 2026, unless the station is new? Answer 0 if none.", "unless"),
    ("How many Drift checks were done in March 2026 per station? Answer 0 if none.", "per"),
    ("What share of the Drift checks were done in March 2026? Answer 0 if none.", "share"),
    ("How many Drift checks were done in March 2026, only if they were repeated? Answer 0 if none.", "only"),
    ("How many Drift checks were done in March 2026 that never repeated? Answer 0 if none.", "never"),
    ("How many Drift checks were done in March 2026 at an unlisted station? Answer 0 if none.", "unlisted"),
    ("How many Drift checks were done in March 2026 at non-coastal stations? Answer 0 if none.", "non"),
    ("How many Drift checks were done in March 2026 that weren't rechecked? Answer 0 if none.", "n't"),
]


@pytest.mark.parametrize(("question", "word"), SPOILED, ids=[w for _, w in SPOILED])
def test_a_reading_that_ignores_a_word_of_meaning_lists_nothing(question: str, word: str) -> None:
    found = span_evidence_choice.read(question, WEATHER)
    assert found.stage in ("empty", "missing", "none"), (word, found.stage, [o.text for o in found.options])


@pytest.mark.parametrize(
    ("word", "kind"),
    [
        ("not", "polarity"),
        ("never", "polarity"),
        ("without", "polarity"),
        ("except", "polarity"),
        ("excluding", "polarity"),
        ("other", "polarity"),
        ("neither", "polarity"),
        ("nor", "polarity"),
        ("lack", "polarity"),
        ("fail", "polarity"),
        ("doesn't", "polarity"),
        ("unmarked", "polarity"),
        ("non-hold", "polarity"),
        ("least", "condition"),
        ("between", "condition"),
        ("before", "condition"),
        ("unless", "polarity"),
        ("per", "condition"),
        ("average", "condition"),
        ("percent", "condition"),
        ("ratio", "condition"),
        ("second", "condition"),
        ("inclusive", "condition"),
        ("1 without what it measures", "structure"),
        ("looking", None),
        ("carry", None),
        ("station", None),
    ],
)
def test_a_word_is_classed_by_what_it_can_change(word: str, kind: str | None) -> None:
    assert span_evidence_guard.meaning(word) == kind


def test_an_aside_number_the_plan_does_not_use_lists_nothing() -> None:
    """ "(40 readings)" restricts the checks; a list that ignores it is wrong."""
    question = "How many Drift checks (40 readings) were done in March 2026? Answer 0 if none."
    assert span_evidence_choice.read(question, WEATHER).stage == "empty"


def test_a_restated_window_must_be_the_window_of_the_plan() -> None:
    narrower = "How many Drift checks were done in March 2026, from 1 March to 15 March? Answer 0 if none."
    assert span_evidence_choice.read(narrower, WEATHER).stage == "empty"
    same = Case(
        "R1",
        "weather",
        "restated",
        "On how many distinct calendar days in March 2026, from 1 March to 31 March inclusive, was at "
        "least one Signal loss check carried out? Answer 0 if none.",
        "",
        f"SELECT COUNT(DISTINCT check_day) FROM {SCOPE53} WHERE diagnosis_code = 'L' AND check_day "
        "BETWEEN '2026-03-01' AND '2026-03-31'",
    )
    got = figures(same)
    assert got and all(ok for ok, _ in got)


def test_an_inclusive_restatement_closes_the_window() -> None:
    clauses, _ = span_evidence_choice.parts(
        "How many Drift checks were done in March 2026, from 1 March to 31 March inclusive?", WEATHER
    )
    need = span_evidence_choice.hard(clauses)
    assert need.closed and need.restated == {(3, 1), (3, 31)}


PARENT = [
    Case(
        "P1",
        "maintenance",
        "parent day",
        "How many work orders in the Basin region were requested on a Saturday or a Sunday between 1 "
        "January 2024 and 31 March 2024 (both days included)? Count each work order once, whether or not "
        "it has operations. If there are none, answer 0.",
        "",
        "SELECT COUNT(*) FROM (SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron "
        "Valley','Basin','Orchard','Heath')) WHERE service_region = 'Basin' AND request_day BETWEEN "
        "'2024-01-01' AND '2024-03-31' AND strftime('%w', request_day) IN ('0','6')",
    ),
    Case(
        "P2",
        "maintenance",
        "parent day",
        "How many operations belong to work orders requested in March 2025? Count each operation row "
        "once. If none qualify, answer 0.",
        "",
        f"SELECT COUNT(*) FROM {SCOPE52} WHERE request_day BETWEEN '2025-03-01' AND '2025-03-31'",
    ),
]


@pytest.mark.parametrize("case", PARENT, ids=[c.key for c in PARENT])
def test_a_day_of_the_parent_is_never_a_day_of_the_detail_rows(case: Case) -> None:
    for ok, text in figures(case):
        assert ok, (case.key, text)
    found = span_evidence_choice.read(case.question, MAINTENANCE)
    for option in found.options:
        assert not span_evidence_guard.child_day(option.spec), option.text


def test_the_parent_day_is_found_by_its_field_and_by_the_verb_of_its_stem() -> None:
    assert span_evidence_guard.parent_day(lex("work orders requested in 2025", MAINTENANCE), MAINTENANCE)
    assert span_evidence_guard.parent_day(lex("with a request_day in 2025", MAINTENANCE), MAINTENANCE)
    assert not span_evidence_guard.parent_day(lex("operations done in 2025", MAINTENANCE), MAINTENANCE)
    assert not span_evidence_guard.parent_day(lex("checks requested in 2025", WEATHER), WEATHER)


DAY_2025 = (("ge", "2025-01-01"), ("le", "2025-12-31"))


def test_a_kept_count_of_zero_beside_a_total_on_the_same_rows_is_impossible() -> None:
    rows = Rows(days=DAY_2025)
    spec = Spec(
        Rows(),
        "entity",
        None,
        ((("rows", rows), "eq", 0), (("sum", "cents", rows), "gt", 100000)),
        ("groups",),
    )
    assert span_evidence_guard.impossible(spec)
    other = Rows(states=frozenset({"D"}))
    fine = Spec(
        Rows(),
        "entity",
        None,
        ((("rows", other), "eq", 0), (("sum", "cents", rows), "gt", 100000)),
        ("groups",),
    )
    assert not span_evidence_guard.impossible(fine)


@pytest.mark.parametrize(
    "rows",
    [
        Rows(days=(("ge", "2025-03-01"), ("le", "2025-02-01"))),
        Rows(days=(("gt", "2025-03-01"), ("lt", "2025-03-01"))),
        Rows(bounds=(("units", "gt", 10), ("units", "lt", 5))),
        Rows(bounds=(("units", "gt", 4), ("units", "lt", 5))),
        Rows(weekdays=frozenset()),
        Rows(states=frozenset()),
    ],
)
def test_conditions_that_never_hold_together_are_impossible(rows: Rows) -> None:
    assert span_evidence_guard.impossible(Spec(rows, None, None, (), ("rows", Rows())))


def test_two_bounds_on_one_kept_quantity_that_no_value_meets_are_impossible() -> None:
    q = ("rows", Rows())
    assert span_evidence_guard.impossible(
        Spec(Rows(), "entity", None, ((q, "gt", 5), (q, "lt", 3)), ("groups",))
    )
    assert not span_evidence_guard.impossible(
        Spec(Rows(), "entity", None, ((q, "gt", 2), (q, "lt", 5)), ("groups",))
    )


def test_a_kept_count_of_zero_and_an_answer_over_the_same_rows_is_impossible() -> None:
    rows = Rows(days=DAY_2025)
    spec = Spec(Rows(), "entity", None, ((("rows", rows), "eq", 0),), ("sum", "cents", rows))
    assert span_evidence_guard.impossible(spec)


@pytest.mark.parametrize(
    "question",
    [
        "How many credit checks were done in March 2026? Answer 0 if none.",
        "How many urgent checks were done in March 2026? Answer 0 if none.",
        "How many Drift checks were done on weekdays in March 2026? Answer 0 if none.",
        "What is the gross adjustment_cents of Drift checks in March 2026? Answer 0 if none.",
    ],
)
def test_an_unread_word_that_restricts_a_noun_or_the_sign_lists_nothing(question: str) -> None:
    found = span_evidence_choice.read(question, WEATHER)
    assert not found.options, (question, [o.text for o in found.options])
