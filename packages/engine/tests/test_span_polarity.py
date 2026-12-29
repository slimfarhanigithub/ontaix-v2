"""Polarity, quantified subject and report grain, decided on every public wire and numerically.

Questions are invented for QA over the synthetic release bindings (my own wordings and values,
in two released domains). Grounding, the reader, the parser, the checker, lowering and the guards
are the real modules; nothing is patched. A small evaluator runs each admitted typed plan over
hand-built rows, so an admitted plan must give the right number on populations built to
separate "an event exists", "no event exists" and "an event with a negated attribute", and
"one event over N" from "a total over N".
"""

import pytest

from trial import span_parse, span_path, stage_path
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_guard import relations, violations
from trial.span_invariants import (
    absence_written,
    per_event_numbers,
    summed_per_event,
    zero_without_absence,
)
from trial.span_reader import reading
from trial.suggestion_catalog import compact
from trial.synth_check import Rejected, precheck
from trial.synth_ground import ground

_CAP = 48
_ADMITTED = Decision("sql", True, "0" * 64, sql="SELECT 1")


def _reply(**obj) -> dict:
    return payload(compact(obj))


# A small evaluator of the typed plan shapes used here: row filters, groups keyed by entity
# and day, count, count_if and conditional sums, group filters, and the results.


def _value(term: object, row: dict) -> object:
    if isinstance(term, list) and term[:1] in (["state"], ["place"]):
        return term[1]
    if isinstance(term, str):
        return row[{"status": "status", "area": "area", "cents": "cents", "day": "day"}[term]]
    return term


_CMP = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
}


def _holds(pred: object, row: dict) -> bool:
    assert isinstance(pred, list)
    op = pred[0]
    if op == "and":
        return all(_holds(x, row) for x in pred[1:])
    if op == "or":
        return any(_holds(x, row) for x in pred[1:])
    if op == "not":
        return not _holds(pred[1], row)
    return _CMP[op](_value(pred[1], row), _value(pred[2], row))


def _amount(term: object, row: dict) -> int:
    v = _value(term, row)
    assert isinstance(v, int)
    return v


def _aggregate(spec: list, rows: list[dict]) -> int:
    if spec[0] == "count":
        return len(rows)
    if spec[0] == "count_if":
        return sum(1 for x in rows if _holds(spec[1], x))
    assert spec[0] == "sum"
    inner = spec[1]
    if isinstance(inner, list) and inner[:1] == ["if"]:
        return sum(_amount(inner[2], x) for x in rows if _holds(inner[1], x))
    return sum(_amount(inner, x) for x in rows)


def _group_test(pred: list, out: dict) -> bool:
    op = pred[0]
    if op == "and":
        return all(_group_test(x, out) for x in pred[1:])
    a = out[pred[1]] if isinstance(pred[1], str) else pred[1]
    b = out[pred[2]] if isinstance(pred[2], str) else pred[2]
    return _CMP[op](a, b)


def evaluate(plan: dict, rows: list[dict]) -> int:
    """The number one plan returns over the rows (entity, day, status, area, cents)."""
    groups: dict[tuple, dict] | None = None
    keys: list[str] = []
    for step in plan["steps"]:
        if step[0] == "filter" and groups is None:
            rows = [x for x in rows if _holds(step[1], x)]
        elif step[0] == "group":
            keys = step[1]
            buckets: dict[tuple, list[dict]] = {}
            for x in rows:
                buckets.setdefault(tuple(x[k] for k in keys), []).append(x)
            groups = {k: {n: _aggregate(s, v) for n, s in step[2].items()} for k, v in buckets.items()}
        elif step[0] == "filter":
            assert groups is not None
            groups = {k: o for k, o in groups.items() if _group_test(step[1], o)}
        else:
            raise AssertionError(f"Unsupported step {step[0]}")
    result = plan["result"]
    if result == ["distinct", "entity"]:
        assert groups is not None and "entity" in keys
        return len({k[keys.index("entity")] for k in groups})
    if result == ["count"]:
        return len(rows) if groups is None else len(groups)
    assert groups is not None
    return sum(o[result[1]] for o in groups.values())


