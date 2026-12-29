"""The typed chart route: questions the grounder or the frame cannot read, answered publicly.

Questions are invented for QA (my own wordings) over the synthetic release bindings and over a
novel developer release built here (deliveries), with vocabulary unrelated to the fixtures. The
grounder, the reader, the frame, the parser, the checker, lowering, admission and the guards are
the real modules; nothing is patched. Each admitted plan is run by trial.span_eval over rows
built so that each wrong reading gives another number, and the legacy behaviour is asserted
where it shows the case was impossible before.
"""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from tests.test_span_normal import _admitted, _blocked, _counted, _state
from trial import span_chart, span_path
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_eval import evaluate, row
from trial.span_examples import DAILY_PLAN
from trial.span_guard import violations
from trial.span_normal import lexical, normalize
from trial.synth_ground import ground

# A novel developer release: parcel deliveries, unrelated to every fixture.
VANS = EventRelease(
    table="memory.ops.portable_55_route_stops",
    revision="stops-01",
    scope="approved-depots",
    item="route stop",
    entity="delivery van",
    fields=(
        "stop_id",
        "van_id",
        "stop_day",
        "stop_code",
        "parcel_count",
        "toll_cents",
        "driver_note",
        "depot_name",
        "customs_hold",
    ),
    states=(("Delay", "Y"), ("Breakdown", "B"), ("Arrival", "A"), ("Refusal", "R")),
    areas=("Northgate", "Riverside", "Uplands"),
    permitted_areas=("Northgate", "Riverside", "Uplands"),
    flag="customs hold",
    definition="marker",
)


def _release(d: int):
    return VANS if d == 55 else binding(d)


def _and(*items: list) -> list:
    return ["and", *items]


def _entities(outs: dict, cond: list) -> dict:
    return dict(steps=[["group", ["entity"], outs], ["filter", cond]], result=["distinct", "entity"])


# Countable state mentions with independent quantities and negation. The grounder refuses each:
# a state named as a noun carries no event noun for its number, so nothing composed before.

_EXACT_ROWS = [
    *(row("e1", d, "X1") for d in (1, 2)),  # exactly two
    *(row("e2", d, "X1") for d in (1, 2, 3)),
    *(row("e4", d, "X1") for d in (1, 2, 3)),
    row("e3", 1, "X1"),
    row("e3", 2, "X2"),
]


def _exact(code: str, other: str) -> list[dict]:
    return [dict(x, status={"X1": code, "X2": other}[x["status"]]) for x in _EXACT_ROWS]


NOMINAL = (
    (53, "How many weather stations recorded exactly two Drifts?", _exact("D", "W"), 1, "D"),
    (51, "How many fabric batches had exactly two Rinses?", _exact("R", "T"), 1, "R"),
    (55, "How many delivery vans had exactly two Delays?", _exact("Y", "A"), 1, "Y"),
    (55, "Count delivery vans with exactly 2 Breakdowns.", _exact("B", "A"), 1, "B"),
)


@pytest.mark.parametrize("d,q,rows,expected,code", NOMINAL)
def test_a_countable_state_mention_reaches_exact_public_choices(d, q, rows, expected, code):
    r = _release(d)
    with pytest.raises(ValueError):
        ground(lexical(q, r).text, r, windows=True, opened=True)  # the legacy span grounding
    with pytest.raises(ValueError):
        ground(q, r)  # and the established synthesis grounding
    found = normalize(q, r)
    assert found.chart and found.text != q
    assert all(q[e.start : e.end] == e.source and e.role.startswith("chart:") for e in found.edits)
    # Every word of the question lies in exactly one typed constituent.
    covered = sorted((e.start, e.end) for e in found.edits)
    assert covered[0][0] == 0 and covered[-1][1] == len(q.rstrip())
    assert all(a[1] <= b[0] for a, b in zip(covered, covered[1:], strict=False))
    right = _counted(code, "eq", 2)
    assert evaluate(right, rows) == expected
    assert violations(q, r, right) == ()
    composed = compose(q, r)
    assert composed.stage == "composed", composed.reason
    assert all(evaluate(x["typed"], rows) == expected for x in composed.options.values())
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)
    for wrong in (_counted(code, "ge", 2), _counted(code, "ge", 1), _counted(code, "eq", 3)):
        assert evaluate(wrong, rows) != expected
        assert violations(q, r, wrong) != () and _blocked(q, r, wrong)


_MIXED_ROWS = [
    *(row("e1", d, "P1") for d in (1, 2)),  # two of P1, none of P2: qualifies
    *(row("e2", d, "P1") for d in (1, 2)),
    row("e2", 3, "P2"),  # has P2
    row("e3", 1, "P1"),  # one P1 only
    row("e4", 1, "P2"),
    row("e4", 2, "P3"),
    *(row("e5", d, s) for d, s in ((1, "P1"), (2, "P1"), (3, "P2"), (4, "P2"))),
]


