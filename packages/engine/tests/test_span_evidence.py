"""Evidence-based clause boundaries, signed membership, parent coverage and day sets.

Questions are invented for QA over the synthetic release bindings (my own wordings and values, in
three released domains). The real reader, parser, checker, lowering and guards are used;
nothing is patched. Each plan is run by trial.span_eval over rows built so that each wrong
reading gives another number; a supported question must reach a public option, and every
option it reaches must give the right number.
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


def _state(code: str) -> list:
    return ["eq", "status", ["state", code]]


def _place(name: str) -> list:
    return ["eq", "area", ["place", name]]


# 1. A new verb with its own subject: two events, two predicates.

SEPARATE = (
    (
        53,
        "How many weather stations with at least 3 Passed checks also recorded a check at Marsh?",
        "V",
        "Marsh",
        [
            *(row("s1", d, "V", "Dune") for d in (1, 2, 3)),
            row("s1", 4, "D", "Marsh"),  # three Passed elsewhere and one other check at Marsh
            *(row("s2", d, "V", "Dune") for d in (1, 2, 3)),  # nothing at Marsh
            *(row("s3", d, "V", "Dune") for d in (1, 2)),
            row("s3", 3, "V", "Marsh"),  # only 3 Passed if the Marsh check is one of them
        ],
        2,
    ),
    (
        51,
        "How many fabric batches with at least 3 Tinted treatments also recorded a treatment at Amber?",
        "T",
        "Amber",
        [
            *(row("b1", d, "T", "Lichen") for d in (1, 2, 3)),
            row("b1", 4, "R", "Amber"),
            *(row("b2", d, "T", "Lichen") for d in (1, 2, 3)),
        ],
        1,
    ),
)


@pytest.mark.parametrize("d,q,status,place,rows,expected", SEPARATE)
def test_a_new_verb_keeps_its_own_subject(d, q, status, place, rows, expected):
    r = binding(d)
    right = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", _state(status)], "v1": ["count_if", _place(place)]}],
            ["filter", ["and", ["ge", "v0", 3], ["ge", "v1", 1]]],
        ],
        result=["distinct", "entity"],
    )
    merged = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["and", _state(status), _place(place)]]}],
            ["filter", ["ge", "v0", 3]],
        ],
        result=["distinct", "entity"],
    )
    assert evaluate(right, rows) == expected and evaluate(merged, rows) != expected
    found = reading(q, r)
    assert found.roles is not None and not found.roles.gaps
    assert [c.kind for c in found.roles.clauses] == ["count", "exists"]
    parsed = span_parse.parse(found, r)
    assert len(parsed.plans) == 1 and evaluate(parsed.plans[0], rows) == expected
    assert violations(q, r, right) == ()
    assert "scope" in violations(q, r, merged) and _blocked(q, r, merged)
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, rows) == expected for p in admitted)


def test_one_event_with_its_place_stays_one_clause():
    d = 53
    q = "How many weather stations recorded at least 3 Passed checks at Marsh?"
    found = reading(q, binding(d))
    assert found.roles is not None and [c.kind for c in found.roles.clauses] == ["count"]
    assert len(found.roles.clauses[0].values) == 2


# 2. The report's day set: those same days, or another set (refused).

_TWO_DAYS = [
    *(row("s1", 1, "V") for _ in range(3)),
    row("s1", 1, "D"),
    row("s1", 2, "D"),  # a Drift check on another day
    row("s2", 1, "V"),
    row("s2", 1, "D"),
]


def test_a_report_on_those_same_days_shares_the_qualifying_grain():
    d = 53
    q = (
        "For weather stations with at least 3 Passed checks on the same day, how many Drift checks "
        "were recorded on those same days?"
    )
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    admitted = _admitted(q, r)
    assert admitted and all(evaluate(p, _TWO_DAYS) == 1 for p in admitted)


def test_a_report_on_other_days_is_refused_on_every_wire():
    d = 53
    q = (
        "For weather stations with at least 3 Passed checks on the same day, how many Drift checks "
        "were recorded on other days?"
    )
    r = binding(d)
    assert not compose(q, r).options and _admitted(q, r) == []
    narrowed = dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", _state("V")], "v1": ["count_if", _state("D")]}],
            ["filter", ["ge", "v0", 3]],
        ],
        result=["sum", "v1"],
    )
    assert evaluate(narrowed, _TWO_DAYS) == 1  # the qualifying day, not the other one
    assert "unsupported:two-grain-report" in violations(q, r, narrowed) and _blocked(q, r, narrowed)
    reply = _reply(plan="group entity+day; qualify n1(rows(p1)); report rows(p2)")
    decided = span_path.decide(q, reply, r)
    assert decided.kind != "sql" and decided.sql is None and span_path.program(q, reply, r) is None


# 3. A peak over days counts the written rows with their sign.


def test_a_peak_of_the_complement_is_never_the_peak_of_the_rows():
    d = 53
    q = "What is the highest number of Passed checks recorded on the same day?"
    r = binding(d)
    rows = [
        *(row("s1", 1, "V") for _ in range(2)),
        *(row("s1", 1, "D") for _ in range(3)),
        row("s2", 2, "V"),
    ]

    def peak(pred: list) -> dict:
        return dict(
            steps=[["group", ["day"], {"v0": ["count_if", pred]}], ["group", [], {"v1": ["max", "v0"]}]],
            result=["sum", "v1"],
        )

    right, complement = peak(_state("V")), peak(["not", _state("V")])
    either = peak(["or", _state("V"), _state("D")])
    assert evaluate(right, rows) == 2 and evaluate(complement, rows) == 3 and evaluate(either, rows) == 5
    assert violations(q, r, right) == ()
    for wrong in (complement, either):
        assert "peak-rows" in violations(q, r, wrong) and _blocked(q, r, wrong)


# 4. Parent coverage restated, and a second absence that is a real predicate.

_COMPLETED, _PAUSED, _PULLEY = _state("C"), _state("P"), _place("Pulley")
_ORDERS = {"o1": 0, "o2": 0, "o3": 0}
_OPERATIONS = [
    row("o1", 1, "C", "Pulley"),  # a Completed operation at Pulley: excluded
    row("o2", 1, "C", "Spindle"),  # elsewhere: kept
    row("o2", 2, "P", "Spindle"),
    # o3 has no operation at all: kept only where parents without children are counted
]


def _absent(*preds: list) -> dict:
    rollup = {f"v{i}": ["count_if", p] for i, p in enumerate(preds)}
    tests = [["eq", f"v{i}", 0] for i in range(len(preds))]
    return dict(
        grain="parent",
        rollup=rollup,
        steps=[["filter", tests[0] if len(tests) == 1 else ["and", *tests]]],
        result=["count"],
    )


def test_a_coverage_clause_keeps_parents_without_children_and_is_no_second_absence():
    d = 52
    q = (
        "How many work orders had no Completed operations at Pulley, including orders with no "
        "operations at all?"
    )
    r = binding(d)
    right = _absent(["and", _COMPLETED, _PULLEY])
    detail = dict(
        grain="detail",
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["and", _COMPLETED, _PULLEY]]}],
            ["filter", ["eq", "v0", 0]],
        ],
        result=["distinct", "entity"],
    )
    assert evaluate(right, _OPERATIONS, _ORDERS) == 2
    assert violations(q, r, right) == ()
    assert "coverage" in violations(q, r, detail) and _blocked(q, r, detail)
    admitted = _admitted(q, r)
    assert admitted, "the coverage restatement must not turn a supported question into a skip"
    assert all(evaluate(p, _OPERATIONS, _ORDERS) == 2 for p in admitted)


def test_a_second_absence_written_as_a_predicate_is_still_required():
    d = 52
    q = "How many work orders had no Completed operations at Pulley and no Paused operations?"
    r = binding(d)
    both = _absent(["and", _COMPLETED, _PULLEY], _PAUSED)
    one = _absent(["and", _COMPLETED, _PULLEY])
    assert evaluate(both, _OPERATIONS, _ORDERS) == 1 and evaluate(one, _OPERATIONS, _ORDERS) == 2
    assert violations(q, r, both) == ()
    broken = violations(q, r, one)
    assert broken != () and _blocked(q, r, one)