def _row(entity: str, day: int, status: str, area: str = "Dune", cents: int = 0) -> dict:
    return dict(entity=entity, day=day, status=status, area=area, cents=cents)


# The public decisions: every enumerable reply of the request, decided and reviewed.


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
_MARSH = ["eq", "area", ["place", "Marsh"]]


def _daily(conds: dict[str, list], filt: list) -> dict:
    return dict(
        steps=[["group", ["entity", "day"], conds], ["filter", filt]],
        result=["distinct", "entity"],
    )


# 1. One owner per negation: an event outside a place exists; it is not an absence.

NEGATED = (
    53,
    "How many weather stations recorded a Passed check and a Drift check not at Marsh on the same day?",
)
NEGATED_ROWS = [
    _row("s1", 1, "V"),
    _row("s1", 1, "D", "Ridge"),  # a Drift check outside Marsh on the same day: qualifies
    _row("s2", 1, "V"),  # a Passed-only day: no Drift check at all
    _row("s3", 1, "V"),
    _row("s3", 1, "D", "Marsh"),  # the only Drift check is at Marsh
    _row("s4", 1, "V"),
    _row("s4", 2, "D", "Ridge"),  # outside Marsh, but another day
    _row("s5", 3, "V"),
    _row("s5", 3, "D", "Marsh"),  # at Marsh again
]
NEGATED_RIGHT = _daily(
    {"v0": ["count_if", _PASSED], "v1": ["count_if", ["and", _DRIFT, ["not", _MARSH]]]},
    ["and", ["ge", "v0", 1], ["ge", "v1", 1]],
)
NEGATED_WRONG = (
    # No Drift check outside Marsh (an absence where an existence is written).
    _daily(
        {"v0": ["count_if", _PASSED], "v1": ["count_if", ["and", _DRIFT, ["not", _MARSH]]]},
        ["and", ["ge", "v0", 1], ["eq", "v1", 0]],
    ),
    # The place's polarity inverted.
    _daily(
        {"v0": ["count_if", _PASSED], "v1": ["count_if", ["and", _DRIFT, _MARSH]]},
        ["and", ["ge", "v0", 1], ["ge", "v1", 1]],
    ),
    # The place dropped.
    _daily(
        {"v0": ["count_if", _PASSED], "v1": ["count_if", _DRIFT]},
        ["and", ["ge", "v0", 1], ["ge", "v1", 1]],
    ),
)


def test_the_right_plan_is_right_and_every_wrong_one_is_wrong_on_the_populations():
    assert evaluate(NEGATED_RIGHT, NEGATED_ROWS) == 1
    assert all(evaluate(w, NEGATED_ROWS) != 1 for w in NEGATED_WRONG)


def test_a_negated_place_is_owned_by_its_value_and_never_becomes_an_absence():
    d, q = NEGATED
    r = binding(d)
    found = reading(q, r)
    assert found.roles is not None
    kinds = [c.kind for c in found.roles.clauses]
    assert kinds == ["exists", "exists"]
    second = found.roles.clauses[1]
    assert second.negated and [op for op, *_ in second.evidence].count("negation") == 1
    assert "absence" not in [op for op, *_ in second.evidence]
    assert not absence_written(stage_path._tokens(q, r))


def test_the_negated_place_question_is_answered_exactly_on_every_public_wire():
    d, q = NEGATED
    r = binding(d)
    assert violations(q, r, NEGATED_RIGHT) == ()
    for plan in NEGATED_WRONG:
        assert "scope" in violations(q, r, plan) and _blocked(q, r, plan)
    # The independent invariant names the absence on its own.
    assert zero_without_absence(stage_path._tokens(q, r), NEGATED_WRONG[0])
    assert "polarity" in violations(q, r, NEGATED_WRONG[0])
    admitted = _admitted(q, r)
    assert admitted, "a supported question must reach a public option"
    assert all(evaluate(p, NEGATED_ROWS) == 1 for p in admitted)


