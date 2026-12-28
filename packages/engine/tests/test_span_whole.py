"""Whole-population modifiers and totals of the released unsigned quantity field.

Questions are invented for QA (my own wordings) over the weather fixture and a novel orchard
release built here, with vocabulary unrelated to the fixtures. Each admitted plan is run by
trial.span_eval over rows where every wrong reading gives another number.
"""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from tests.test_span_normal import _admitted, _blocked, _state
from trial import span_chart, stage_path
from trial.portable_fixtures import binding
from trial.span_eval import evaluate, row
from trial.span_guard import violations
from trial.span_invariants import report_keys
from trial.span_normal import lexical, normalize, wording
from trial.synth_ground import ground

# A novel developer release: fruit picking in an orchard, unrelated to every fixture.
ORCHARD = EventRelease(
    table="memory.ops.portable_56_harvest_picks",
    revision="picks-01",
    scope="approved-blocks",
    item="harvest pick",
    entity="orchard plot",
    fields=(
        "pick_id",
        "plot_id",
        "pick_day",
        "pick_code",
        "crate_count",
        "wage_cents",
        "picker_note",
        "block_name",
        "frost_hold",
    ),
    states=(("Ripe", "P"), ("Bruised", "B"), ("Spoiled", "S"), ("Graded", "G")),
    areas=("Eastfield", "Westbrook", "Hollow"),
    permitted_areas=("Eastfield", "Westbrook", "Hollow"),
    flag="frost hold",
    definition="marker",
)


def _release(d: int):
    return ORCHARD if d == 56 else binding(d)


def _peak(keys: list[str], outs: dict) -> dict:
    return dict(
        steps=[["group", keys, outs], ["group", [], {"vp": ["max", "v0"]}]],
        result=["sum", "vp"],
    )


# 1. Whole-population modifiers: no grouping key, no restriction, nothing else erased.


@pytest.mark.parametrize(
    "d,q,plain",
    [
        (
            53,
            "How many Drift checks were recorded across all networks?",
            "How many Drift checks were recorded?",
        ),
        (
            53,
            "What is the highest number of Drift checks recorded on a single day across all weather "
            "stations?",
            "What is the highest number of Drift checks recorded on a single day?",
        ),
        (
            56,
            "How many orchard plots across all blocks had at least two Spoiled picks?",
            "How many orchard plots had at least two Spoiled picks?",
        ),
        (
            56,
            "What is the highest number of Bruised picks recorded on any one day over every block?",
            "What is the highest number of Bruised picks recorded on any one day?",
        ),
    ],
)
def test_a_whole_population_modifier_is_restated_with_its_evidence(d, q, plain):
    r = _release(d)
    found = lexical(q, r)
    (edit,) = [e for e in found.edits if e.role == "whole-population"]
    assert q[edit.start : edit.end] == edit.source and edit.text == "" and edit.justification
    assert found.text == plain
    if "highest" in q:
        # Without the restatement, the modifier's noun would read as a grouping unit of the peak.
        assert report_keys(stage_path._tokens(q, r)) - report_keys(stage_path._tokens(plain, r))


_COUNT_ROWS = [
    row("e1", 1, "X1", "Dune"),
    row("e1", 2, "X1", "Marsh"),
    row("e2", 1, "X1", "Ridge"),
    row("e2", 1, "X2", "Ridge"),
    row("e3", 3, "X2", "Dune"),
]


def _rows(first: str, second: str) -> list[dict]:
    return [dict(x, status={"X1": first, "X2": second}[x["status"]]) for x in _COUNT_ROWS]


@pytest.mark.parametrize(
    "d,q,first,second,expected",
    [
        (53, "How many Drift checks were recorded across all networks?", "D", "W", 3),
        (
            53,
            "What is the highest number of Drift checks recorded on a single day across all weather "
            "stations?",
            "D",
            "W",
            2,
        ),
        (
            56,
            "What is the highest number of Bruised picks recorded on any one day over every block?",
            "B",
            "P",
            2,
        ),
    ],
)
def test_a_whole_population_count_and_daily_peak_reach_exact_choices(d, q, first, second, expected):
    r = _release(d)
    rows = _rows(first, second)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)
    if "highest" in q:
        state = _state(first)
        per_entity_day = _peak(["entity", "day"], {"v0": ["count_if", state]})
        assert evaluate(per_entity_day, rows) != expected
        assert violations(q, r, per_entity_day) != () and _blocked(q, r, per_entity_day)


def test_a_whole_population_report_over_qualifying_entities():
    r = binding(53)
    q = "For weather stations with exactly two Drifts, how many Leaks were recorded across all networks?"
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "report" and chart.wholes == (("across all networks", "area"),)
    rows = [
        *(row("s1", d, "D") for d in (1, 2)),
        row("s1", 3, "W", "Ridge"),
        row("s1", 4, "W", "Marsh"),  # two Leaks in two networks
        row("s2", 1, "D"),
        row("s2", 2, "W"),
    ]
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 2 for p in admitted)