def _mixed(first: str, second: str) -> list[dict]:
    return [dict(x, status={"P1": first, "P2": second, "P3": "Z"}[x["status"]]) for x in _MIXED_ROWS]


MIXED = (
    (53, "How many weather stations recorded more than one Drift and no Leaks?", "D", "W"),
    (55, "How many delivery vans had at least two Breakdowns but never had a Refusal?", "B", "R"),
    (51, "Count fabric batches with multiple Tints and without any Fixes.", "T", "X"),
    (55, "How many delivery vans that did not record any Refusal had two or more Breakdowns?", "B", "R"),
)


@pytest.mark.parametrize("d,q,first,second", MIXED)
def test_several_predicates_keep_their_own_quantity_and_polarity(d, q, first, second):
    r = _release(d)
    rows = _mixed(first, second)
    found = normalize(q, r)
    assert found.chart, span_chart.refusal(q, r)
    outs = {"v0": ["count_if", _state(first)], "v1": ["count_if", _state(second)]}
    right = _entities(outs, _and(["ge", "v0", 2], ["eq", "v1", 0]))
    assert evaluate(right, rows) == 1
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 1 for p in admitted)
    # The absence ignored, the absence as existence, and the count dropped: each blocked.
    for wrong in (
        _entities(outs, ["ge", "v0", 2]),
        _entities(outs, _and(["ge", "v0", 2], ["ge", "v1", 1])),
        _entities(outs, ["eq", "v1", 0]),
    ):
        assert evaluate(wrong, rows) != 1
        assert violations(q, r, wrong) != () and _blocked(q, r, wrong)


def test_a_per_event_amount_is_never_a_per_entity_total():
    d = 53
    r = binding(d)
    q = "How many weather stations recorded at least two Drifts costing more than 100 cents?"
    rows = [
        row("s1", 1, "D", cents=150),
        row("s1", 2, "D", cents=150),  # two costly Drift checks
        row("s2", 1, "D", cents=150),
        row("s2", 2, "D", cents=60),  # one costly, a total above 100
        row("s3", 1, "D", cents=50),
    ]
    assert normalize(q, r).chart, span_chart.refusal(q, r)
    costly = _and(_state("D"), ["gt", "cents", 100])
    right = _entities({"v0": ["count_if", costly]}, ["ge", "v0", 2])
    total = _entities(
        {"v0": ["count_if", _state("D")], "v1": ["sum", ["if", _state("D"), "cents", 0]]},
        _and(["ge", "v0", 2], ["gt", "v1", 100]),
    )
    assert evaluate(right, rows) == 1 and evaluate(total, rows) == 2
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 1 for p in admitted)
    assert violations(q, r, total) != () and _blocked(q, r, total)


# Count by day: an existential day, never every day, and never the whole history.

_DAY_ROWS = [
    row("e1", 1, "X"),
    row("e1", 1, "X"),  # two on one day
    row("e2", 1, "X"),
    row("e2", 2, "X"),  # two across days
    row("e3", 1, "X"),
]


@pytest.mark.parametrize(
    "d,q,code",
    [
        (53, "How many weather stations recorded multiple Drift checks on at least one day?", "D"),
        (55, "How many delivery vans had two or more Delays on a single day?", "Y"),
        (51, "How many fabric batches had at least two Tints on the same day?", "T"),
    ],
)
def test_an_existential_day_count_reaches_the_daily_choices(d, q, code):
    r = _release(d)
    rows = [dict(x, status=code) for x in _DAY_ROWS]
    assert normalize(q, r).chart, span_chart.refusal(q, r)
    counted = {"v0": ["count_if", _state(code)]}
    daily = dict(DAILY_PLAN, steps=[["group", ["entity", "day"], counted], ["filter", ["ge", "v0", 2]]])
    across = _counted(code, "ge", 2)
    assert evaluate(daily, rows) == 1 and evaluate(across, rows) == 2
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 1 for p in admitted)
    assert violations(q, r, across) != () and _blocked(q, r, across)


# Peaks: over the groups the wording names, every admitted plan exact.

_PEAK_ROWS = [
    row("e1", 1, "X", "A1"),
    row("e1", 1, "X", "A1"),
    row("e1", 2, "X", "A2"),  # e1: three, two on day 1
    row("e2", 1, "X", "A2"),
    row("e2", 3, "X", "A2"),
    row("e3", 1, "Z", "A1"),
]


def test_a_peak_over_days_with_a_countable_state_reaches_its_choice():
    d = 53
    r = binding(d)
    q = "What is the highest number of Drifts recorded on the same day?"
    rows = [dict(x, status="D" if x["status"] == "X" else "W") for x in _PEAK_ROWS]
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "peak" and chart.keys == ("day",)
    per_day = dict(
        steps=[["group", ["day"], {"v0": ["count_if", _state("D")]}], ["group", [], {"v1": ["max", "v0"]}]],
        result=["sum", "v1"],
    )
    assert evaluate(per_day, rows) == 3
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == 3 for p in admitted)


