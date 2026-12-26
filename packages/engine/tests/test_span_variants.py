"""Variations of the universal-day and separate-grain families, refused on every wire.

Questions are invented for QA (my own wordings) over the weather fixture binding. Each wrong plan
is evaluated on rows where it gives another number than the question asks, then shown refused by
the shared guard for every route: span options, inherited and built choices, a decided reply,
and a written program checked by span_path.check.
"""

import pytest

from tests.test_span_normal import _SUBSETS, _admitted, _blocked, _counted, _peak, _state
from trial import span_path, stage_path
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_eval import evaluate, row
from trial.span_examples import ACROSS_DAYS, DAILY_PLAN
from trial.span_guard import asks_entities, violations
from trial.span_invariants import counts_entities, report_keys, separate_grain, universal_days
from trial.span_normal import wording

_DAILY_TEXT = "group entity+day; qualify n1(rows(p1)); report distinct(entity)"

# Two calendar days, every station observed on both: only s1 has two Drift checks on each day.
_TWO_DAYS = [
    *(row("s1", d, "D") for d in (1, 1, 2, 2)),
    *(row("s2", d, "D") for d in (1, 1, 2)),
    row("s2", 2, "V"),
    row("s3", 1, "D"),
    row("s3", 1, "V"),
    row("s3", 2, "D"),
    row("s3", 2, "V"),
]


def _tokens(q: str, r) -> list[str]:
    return stage_path._tokens(wording(q, r), r)


UNIVERSAL = (
    "How many weather stations recorded a Drift check more than once, every day?",
    "Count weather stations recording a Drift check more than once every day.",
    "Count weather stations recording at least two Drift checks each day.",
    "How many weather stations recorded two or more Drift checks, every calendar day?",
    "How many weather stations, on each day, recorded at least 2 Drift checks?",
    "Count the weather stations that had at least 2 Drift checks; every day.",
)


@pytest.mark.parametrize("q", UNIVERSAL)
def test_a_universal_day_variant_is_refused_on_every_wire(q):
    r = binding(53)
    assert evaluate(DAILY_PLAN, _TWO_DAYS) == 2 and evaluate(ACROSS_DAYS, _TWO_DAYS) == 3
    assert universal_days(_tokens(q, r))
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in (DAILY_PLAN, ACROSS_DAYS, _counted("D", "ge", 1), _counted("D", "gt", 1)):
        assert "unsupported:universal-days" in violations(q, r, plan) and _blocked(q, r, plan)
    found = span_path.check(q, _DAILY_TEXT, r)
    assert found["verdict"] != "admitted" and "typed" not in found


def test_the_written_daily_program_is_refused_at_the_guard():
    r = binding(53)
    q = "How many weather stations recorded two or more Drift checks, every calendar day?"
    found = span_path.check(q, _DAILY_TEXT, r)
    assert found["verdict"] == "rejected at guard" and "unsupported:universal-days" in found["guard"]


@pytest.mark.parametrize(
    "q",
    [
        "How many weather stations recorded a Drift check more than once on the same day?",
        "How many weather stations recorded two or more Drift checks on any one day?",
    ],
)
def test_the_existential_day_variant_is_kept(q):
    r = binding(53)
    assert not universal_days(_tokens(q, r))
    assert "unsupported:universal-days" not in violations(q, r, DAILY_PLAN)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _TWO_DAYS) == 2 for p in admitted)


@pytest.mark.parametrize(
    "tokens",
    [
        "how many @event were recorded each day ?",
        "what is the highest number of @s2 @event recorded each day ?",
        "for each day , how many @entity recorded a @s2 @event ?",
        "how many @entity recorded a @s2 @event each day after their first @s4 @event ?",
    ],
)
def test_genuine_daily_reporting_is_no_universal_condition(tokens):
    assert not universal_days(tokens.split())