def test_a_true_absence_keeps_its_absence():
    d = 53
    q = "How many weather stations recorded no Drift check at Marsh?"
    tokens = stage_path._tokens(q, binding(d))
    assert absence_written(tokens)
    plan = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["and", _DRIFT, _MARSH]]}],
            ["filter", ["eq", "v0", 0]],
        ],
        result=["distinct", "entity"],
    )
    assert not zero_without_absence(tokens, plan)


# 2. A per-event subject: one event over the amount, never a total of several.

PER_EVENT = (
    53,
    "How many weather stations recorded a Passed check and any Drift check costing more than 50 "
    "cents on the same day?",
)
PER_EVENT_ROWS = [
    _row("s1", 1, "V"),
    _row("s1", 1, "D", cents=60),  # one Drift check over 50: qualifies
    _row("s2", 1, "V"),
    _row("s2", 1, "D", cents=30),
    _row("s2", 1, "D", cents=30),  # a total of 60, but no single check over 50
]
PER_EVENT_RIGHT = _daily(
    {"v0": ["count_if", _PASSED], "v1": ["count_if", ["and", _DRIFT, ["gt", "cents", 50]]]},
    ["and", ["ge", "v0", 1], ["ge", "v1", 1]],
)
PER_EVENT_SUMMED = _daily(
    {"v0": ["count_if", _PASSED], "v1": ["sum", ["if", _DRIFT, "cents", 0]]},
    ["and", ["ge", "v0", 1], ["gt", "v1", 50]],
)


def test_an_existential_amount_bounds_one_event_on_every_public_wire():
    d, q = PER_EVENT
    r = binding(d)
    assert evaluate(PER_EVENT_RIGHT, PER_EVENT_ROWS) == 1
    assert evaluate(PER_EVENT_SUMMED, PER_EVENT_ROWS) == 2
    tokens = stage_path._tokens(q, r)
    assert per_event_numbers(tokens) == {50}
    assert summed_per_event(tokens, PER_EVENT_SUMMED) and not summed_per_event(tokens, PER_EVENT_RIGHT)
    assert violations(q, r, PER_EVENT_RIGHT) == ()
    broken = violations(q, r, PER_EVENT_SUMMED)
    assert "per-event" in broken and _blocked(q, r, PER_EVENT_SUMMED)
    # The shared reading has one meaning only, and it is the per-event one.
    found = reading(q, r)
    parsed = span_parse.parse(found, r, True)
    assert len(parsed.texts) == 1 and "n1(cents)" in parsed.texts[0]
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, PER_EVENT_ROWS) == 1 for p in admitted)
    # A written total reply is an attempt, never an answer.
    total = "group entity+day; qualify any(p1) and n1(sum(cents,p2)); report distinct(entity)"
    decided = span_path.decide(q, _reply(plan=total), r)
    assert decided.kind != "sql" and decided.sql is None


def test_an_explicit_total_keeps_its_total_reading():
    d = 53
    q = "How many weather stations recorded a total adjustment of Drift checks above 50 cents?"
    tokens = stage_path._tokens(q, binding(d))
    assert per_event_numbers(tokens) == set()


# 3. A qualifying grain and a report grain that differ: one explicit unsupported decision.

TWO_GRAIN = (
    53,
    "For weather stations with at least 2 Drift checks on the same day, how many Passed checks "
    "were recorded?",
)


