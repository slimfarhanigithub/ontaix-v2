"""Ownership of every cue by its own clause, decided on every public wire and numerically.

Questions are invented for QA over the synthetic release bindings (my own wordings and values,
in three released domains). Grounding, the reader, the parser, the checker, lowering and the
guards are the real modules; nothing is patched. Every plan is also run by a small evaluator
(trial.span_eval) over rows built so that each wrong reading gives another number than the
right one; a supported question must reach a public option, and every option it reaches must
give the right number.
"""

import pytest

from trial import span_parse, span_path
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_eval import evaluate, row
from trial.span_guard import violations
from trial.span_reader import reading
from trial.span_scope import equivalent
from trial.suggestion_catalog import compact

_CAP = 48
_ADMITTED = Decision("sql", True, "0" * 64, sql="SELECT 1")


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _values(props: dict) -> list[dict]:
    keys = sorted(props)
    lists: list[list] = []
    for k in keys:
        spec = props[k]
        if "enum" in spec:
            lists.append(list(spec["enum"]))
        elif "const" in spec:
            lists.append([spec["const"]])
        elif spec.get("type") == "object" and isinstance(spec.get("properties"), dict):
            lists.append(_values(spec["properties"]))
        else:
            return []
    out: list[dict] = [{}]
    for k, options in zip(keys, lists, strict=True):
        out = [dict(x, **{k: v}) for x in out for v in options][:_CAP]
    return out


def _admitted(q: str, r) -> list[dict]:
    """Every typed plan a public reply admits, each decided and reviewed the same way."""
    out = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            reply = _reply(**obj)
            decided = span_path.decide(q, reply, r)
            chosen = span_path.program(q, reply, r)
            assert (decided.kind == "sql") == (chosen is not None)
            if chosen is not None:
                out.append(chosen["typed"])
    return out


def _blocked(q: str, r, plan: dict) -> bool:
    decided = span_path.guarded(q, r, _ADMITTED, dict(typed=plan))
    return decided.kind == "blocked" and decided.attempted and decided.sql is None


_PASSED = ["eq", "status", ["state", "V"]]
_DRIFT = ["eq", "status", ["state", "D"]]
_LEAK = ["eq", "status", ["state", "W"]]
_RIDGE = ["eq", "area", ["place", "Ridge"]]
_COSTLY = ["gt", "cents", 100]


# 1. Area polarity and quantifier polarity, each owned by its own clause, with a price threshold.

ROWS = [
    *(row("s1", 1, s, a, c) for s, a, c in (("V", "Ridge", 0), ("D", "Dune", 150))),
    *(row("s2", 1, s, a, c) for s, a, c in (("V", "Ridge", 0), ("D", "Dune", 60), ("D", "Dune", 60))),
    *(row("s3", 1, s, a, c) for s, a, c in (("V", "Marsh", 0), ("D", "Dune", 150))),
    row("s4", 1, "V", "Marsh"),
    row("s5", 1, "V", "Ridge"),
    *(row("s6", 1, s, a, c) for s, a, c in (("V", "Marsh", 0), ("D", "Dune", 60), ("D", "Dune", 60))),
    *(row("s7", 1, s, a, c) for s, a, c in (("V", "Marsh", 0), ("D", "Dune", 150))),
    *(row("s8", 1, s, a, c) for s, a, c in (("V", "Marsh", 0), ("D", "Dune", 150))),
    row("s9", 1, "V", "Marsh"),
    row("s10", 1, "V", "Marsh"),
]
# (area written, quantifier written, expected stations)
COMBINATIONS = (
    ("at Ridge", "a", 1),
    ("at Ridge", "no", 2),
    ("not at Ridge", "a", 3),
    ("not at Ridge", "no", 4),
)


def _question(area: str, quantifier: str) -> str:
    return (
        f"How many weather stations recorded a Passed check {area} and {quantifier} Drift check "
        "costing more than 100 cents on the same day?"
    )


def _plan(area_positive: bool, exists: bool, summed: bool = False) -> dict:
    place = _RIDGE if area_positive else ["not", _RIDGE]
    second = ["sum", ["if", _DRIFT, "cents", 0]] if summed else ["count_if", ["and", _DRIFT, _COSTLY]]
    if summed:
        test = ["gt", "v1", 100] if exists else ["le", "v1", 100]
    else:
        test = ["ge", "v1", 1] if exists else ["eq", "v1", 0]
    return dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", ["and", _PASSED, place]], "v1": second}],
            ["filter", ["and", ["ge", "v0", 1], test]],
        ],
        result=["distinct", "entity"],
    )