@pytest.mark.parametrize(
    "d,q,keys",
    [
        (55, "What is the highest number of Breakdowns recorded by one delivery van?", ("entity",)),
        (53, "What is the highest number of Leaks recorded by a single weather station?", ("entity",)),
        (55, "What is the highest number of Delays recorded per day?", ("day",)),
        (
            53,
            "What is the highest number of Drifts recorded by one weather station on the same day?",
            ("entity", "day"),
        ),
    ],
)
def test_a_peak_reads_its_grain_and_offers_only_exact_plans(d, q, keys):
    r = _release(d)
    chart = span_chart.read(q, r)
    assert chart is not None and chart.keys == keys
    (pred,) = chart.preds
    assert pred.state >= 0 and pred.lo == 1 and pred.hi is None
    assert chart.programs[0].startswith(f"group {'+'.join(keys)}; report max(rows(p1))")
    for plan in _admitted(q, r):
        assert span_chart.met(chart, plan, r)


# The chart's own obligations, read from a plan independently of every reader.


def test_the_obligations_bind_grain_report_atoms_and_intervals():
    r = binding(53)
    q = "How many weather stations recorded more than one Drift and no Leaks?"
    chart = span_chart.read(q, r)
    assert chart is not None and chart.head == "entities" and len(chart.preds) == 2
    outs = {"v0": ["count_if", _state("D")], "v1": ["count_if", _state("W")]}
    right = _entities(outs, _and(["gt", "v0", 1], ["eq", "v1", 0]))
    assert span_chart.met(chart, right, r)
    assert span_chart.met(chart, _entities(outs, _and(["ge", "v0", 2], ["le", "v1", 0])), r)
    wrong = (
        _entities(outs, _and(["ge", "v0", 1], ["eq", "v1", 0])),  # a bound off by one
        _entities(outs, ["gt", "v0", 1]),  # the absence dropped
        _entities(  # another state counted
            {"v0": ["count_if", _state("V")], "v1": outs["v1"]}, _and(["gt", "v0", 1], ["eq", "v1", 0])
        ),
        dict(right, steps=[["group", ["entity", "day"], outs], right["steps"][1]]),  # another grain
        dict(right, result=["count"]),  # another report
        dict(right, steps=[["filter", _state("D")], *right["steps"]]),  # a row filter before an absence
    )
    assert not any(span_chart.met(chart, x, r) for x in wrong)


# Refusals: what the grammar does not read keeps its earlier outcome, named.


@pytest.mark.parametrize(
    "q,reason",
    [
        ("How many weather stations recorded a Drift check more than once, every day?", "universal-days"),
        ("Count weather stations recording at least two Drift checks each day.", "universal-days"),
        ("How many weather stations recorded two Drifts?", "bare-number"),
        ("How many weather stations recorded a Drift check twice?", "bare-multiplier"),
        ("How many weather stations recorded Drift or Leak checks?", "pooled-values"),
        (
            "How many weather stations recorded a Leak check and Drift checks at least twice?",
            "multiplier-scope",
        ),
        ("How many weather stations recorded exactly two Drifts and a storm?", "no-event-reference"),
        ("How many weather stations recorded no Drifts on the same day?", "absence-on-one-day"),
        ("What is the lowest number of Drifts recorded on the same day?", "min-peak"),
        ("For weather stations with a Drift, what is the highest number of Leaks by network?", "head"),
    ],
)
def test_the_chart_names_what_it_does_not_read(q, reason):
    r = binding(53)
    assert span_chart.read(q, r) is None and span_chart.refusal(q, r) == reason
    assert not normalize(q, r).chart


def test_a_status_with_an_article_is_one_counted_event_phrase():
    r = binding(53)
    chart = span_chart.read("How many weather stations recorded a Drift at least twice?", r)
    assert chart is not None and chart.text == "How many weather stations recorded at least 2 Drift checks?"
    assert chart.programs == ("group entity; qualify n1(rows(p1)); report groups",)


def test_the_chart_never_replaces_a_question_the_earlier_readers_compose():
    r = binding(53)
    q = "How many weather stations recorded at least 2 Drift checks on the same day?"
    assert span_chart.read(q, r) is not None and not normalize(q, r).chart
    assert span_chart.legacy_reads(q, r)


def test_hazards_and_unknown_words_stop_the_chart():
    r = binding(53)
    for q in (
        "How many urgent weather stations recorded exactly two Drifts?",
        "How many weather stations recorded exactly two Drifts at a coastal network?",
    ):
        assert span_chart.read(q, r) is None
        assert not normalize(q, r).chart


def test_the_audit_records_the_chart_reading():
    r = binding(53)
    q = "How many weather stations recorded exactly two Drifts?"
    found = span_path.audit(q, r)
    assert found["chart"]["read"] and found["normal"]["chart"]
    assert found["chart"]["programs"] == ["group entity; qualify n1(rows(p1)); report groups"]
    refused = span_path.audit("How many weather stations recorded two Drifts?", r)
    assert not refused["chart"]["read"] and refused["chart"]["reason"] == "bare-number"