@pytest.mark.parametrize(
    "q",
    [
        "How many Drift checks were recorded across all networks with a Leak check?",  # a qualifier
        "How many Drift checks were recorded across all Ridge networks?",  # a value
        "How many Drift checks were recorded in each network?",  # a grouping
        "How many Drift checks were recorded by any network?",  # a key
        "How many weather stations recorded a Drift check across every day?",  # the day
        "How many Drift checks were recorded across all networks recording a Leak check?",  # participle
    ],
)
def test_what_is_not_the_whole_population_stays_as_written(q):
    found = lexical(q, binding(53))
    assert not [e for e in found.edits if e.role == "whole-population"]


def test_a_key_and_the_whole_population_differ():
    r = binding(53)
    keyed = "What is the highest number of Drift checks by one network on a single day?"
    whole = "What is the highest number of Drift checks across all networks on a single day?"
    assert report_keys(stage_path._tokens(wording(keyed, r), r)) == {"area", "day"}
    assert report_keys(stage_path._tokens(wording(whole, r), r)) == {"day"}


# 2. Totals of the unsigned quantity field, typed as that field.


@pytest.mark.parametrize(
    "d,q,rows,expected,field",
    [
        (
            53,
            "What is the total reading count of Leaks for weather stations with at least two Drifts?",
            [
                row("s1", 1, "D", units=1),
                row("s1", 2, "D", units=2),
                row("s1", 3, "W", units=7),
                row("s1", 4, "W", units=5),  # qualifies: 12
                row("s2", 1, "D", units=4),
                row("s2", 2, "W", units=9),  # one Drift
            ],
            12,
            "reading_count",
        ),
        (
            56,
            "For orchard plots with exactly two Spoils, what is the total crate count of Ripe picks?",
            [
                row("p1", 1, "S", units=2),
                row("p1", 2, "S", units=3),
                row("p1", 3, "P", units=10),
                row("p1", 4, "P", units=6),  # two Spoiled picks: 16 Ripe
                row("p1", 5, "G", units=50),
                row("p2", 1, "S", units=1),
                row("p2", 2, "P", units=8),  # one Spoiled pick
            ],
            16,
            "crate_count",
        ),
    ],
)
def test_a_quantity_total_over_qualifying_entities(d, q, rows, expected, field):
    r = _release(d)
    with pytest.raises(ValueError):
        ground(lexical(q, r).text, r, windows=True, opened=True)  # the legacy span grounding
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "report" and chart.measure == "units"
    assert chart.field == field and normalize(q, r).chart
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)
    (program,) = chart.programs
    assert program.endswith("report sum(units,p2)")
    # The amount field, every event's quantity, and no qualification: each another number.
    assert chart.report is not None
    state = _state("W") if d == 53 else _state("P")
    outs = {"v0": ["count_if", _state("D") if d == 53 else _state("S")]}
    cond = ["ge", "v0", 2] if d == 53 else ["eq", "v0", 2]
    for spec in (["sum", ["if", state, "cents", 0]], ["sum", "units"]):
        plan = dict(
            steps=[["group", ["entity"], {**outs, "v1": spec}], ["filter", cond]],
            result=["sum", "v1"],
        )
        assert not span_chart.met(chart, plan, r)
        if evaluate(plan, rows) != expected:
            assert violations(q, r, plan) != () and _blocked(q, r, plan)


@pytest.mark.parametrize(
    "d,q,keys,rows,expected",
    [
        (
            56,
            "What is the highest total crate count of Ripe picks recorded on a single day?",
            ("day",),
            [
                row("p1", 1, "P", units=4),
                row("p2", 1, "P", units=5),  # day 1: 9 Ripe
                row("p1", 2, "P", units=3),
                row("p1", 2, "G", units=40),  # day 2: 3 Ripe, 43 in all
            ],
            9,
        ),
        (
            53,
            "What is the highest total reading count recorded on a single day?",
            ("day",),
            [row("s1", 1, "D", units=4), row("s2", 1, "W", units=5), row("s1", 2, "V", units=7)],
            9,
        ),
    ],
)
def test_a_peak_of_a_quantity_total(d, q, keys, rows, expected):
    r = _release(d)
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "peak" and chart.measure == "units" and chart.keys == keys
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)
    per_entity = _peak(["entity"], {"v0": ["sum", "units"]})
    assert not span_chart.met(chart, per_entity, r)


@pytest.mark.parametrize(
    "q,reason",
    [
        (
            "What is the average reading count of Leaks for weather stations with at least two Drifts?",
            "head",
        ),
        ("What is the highest total adjustment of Leaks recorded on a single day?", "signed-peak-scope"),
    ],
)
def test_unsupported_measures_are_refused(q, reason):
    r = binding(53)
    assert span_chart.read(q, r) is None and span_chart.refusal(q, r) == reason


def test_the_defaults_never_read_the_new_forms():
    r = binding(53)
    with pytest.raises(ValueError):
        ground("What is the total reading count of Leaks for weather stations with at least two Drifts?", r)
    assert row("s1", 1, "D")["units"] == 0