@pytest.mark.parametrize("area,quantifier,expected", COMBINATIONS)
def test_each_area_and_quantifier_combination_is_read_and_answered_exactly(area, quantifier, expected):
    d = 53
    q = _question(area, quantifier)
    r = binding(d)
    positive, exists = area == "at Ridge", quantifier == "a"
    right = _plan(positive, exists)
    wrongs = (
        _plan(positive, not exists),  # the quantifier's polarity swapped
        _plan(positive, exists, summed=True),  # the charges summed instead of one event's amount
        _plan(not positive, exists),  # the area's polarity swapped
    )
    # The populations separate every reading.
    assert evaluate(right, ROWS) == expected
    assert all(evaluate(w, ROWS) != expected for w in wrongs)
    # One reading of the question, the right one.
    found = reading(q, r)
    assert found.roles is not None and not found.roles.gaps
    parsed = span_parse.parse(found, r, True)
    assert len(parsed.plans) == 1 and equivalent(parsed.plans[0], right), parsed.texts
    # Guards on every wire: the right plan passes, each wrong one is blocked.
    assert violations(q, r, right) == ()
    for w in wrongs:
        assert "scope" in violations(q, r, w) and _blocked(q, r, w)
    # A supported question reaches a public option, and every option gives the right number.
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, ROWS) == expected for p in admitted)


def test_the_absence_of_an_expensive_event_admits_an_explicit_none_written_program():
    d = 53
    q = _question("at Ridge", "no")
    r = binding(d)
    # p1 Passed, p2 Ridge, p3 Drift, n1 the per-event amount.
    text = "group entity+day; qualify any(p1 and p2) and none(p3 and n1(cents)); report distinct(entity)"
    found = span_path.check(q, text, r)
    assert found["verdict"] == "admitted", found
    assert evaluate(found["typed"], ROWS) == 2
    # Its presence and its total are never admitted.
    for wrong in (
        "group entity+day; qualify any(p1 and p2) and any(p3 and n1(cents)); report distinct(entity)",
        "group entity+day; qualify any(p1 and p2) and n1(sum(cents,p3)); report distinct(entity)",
    ):
        assert span_path.check(q, wrong, r)["verdict"] != "admitted", wrong


# 2. A day relation with the parent's own day: each row's day, or one exact extreme.

_PAUSED = ["eq", "status", ["state", "P"]]


def _rows_plan(before: list, cond: list | None = None) -> dict:
    tests = ["and", _PAUSED, *before]
    return dict(
        grain="parent",
        before=[["filter", tests]],
        rollup={"v0": ["count"]},
        steps=[["filter", cond or ["ge", "v0", 1]]],
        result=["count"],
    )


def _extreme_plan(kind: str, tests: list) -> dict:
    return dict(
        grain="parent",
        rollup={"v0": [kind, ["if", _PAUSED, "day"]]},
        steps=[["filter", ["and", *tests] if len(tests) > 1 else tests[0]]],
        result=["count"],
    )


_PARENTS = {"o1": 0, "o2": 0, "o3": 0}
_PARENT_ROWS = [
    row("o1", 2, "P"),
    row("o1", 7, "P"),  # +2 and +7: the latest is outside a 5-day window
    row("o2", 0, "P"),
    row("o2", 2, "P"),  # 0 and +2: the earliest is not after the day
    row("o3", -3, "P"),  # only before the day
]


def test_a_bounded_existence_relative_to_the_parent_day_is_never_an_extreme():
    d = 52
    q = "How many work orders had a Paused operation within 5 days after their request day?"
    r = binding(d)
    window = [["ge", ["days", "opened", "day"], 1], ["le", ["days", "opened", "day"], 5]]
    right = _rows_plan(window)
    latest = _extreme_plan("max", [["gt", "v0", "opened"], ["le", ["days", "opened", "v0"], 5]])
    earliest = _extreme_plan("min", [["gt", "v0", "opened"], ["le", ["days", "opened", "v0"], 5]])
    assert evaluate(right, _PARENT_ROWS, _PARENTS) == 2
    assert evaluate(latest, _PARENT_ROWS, _PARENTS) == 1
    assert evaluate(earliest, _PARENT_ROWS, _PARENTS) == 1
    assert violations(q, r, right) == ()
    for wrong in (latest, earliest):
        assert "order" in violations(q, r, wrong) and _blocked(q, r, wrong)


@pytest.mark.parametrize(
    "cue,exact,inexact,expected",
    [
        ("after", "max", "min", 2),
        ("before", "min", "max", 2),
    ],
)
def test_an_unbounded_existence_allows_exactly_one_extreme(cue, exact, inexact, expected):
    d = 52
    q = f"How many work orders had a Paused operation {cue} their request day?"
    r = binding(d)
    op = "gt" if cue == "after" else "lt"
    rows = [*_PARENT_ROWS, row("o2", -1, "P")]
    right = _rows_plan([[op, "day", "opened"]])
    good = _extreme_plan(exact, [[op, "v0", "opened"]])
    bad = _extreme_plan(inexact, [[op, "v0", "opened"]])
    assert evaluate(right, rows, _PARENTS) == expected == evaluate(good, rows, _PARENTS)
    assert evaluate(bad, rows, _PARENTS) != expected
    assert violations(q, r, right) == () and violations(q, r, good) == ()
    assert violations(q, r, bad) != () and _blocked(q, r, bad)