@pytest.mark.parametrize(
    "tokens,entities",
    [
        ("count @entity recording at least 2 @s2 @event each day .", True),
        ("how many @entity recorded a @s2 @event ?", True),
        ("count the number of @entity with a @s2 @event .", True),
        ("count @event at @a1 .", False),
        ("how many @s2 @event were recorded ?", False),
    ],
)
def test_every_obligation_reads_one_entity_count(tokens, entities):
    t = tokens.split()
    assert counts_entities(t) is entities and asks_entities(t) is entities


# Separate peak grain: a reporting unit written in any way is accounted for.

_LEAK = _state("W")
_NETWORK_ROWS = [
    row("s1", 1, "D", "Ridge"),
    row("s1", 2, "W", "Ridge"),
    row("s2", 1, "D", "Ridge"),
    row("s2", 2, "W", "Ridge"),
    row("s3", 1, "W", "Ridge"),  # not qualifying: no Drift check
]
_PER_STATION = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", _state("D")], "v1": ["count_if", _LEAK]}],
        ["filter", ["ge", "v0", 1]],
        ["group", [], {"v2": ["max", "v1"]}],
    ],
    result=["sum", "v2"],
)
_LEAD = "For weather stations with a Drift check"
_ASK = "what is the highest number of Leak checks"
_UNITS = ("by any network", "by network", "in any network", "in a network", "for a network", "at a network")
SEPARATE = (
    *(f"{_LEAD}, {_ASK} {unit}?" for unit in _UNITS),
    f"{_LEAD} {_ASK} by any network?",  # no punctuation after the qualifier
    "What is the highest number of Leak checks recorded in any network among weather stations "
    "with a Drift check?",
    "Among weather stations recording a Drift check, what is the largest number of Leak checks per network?",
)


@pytest.mark.parametrize("q", SEPARATE)
def test_a_separate_reporting_unit_is_refused_on_every_wire(q):
    r = binding(53)
    # Right: 2 (the qualifying stations' Leak checks in Ridge). Per station: 1. Every station: 3.
    assert evaluate(_PER_STATION, _NETWORK_ROWS) == 1
    assert evaluate(_peak(["area"], _LEAK), _NETWORK_ROWS) == 3
    t = _tokens(q, r)
    assert "area" in report_keys(t) and separate_grain(t), t
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in (_PER_STATION, *(_peak(keys, _LEAK) for keys in _SUBSETS)):
        assert "unsupported:separate-grain" in violations(q, r, plan) and _blocked(q, r, plan)


@pytest.mark.parametrize(
    "q",
    [
        f"{_LEAD}, {_ASK} recorded by a single weather station?",
        f"{_LEAD} in any network, {_ASK} recorded by a single weather station?",
        "For weather stations with 2 Drift checks on the same day, what is the highest number of Leak "
        "checks recorded by one weather station?",
    ],
)
def test_the_population_grain_and_qualifier_owned_units_are_kept(q):
    r = binding(53)
    t = _tokens(q, r)
    # A unit inside the qualifier belongs to the qualification; the report keeps the entity.
    assert report_keys(t) == {"entity"} and not separate_grain(t)
    broken = violations(q, r, _PER_STATION)
    assert "unsupported:separate-grain" not in broken and "peak-rows" not in broken
    assert "peak-rows" in violations(q, r, _peak(["area"], _LEAK))


@pytest.mark.parametrize(
    "q",
    [
        "What is the highest number of Leak checks by network?",
        "What is the highest number of Leak checks in any network?",
        "What is the highest number of Leak checks for a network?",
    ],
)
def test_an_unqualified_peak_binds_a_unit_written_without_a_key_word(q):
    r = binding(53)
    assert report_keys(_tokens(q, r)) == {"area"}
    for keys in _SUBSETS:
        for signed in (_LEAK, ["not", _LEAK]):
            broken = "peak-rows" in violations(q, r, _peak(keys, signed))
            assert broken != (keys == ["area"] and signed == _LEAK), (keys, signed)


def test_a_place_value_with_its_noun_is_no_reporting_unit():
    t = "what is the highest number of @s4 @event at the @a2 @area on the same day ?".split()
    assert report_keys(t) == {"day"}
    t = "what is the highest number of @s4 @event within 3 days ?".split()
    assert report_keys(t) == set()
