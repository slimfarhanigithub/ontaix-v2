"""Scope of every chart predicate (polarity, grain) and reports over a qualified population.

Questions are invented for QA (my own wordings) over the weather and textile fixtures and the
novel deliveries release of test_span_chart. Each admitted plan is run by trial.span_eval over
rows where every wrong reading gives another number; each wrong plan is refused by the shared
guard on every route, independently of the chart.
"""

import pytest

from tests.test_span_chart import VANS
from tests.test_span_normal import _admitted, _blocked, _state
from trial import span_chart, stage_path
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_eval import evaluate, row
from trial.span_guard import violations
from trial.span_invariants import mixed_day_grain, zero_without_absence
from trial.span_normal import lexical, normalize, wording
from trial.synth_ground import ground

D, W = _state("D"), _state("W")


def _release(d: int):
    return VANS if d == 55 else binding(d)


def _and(*items: list) -> list:
    return ["and", *items]


def _entities(outs: dict, cond: list, keys: list[str] | None = None) -> dict:
    return dict(steps=[["group", keys or ["entity"], outs], ["filter", cond]], result=["distinct", "entity"])


def _tokens(q: str, r) -> list[str]:
    return stage_path._tokens(wording(q, r), r)


# 1. Polarity: a negative never crosses a contrast into an independently quantified predicate.

_POLARITY_ROWS = [
    row("s1", 1, "D"),
    row("s2", 1, "W"),
    row("s3", 1, "D"),
    row("s3", 2, "W"),
    row("s4", 1, "V"),
    row("s5", 1, "W"),
    row("s5", 2, "W"),
]
_DW = {"v0": ["count_if", D], "v1": ["count_if", W]}


@pytest.mark.parametrize(
    "q,right,wrong",
    [
        (
            "How many weather stations without a Drift but at least one Leak?",
            _and(["eq", "v0", 0], ["ge", "v1", 1]),
            (_and(["eq", "v0", 0], ["eq", "v1", 0]), ["eq", "v0", 0]),
        ),
        (
            "How many weather stations did not record a Drift but a Leak?",
            _and(["eq", "v0", 0], ["ge", "v1", 1]),
            (_and(["eq", "v0", 0], ["eq", "v1", 0]), ["ge", "v1", 1]),
        ),
        (
            "How many weather stations without a Drift but at least two Leaks?",
            _and(["eq", "v0", 0], ["ge", "v1", 2]),
            (_and(["eq", "v0", 0], ["le", "v1", 1]), _and(["ge", "v0", 1], ["ge", "v1", 2])),
        ),
    ],
)
def test_a_contrast_keeps_each_predicate_its_own_polarity(q, right, wrong):
    r = binding(53)
    chart = span_chart.read(q, r)
    assert chart is not None and [(x.lo, x.hi) for x in chart.preds][0] == (0, 0)
    assert chart.preds[1].lo >= 1 and chart.preds[1].hi is None
    expected = evaluate(_entities(_DW, right), _POLARITY_ROWS)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _POLARITY_ROWS) == expected for p in admitted)
    for cond in wrong:
        plan = _entities(_DW, cond)
        assert evaluate(plan, _POLARITY_ROWS) != expected
        assert violations(q, r, plan) != () and _blocked(q, r, plan)
    # The shared mistake (both absent) is refused from the question's own spans as well.
    both = _entities(_DW, _and(["eq", "v0", 0], ["eq", "v1", 0]))
    assert "polarity" in violations(q, r, both)


@pytest.mark.parametrize(
    "q,reason",
    [
        ("How many weather stations without a Drift and a Leak?", "negation-scope"),
        ("How many weather stations never recorded a Drift, a Leak?", "negation-scope"),
        ("How many weather stations recorded neither a Drift nor a Leak?", "no-event-reference"),
    ],
)
def test_a_negative_coordinated_without_its_own_connector_is_refused(q, reason):
    r = binding(53)
    assert span_chart.read(q, r) is None and span_chart.refusal(q, r) == reason


def test_the_original_spans_check_is_off_by_default():
    r = binding(53)
    t = "how many @entity without a @s2 but at least 1 @s4 ?".split()
    both = _entities(_DW, _and(["eq", "v0", 0], ["eq", "v1", 0]))
    assert zero_without_absence(t, both, r) is False  # no event noun: no claim, as before
    assert zero_without_absence(t, both, r, nominal=True) is True
    right = _entities(_DW, _and(["eq", "v0", 0], ["ge", "v1", 1]))
    assert zero_without_absence(t, right, r, nominal=True) is False


# 2. Grain: a one-day phrase belongs to its own clause only.