def test_a_named_extreme_of_the_target_is_that_extreme_only():
    d = 52
    q = "How many work orders had their latest Paused operation within 5 days after their request day?"
    r = binding(d)
    latest = _extreme_plan("max", [["gt", "v0", "opened"], ["le", ["days", "opened", "v0"], 5]])
    some_row = _rows_plan([["ge", ["days", "opened", "day"], 1], ["le", ["days", "opened", "day"], 5]])
    assert violations(q, r, latest) == ()
    assert violations(q, r, some_row) != ()


# 3. A peak over calendar days: the written rows in each day, never all rows of chosen days.

_TINTED = ["eq", "status", ["state", "T"]]
_RINSED = ["eq", "status", ["state", "R"]]


def test_a_peak_over_days_counts_the_written_rows_and_never_selects_days():
    d = 51
    q = "What is the highest number of Tinted treatments recorded on the same day?"
    r = binding(d)
    rows = [row("b1", 1, "T"), row("b1", 1, "R"), row("b2", 1, "R"), row("b1", 2, "T"), row("b2", 2, "T")]
    conditional = dict(
        steps=[["group", ["day"], {"v0": ["count_if", _TINTED]}], ["group", [], {"v1": ["max", "v0"]}]],
        result=["sum", "v1"],
    )
    filtered = dict(
        steps=[
            ["filter", _TINTED],
            ["group", ["day"], {"v0": ["count"]}],
            ["group", [], {"v1": ["max", "v0"]}],
        ],
        result=["sum", "v1"],
    )
    all_rows = dict(
        steps=[
            ["group", ["day"], {"v0": ["count"], "v1": ["count_if", _TINTED]}],
            ["filter", ["ge", "v1", 1]],
            ["group", [], {"v2": ["max", "v0"]}],
        ],
        result=["sum", "v2"],
    )
    assert evaluate(conditional, rows) == evaluate(filtered, rows) == 2
    assert evaluate(all_rows, rows) == 3
    assert violations(q, r, conditional) == () and violations(q, r, filtered) == ()
    assert "peak-rows" in violations(q, r, all_rows) and _blocked(q, r, all_rows)
    other = dict(
        steps=[["group", ["day"], {"v0": ["count_if", _RINSED]}], ["group", [], {"v1": ["max", "v0"]}]],
        result=["sum", "v1"],
    )
    assert "peak-rows" in violations(q, r, other)


def test_a_qualified_two_grain_question_stays_refused():
    d = 53
    q = (
        "For weather stations with at least 2 Drift checks on the same day, how many Leak checks "
        "were recorded?"
    )
    r = binding(d)
    assert not compose(q, r).options and _admitted(q, r) == []


# 4. A bounded alternative split, reaching the public API with a verified plan.

ALTERNATIVE_SPLITS = (
    (
        53,
        "How many weather stations with at least 2 Drift checks also recorded a Leak check at Ridge?",
        [
            *(row("s1", 1, s, a) for s, a in (("D", "Dune"), ("D", "Dune"), ("W", "Ridge"))),
            *(row("s2", 1, s, a) for s, a in (("D", "Dune"), ("D", "Dune"), ("W", "Dune"))),
            *(row("s3", 1, s, a) for s, a in (("D", "Dune"), ("W", "Ridge"))),
        ],
        1,
    ),
    (
        51,
        "How many fabric batches with at least 2 Tinted treatments also logged a Rinsed treatment at Amber?",
        [
            *(row("b1", 1, s, a) for s, a in (("T", "Lichen"), ("T", "Lichen"), ("R", "Amber"))),
            *(row("b2", 1, s, a) for s, a in (("T", "Lichen"), ("R", "Lichen"))),
        ],
        1,
    ),
)


@pytest.mark.parametrize("d,q,rows,expected", ALTERNATIVE_SPLITS)
def test_an_alternative_split_is_read_once_and_answered_publicly(d, q, rows, expected):
    r = binding(d)
    found = reading(q, r)
    assert found.roles is not None and not found.roles.gaps
    assert [c.kind for c in found.roles.clauses] == ["count", "exists"]
    parsed = span_parse.parse(found, r)
    assert len(parsed.plans) == 1
    assert evaluate(parsed.plans[0], rows) == expected
    composed = compose(q, r)
    assert composed.stage == "composed", composed.reason
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)