def test_a_daily_qualification_with_an_all_events_report_is_unsupported_on_every_wire():
    d, q = TWO_GRAIN
    r = binding(d)
    assert not compose(q, r).options
    # The parser names the refusal; a frame that reads one grain is refused by the guard instead.
    assert span_parse.parse(reading(q, r), r, True).reason in ("two-grain-report", "frame-read")
    narrowed = dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", _DRIFT], "v1": ["count_if", _PASSED]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["sum", "v1"],
    )
    every_event = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", _DRIFT], "v1": ["count_if", _PASSED]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["sum", "v1"],
    )
    for plan in (narrowed, every_event):
        assert "unsupported:two-grain-report" in violations(q, r, plan) and _blocked(q, r, plan)
    assert _admitted(q, r) == []
    for text in (
        "group entity+day; qualify n1(rows(p1)); report rows(p2)",
        "group entity; qualify n1(rows(p1)); report rows(p2)",
    ):
        reply = _reply(plan=text)
        decided = span_path.decide(q, reply, r)
        assert decided.kind != "sql" and decided.sql is None
        assert span_path.program(q, reply, r) is None
        found = span_path.check(q, text, r)
        assert found["verdict"] != "admitted"


def test_a_daily_qualification_reported_per_entity_stays_supported():
    d = 53
    q = "How many weather stations recorded at least 2 Drift checks on the same day?"
    r = binding(d)
    rows = [
        _row("s1", 1, "D"),
        _row("s1", 1, "D"),  # two on one day: qualifies
        _row("s2", 1, "D"),
        _row("s2", 2, "D"),  # two on two days: does not
    ]
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    plans = [x["typed"] for x in found.options.values()]
    assert plans and all(evaluate(p, rows) == 1 for p in plans)


# Cross-domain controls of the same polarity: a negated place and a per-event amount.


def test_the_same_polarity_holds_in_another_domain():
    d = 51
    q = (
        "How many fabric batches recorded a Tinted treatment and a Rinsed treatment not at Amber "
        "on the same day?"
    )
    r = binding(d)
    found = reading(q, r)
    assert found.roles is not None and [c.kind for c in found.roles.clauses] == ["exists", "exists"]
    parsed = span_parse.parse(found, r, True)
    assert parsed.texts and all("none(" not in t and "not p" in t for t in parsed.texts)
    for plan in parsed.plans:
        assert violations(q, r, plan) == ()


# The parent's own day for flat questions: plain and bounded, composed with exact endpoints.

PARENT_DAYS = (
    ("happened after their work order's request day", frozenset({1, 2, 3, 4, 5})),
    ("happened on or after their work order's request day", frozenset({0, 1, 2, 3, 4, 5})),
    ("were logged within 3 days after their work order's request day", frozenset({1, 2, 3})),
    ("were logged between 2 and 4 days after their work order's request day", frozenset({2, 3, 4})),
    ("were logged before their work order's request day", frozenset({-5, -4, -3, -2, -1})),
)


def _parent_days(plan: dict) -> set[int]:
    (rel,) = relations(plan)
    a, b, low, high = rel
    assert {a, b} == {"day", "opened"}
    out = set()
    for x in range(-5, 6):
        diff = x if b == "day" else -x
        if (low is None or diff >= low) and (high is None or diff <= high):
            out.add(x)
    return out


@pytest.mark.parametrize("tail,days", PARENT_DAYS)
def test_a_relation_to_the_parent_day_is_composed_with_its_exact_endpoints(tail, days):
    d = 52
    q = f"How many Cancelled operations {tail}?"
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    plans = [x["typed"] for x in found.options.values()]
    assert plans and all(_parent_days(p) == days for p in plans)
    assert all(violations(q, r, p) == () for p in plans)
    assert _admitted(q, r), "a supported parent-day question must reach a public option"


def test_the_default_checker_never_reads_a_parsed_window_or_parent_form():
    d = 52
    q = "How many Cancelled operations happened after their work order's request day?"
    r = binding(d)
    with pytest.raises(ValueError):
        ground(q, r)
    g = ground(q, r, windows=True, opened=True)
    with pytest.raises(Rejected):
        precheck(g, "report rows(p1 and day>opened)")
    precheck(g, "report rows(p1 and day>opened)", windows=True)