_GRAIN_ROWS = [
    *(row("s1", 1, "D") for _ in range(2)),
    *(row("s1", 2, "W") for _ in range(3)),  # Drifts on Monday, Leaks on Tuesday: qualifies
    *(row("s3", 1, "D") for _ in range(2)),
    *(row("s3", 3, "W") for _ in range(3)),  # qualifies
    *(row("s2", 1, "D") for _ in range(2)),
    *(row("s2", 1, "W") for _ in range(3)),
    row("s2", 2, "D"),  # three Drifts in all: fails
]
_SAME_DAY = _entities(_DW, _and(["eq", "v0", 2], ["ge", "v1", 3]), ["entity", "day"])
_ALL_TIME = _entities(_DW, _and(["eq", "v0", 2], ["ge", "v1", 3]))

MIXED_GRAIN = (
    "How many weather stations that had exactly two Drifts recorded three or more Leaks in a single day?",
    "How many weather stations with exactly two Drifts had at least three Leaks in a day?",
    "How many weather stations with a Drift recorded at least two Leaks in one day?",
    "How many weather stations with exactly 2 Drift checks had at least 3 Leak checks on the same day?",
)


@pytest.mark.parametrize("q", MIXED_GRAIN)
def test_a_day_phrase_of_one_clause_is_refused_on_every_wire(q):
    r = binding(53)
    # The right answer is 2 (s1, s3); the same-day plan counts s2 only, the all-time one s1, s3
    # and never tests a single day.
    assert evaluate(_SAME_DAY, _GRAIN_ROWS) == 1
    assert span_chart.read(q, r) is None
    assert mixed_day_grain(_tokens(q, r)) and mixed_day_grain(stage_path._tokens(lexical(q, r).text, r))
    assert not compose(q, r).options and _admitted(q, r) == []
    for plan in (_SAME_DAY, _ALL_TIME):
        assert "unsupported:day-grain" in violations(q, r, plan) and _blocked(q, r, plan)


def test_the_chart_names_the_independent_grain():
    r = binding(53)
    q = MIXED_GRAIN[1]
    assert span_chart.refusal(q, r) == "independent-day-grain"


def test_a_shared_day_and_an_all_time_qualification_are_kept():
    r = binding(53)
    shared = "How many weather stations recorded at least two Drifts and a Leak on the same day?"
    rows = [
        row("s1", 1, "D"),
        row("s1", 1, "D"),
        row("s1", 1, "W"),  # all on one day
        row("s2", 1, "D"),
        row("s2", 1, "D"),
        row("s2", 2, "W"),  # the Leak on another day
    ]
    assert not mixed_day_grain(_tokens(shared, r))
    chart = span_chart.read(shared, r)
    assert chart is not None and chart.daily
    across = _entities(_DW, _and(["ge", "v0", 2], ["ge", "v1", 1]))
    same = _entities(_DW, _and(["ge", "v0", 2], ["ge", "v1", 1]), ["entity", "day"])
    assert evaluate(same, rows) == 1 and evaluate(across, rows) == 2
    admitted = _admitted(shared, r)
    assert admitted and all(evaluate(p, rows) == 1 for p in admitted)
    whole = "How many weather stations that had exactly two Drifts recorded three or more Leaks?"
    assert not mixed_day_grain(_tokens(whole, r))
    chart = span_chart.read(whole, r)
    assert chart is not None and not chart.daily
    admitted = _admitted(whole, r)
    assert admitted and all(evaluate(p, _GRAIN_ROWS) == evaluate(_ALL_TIME, _GRAIN_ROWS) for p in admitted)


# 3. Reports over a qualified population: the qualifier selects entities, the report's own row
# predicate selects the reported events, and a total keeps its sign.


def _report(outs: dict, cond: list, result: str) -> dict:
    return dict(steps=[["group", ["entity"], outs], ["filter", cond]], result=["sum", result])


_REPORT_ROWS = [
    row("s1", 1, "D", cents=10),
    row("s1", 2, "D", cents=10),
    row("s1", 3, "W", cents=-50),
    row("s1", 4, "W", cents=20),  # two Drifts: qualifies, Leaks -30 in total
    row("s2", 1, "D"),
    row("s2", 2, "W", cents=100),  # one Drift
    row("s3", 1, "D"),
    row("s3", 2, "D"),
    row("s3", 3, "D"),
    row("s3", 4, "W", cents=-10),  # three Drifts
    row("s4", 1, "D"),
    row("s4", 2, "D"),  # two Drifts, no Leak
]


@pytest.mark.parametrize(
    "q,cond,expected",
    [
        ("For weather stations with exactly two Drifts, how many Leaks were recorded?", ["eq", "v0", 2], 2),
        ("How many Leaks were recorded by weather stations with at least two Drifts?", ["ge", "v0", 2], 3),
    ],
)
def test_a_count_over_the_qualifying_entities_events(q, cond, expected):
    r = binding(53)
    with pytest.raises(ValueError):
        ground(lexical(q, r).text, r, windows=True, opened=True)  # the legacy span grounding
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "report" and normalize(q, r).chart
    right = _report(_DW, cond, "v1")
    assert evaluate(right, _REPORT_ROWS) == expected and span_chart.met(chart, right, r)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _REPORT_ROWS) == expected for p in admitted)
    wrong = (
        _report({**_DW, "v2": ["count"]}, cond, "v2"),  # every event of the qualifying entities
        _report(_DW, ["ge", "v0", 1], "v1"),  # another qualification
        dict(steps=[["group", [], {"v1": ["count_if", W]}]], result=["sum", "v1"]),  # no qualification
        dict(right, steps=[["filter", D], *right["steps"]]),  # the qualifier as a row filter
    )
    for plan in wrong:
        assert not span_chart.met(chart, plan, r)
        if evaluate(plan, _REPORT_ROWS) != expected:
            assert violations(q, r, plan) != () and _blocked(q, r, plan)


def test_a_signed_total_over_the_qualifying_entities_events():
    r = binding(53)
    q = "What is the total adjustment of Leaks for weather stations with at least two Drifts?"
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "report" and chart.measure == "cents"
    outs = {"v0": ["count_if", D], "v1": ["sum", ["if", W, "cents", 0]]}
    right = _report(outs, ["ge", "v0", 2], "v1")
    assert evaluate(right, _REPORT_ROWS) == -40 and span_chart.met(chart, right, r)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _REPORT_ROWS) == -40 for p in admitted)
    positive = ["sum", ["if", _and(W, ["gt", "cents", 0]), "cents", 0]]
    wrong = (
        _report({**outs, "v2": ["sum", "cents"]}, ["ge", "v0", 2], "v2"),  # every event's amount
        _report({**outs, "v2": positive}, ["ge", "v0", 2], "v2"),  # the sign dropped
    )
    for plan in wrong:
        assert evaluate(plan, _REPORT_ROWS) != -40 and not span_chart.met(chart, plan, r)
        assert violations(q, r, plan) != () and _blocked(q, r, plan)


@pytest.mark.parametrize(
    "d,q,rows,expected",
    [
        (
            55,
            "How many Delays were recorded by delivery vans with no Refusals?",
            [
                row("v1", 1, "Y"),
                row("v1", 2, "Y"),
                row("v2", 1, "Y"),
                row("v2", 2, "R"),
                row("v3", 1, "R"),
                row("v4", 1, "A"),
            ],
            2,
        ),
        (
            51,
            "For fabric batches with no Tints, what is the total dye cost of Rinses?",
            [
                row("b1", 1, "R", cents=300),
                row("b1", 2, "R", cents=-100),
                row("b2", 1, "R", cents=500),
                row("b2", 2, "T"),
            ],
            200,
        ),
    ],
)
def test_reports_in_two_more_domains(d, q, rows, expected):
    r = _release(d)
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "report", span_chart.refusal(q, r)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)


@pytest.mark.parametrize(
    "q,reason",
    [
        (
            "For weather stations with at least two Drifts on the same day, how many Leaks were recorded?",
            "two-grain",
        ),
        (
            "For weather stations with exactly two Drifts, how many Leaks were recorded each day?",
            "unread:each",
        ),
        ("What is the highest total adjustment of Leaks recorded on a single day?", "signed-peak-scope"),
    ],
)
def test_reports_the_chart_does_not_lower(q, reason):
    r = binding(53)
    assert span_chart.read(q, r) is None and span_chart.refusal(q, r) == reason


# 4. Whole-population peaks of a signed total per day.


@pytest.mark.parametrize(
    "d,q",
    [
        (53, "What is the highest total adjustment recorded on a single day?"),
        (55, "What is the highest total toll recorded on any one day?"),
    ],
)
def test_a_signed_daily_peak_over_every_event(d, q):
    r = _release(d)
    rows = [
        row("e1", 1, "X", cents=100),
        row("e2", 1, "X", cents=-300),  # day 1: -200
        row("e1", 2, "X", cents=50),  # day 2: 50
        row("e2", 3, "X", cents=-10),
    ]
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "peak" and chart.measure == "cents"
    right = dict(
        steps=[["group", ["day"], {"v0": ["sum", "cents"]}], ["group", [], {"v1": ["max", "v0"]}]],
        result=["sum", "v1"],
    )
    per_entity = dict(right, steps=[["group", ["entity"], {"v0": ["sum", "cents"]}], right["steps"][1]])
    assert evaluate(right, rows) == 50 and evaluate(per_entity, rows) == 150
    assert span_chart.met(chart, right, r) and not span_chart.met(chart, per_entity, r)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 50 for p in admitted)
    assert violations(q, r, per_entity) != () and _blocked(q, r, per_entity)
