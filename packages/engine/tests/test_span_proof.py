"""Proven equivalence to a checked frame reading: the restricted normal form and its mutations.

Questions are invented for QA over the synthetic release bindings, in three released domains.
Reference plans are the frame's own readings, lowered by the real modules. Mutations change one
structural fact of a correct plan (operator, threshold, sign, aggregate, unit, grain, a dropped
or cross-assigned term); every mutation must lose the proof and be blocked at the public decision
guard, while equivalent rewritings (aliases, prefilters, closed bounds, mirrored comparisons) keep
it. Nothing is patched.
"""

import copy

import pytest

from trial import span_path
from trial.candidate_adapter import Decision
from trial.portable_fixtures import binding
from trial.span_examples import (
    ABSENT,
    ABSENT_PLAN,
    AMBER_PLACE,
    COMPARED,
    COMPARED_PLAN,
    COUNTS_FILTERED,
    COUNTS_FILTERED_PLAN,
    LEAK,
    ORDERED,
    PARENT_VARIANTS,
    PAUSED,
    PEAK,
    PEAK_PLAN,
    PULLEY,
    RIDGE,
    SCOPED,
    SCOPED_PLAN,
)
from trial.span_guard import violations
from trial.span_scope import Verdict, equivalent, problems, proven, references, structure
from trial.synth_examples import BASIN, CANCELLED, COMPLETED, FIXED, RINSED, TINTED

# (domain, question, correct plan): grouped frames with thresholds, amounts, comparisons,
# absence at parent grain, anchors, and reported measures.
PROVEN = (
    (PEAK[0][0], PEAK[0][1], PEAK_PLAN),
    (SCOPED[0][0], SCOPED[0][1], SCOPED_PLAN),
    (COMPARED[0][0], COMPARED[0][1], COMPARED_PLAN),
    (ABSENT[0][0], ABSENT[0][1], ABSENT_PLAN),
    (COUNTS_FILTERED[0], COUNTS_FILTERED[1], COUNTS_FILTERED_PLAN),
    (ORDERED[5][0], ORDERED[5][1], ORDERED[5][3]),
    (PARENT_VARIANTS[1][0], PARENT_VARIANTS[1][1], PARENT_VARIANTS[1][3]),
    (PARENT_VARIANTS[2][0], PARENT_VARIANTS[2][1], PARENT_VARIANTS[2][3]),
)
_ADMITTED = Decision("sql", True, "0" * 64, sql="SELECT 1")


@pytest.mark.parametrize("d,q,plan", PROVEN)
def test_each_correct_plan_is_proven_against_the_frames_own_readings(d, q, plan):
    r = binding(d)
    assert references(q, r)
    assert proven(q, r, plan) is True
    assert "scope" not in violations(q, r, plan)


# Equivalent rewritings keep the proof.


# Plans are built fresh by small typed builders; no test mutates nested plan data in place.
Plan = dict[str, object]
Node = list[object]


def _inline_total() -> Plan:
    return dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", TINTED], "v1": ["sum", ["if", RINSED, "cents", 0]]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["sum", "v1"],
    )


def _aliased_total(alias: object) -> Plan:
    return dict(
        steps=[
            ["derive", {"c": alias}],
            ["group", ["entity"], {"q": ["count_if", TINTED], "s": ["sum", "c"]}],
            ["filter", ["gt", "q", 1]],
        ],
        result=["sum", "s"],
    )


def test_a_summed_conditional_alias_is_the_inline_conditional_sum():
    inline = _inline_total()
    assert equivalent(inline, _aliased_total(["if", RINSED, "cents", 0]))
    # The alias keeps its own predicate: another status, or a non-zero default, is not equivalent.
    assert not equivalent(inline, _aliased_total(["if", FIXED, "cents", 0]))
    assert not equivalent(inline, _aliased_total(["if", RINSED, "cents", 1]))
    # An alias of the amount itself is not its conditional.
    assert not equivalent(inline, _aliased_total("cents"))


def _compared(left: Node, right: Node, op: str = "gt") -> Plan:
    return dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", left], "v1": ["count_if", right]}],
            ["filter", [op, "v0", "v1"]],
        ],
        result=["distinct", "entity"],
    )


def _kept_compared(op: str = "lt") -> Plan:
    return dict(
        steps=[
            ["filter", AMBER_PLACE],
            ["group", ["entity"], {"a": ["count_if", RINSED], "b": ["count_if", TINTED]}],
            ["filter", [op, "a", "b"]],
        ],
        result=["distinct", "entity"],
    )


def test_a_row_prefilter_is_distributed_into_every_aggregate_it_feeds():
    both_sides = _compared(["and", TINTED, AMBER_PLACE], ["and", RINSED, AMBER_PLACE])
    kept = _kept_compared()
    # A strict comparison fails when both counts are zero, so an entity without an Amber row is
    # excluded either way: equal entity support is not needed.
    assert equivalent(both_sides, kept)
    # On one side only it is another comparison; and the prefilter changes a report too.
    one_side = _compared(["and", TINTED, AMBER_PLACE], RINSED)
    assert not equivalent(one_side, kept)
    # A non-strict comparison passes at zero against zero: the prefilter drops qualifying entities.
    loose = _compared(["and", TINTED, AMBER_PLACE], ["and", RINSED, AMBER_PLACE], "ge")
    assert not equivalent(loose, _kept_compared("le"))


def _detail(cond: Node) -> Plan:
    return dict(
        steps=[["group", ["entity"], {"v0": ["count_if", COMPLETED]}], ["filter", cond]],
        result=["distinct", "entity"],
    )


def _parent(cond: Node) -> Plan:
    return dict(
        grain="parent",
        rollup={"v0": ["count_if", COMPLETED]},
        steps=[["filter", cond]],
        result=["count"],
    )


def test_parent_and_entity_grain_agree_only_without_entities_that_have_no_rows():
    assert equivalent(_detail(["ge", "v0", 2]), _parent(["ge", "v0", 2]))
    # Zero children, or an upper bound: only the parent grain sees parents without any row.
    conds: tuple[Node, ...] = (["eq", "v0", 0], ["le", "v0", 1], ["lt", "v0", 3], ["ne", "v0", 2])
    for cond in conds:
        assert not equivalent(_detail(cond), _parent(cond)), cond


# Output grain: a window does not reduce rows to entities.


def _window_count(result: Node) -> Plan:
    return dict(
        steps=[["window", ["entity"], {"v0": ["count_if", TINTED]}], ["filter", ["ge", "v0", 2]]],
        result=result,
    )


def _group_count(result: Node, outputs: dict[str, object] | None = None) -> Plan:
    return dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", TINTED], **(outputs or {})}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=result,
    )


def test_a_window_count_summed_over_detail_rows_is_never_an_entity_total():
    # The per-entity count is repeated on each of the entity's rows; summing it over rows gives
    # count times row count, not the total of counts.
    squared = _window_count(["sum", "v0"])
    with pytest.raises(ValueError):
        structure(squared)
    assert not equivalent(squared, _group_count(["sum", "v0"]))
    assert not equivalent(_group_count(["sum", "v0"]), squared)
    # A row field summed over the qualifying entities' rows is their total: still proven.
    rows_total = _window_count(["sum", "cents"])
    assert equivalent(rows_total, _group_count(["sum", "v1"], {"v1": ["sum", "cents"]}))
    assert not equivalent(rows_total, _group_count(["sum", "v1"], {"v1": ["sum", "units"]}))


def test_a_window_after_a_reported_row_filter_has_no_normal_form():
    plan: Plan = dict(
        steps=[
            ["window", ["entity"], {"v0": ["count_if", TINTED]}],
            ["filter", ["and", ["ge", "v0", 2], RINSED]],
            ["window", ["entity"], {"v1": ["count"]}],
            ["filter", ["ge", "v1", 1]],
        ],
        result=["count"],
    )
    with pytest.raises(ValueError):
        structure(plan)


# Entity support: a prefilter removes entities that a zero-admitting condition would qualify.


def _filtered_first(cond: Node) -> Plan:
    return dict(
        steps=[["filter", AMBER_PLACE], ["group", ["entity"], {"a": ["count_if", TINTED]}], ["filter", cond]],
        result=["distinct", "entity"],
    )


def _conditional(cond: Node) -> Plan:
    return dict(
        steps=[["group", ["entity"], {"a": ["count_if", ["and", TINTED, AMBER_PLACE]]}], ["filter", cond]],
        result=["distinct", "entity"],
    )


@pytest.mark.parametrize("cond", [["ge", "a", 2], ["gt", "a", 0], ["eq", "a", 3], ["ne", "a", 0]])
def test_a_prefilter_distributes_when_an_entity_without_rows_cannot_qualify(cond):
    assert equivalent(_filtered_first(cond), _conditional(cond))


@pytest.mark.parametrize("cond", [["eq", "a", 0], ["le", "a", 1], ["lt", "a", 2], ["ne", "a", 4]])
def test_a_prefilter_never_distributes_into_a_zero_admitting_or_upper_bound(cond):
    # An entity whose rows are all outside the prefilter qualifies with zero matches only when
    # every row is aggregated.
    assert not equivalent(_filtered_first(cond), _conditional(cond))
    # The same prefilter on both sides keeps the same entities: equivalent, also when it is
    # written inside the aggregate as well.
    kept_twice: Plan = dict(
        steps=[
            ["filter", AMBER_PLACE],
            ["group", ["entity"], {"z": ["count_if", ["and", AMBER_PLACE, TINTED]]}],
            ["filter", [cond[0], "z", cond[2]]],
        ],
        result=["distinct", "entity"],
    )
    assert equivalent(_filtered_first(cond), kept_twice)


def _two(cond: Node, kept: bool) -> Plan:
    if kept:
        return dict(
            steps=[
                ["filter", AMBER_PLACE],
                ["group", ["entity"], {"a": ["count_if", TINTED], "b": ["count_if", RINSED]}],
                ["filter", cond],
            ],
            result=["distinct", "entity"],
        )
    both = {"a": ["count_if", ["and", TINTED, AMBER_PLACE]], "b": ["count_if", ["and", RINSED, AMBER_PLACE]]}
    return dict(steps=[["group", ["entity"], both], ["filter", cond]], result=["distinct", "entity"])


def test_a_conjunction_excludes_empty_entities_when_any_conjunct_fails_at_zero():
    mixed: Node = ["and", ["eq", "a", 0], ["ge", "b", 2]]
    assert equivalent(_two(mixed, True), _two(mixed, False))
    upper: Node = ["and", ["eq", "a", 0], ["le", "b", 2]]
    assert not equivalent(_two(upper, True), _two(upper, False))


def _rolled(before: list[object], v0: Node, cond: Node) -> Plan:
    return dict(grain="parent", before=before, rollup={"v0": v0}, steps=[["filter", cond]], result=["count"])


def test_a_parent_prefilter_keeps_every_parent_and_an_empty_parent_still_qualifies():
    at_pulley: Node = ["count_if", ["and", COMPLETED, PULLEY]]
    conds: tuple[Node, ...] = (["eq", "v0", 0], ["le", "v0", 1], ["ge", "v0", 2])
    for cond in conds:
        # Parent rows are never removed by a child-row filter (a left join with zero totals):
        # both forms keep every parent, so even an absence is equivalent.
        kept = _rolled([["filter", PULLEY]], ["count_if", COMPLETED], cond)
        assert equivalent(kept, _rolled([], at_pulley, cond)), cond
    # An entity-grain plan has no parent without rows: an absence is not proven across grains.
    zero_detail: Plan = dict(
        steps=[["group", ["entity"], {"v0": at_pulley}], ["filter", ["eq", "v0", 0]]],
        result=["distinct", "entity"],
    )
    assert not equivalent(zero_detail, _rolled([], at_pulley, ["eq", "v0", 0]))


def test_the_scope_prefilter_exception_needs_entities_without_rows_to_fail():
    v = Verdict(
        kind="frame",
        grouped=True,
        report="groups",
        qualify=frozenset({1}),
        universal=frozenset({1}),
        tests={1: AMBER_PLACE},
    )
    assert problems(v, _filtered_first(["ge", "a", 2])) == ()
    found = problems(v, _filtered_first(["le", "a", 1]))
    assert "qualify-missing" in found and "qualify-leak" in found


def _keyed(keys: list[str]) -> Plan:
    return dict(
        steps=[["group", keys, {"v0": ["count_if", LEAK]}], ["filter", ["ge", "v0", 2]]],
        result=["sum", "v0"],
    )


def test_an_empty_key_or_another_key_is_never_entity_grain():
    for keys in ([], ["area"], ["day"]):
        with pytest.raises(ValueError):
            structure(_keyed(keys))
    # The entity and the day together are their own grain (a daily grouping), never the entity's.
    for keys in (["entity", "day"], ["day", "entity"]):
        assert structure(_keyed(keys)).grain == "entity-day"
        assert not equivalent(_keyed(keys), _keyed(["entity"]))
    assert equivalent(_keyed(["entity", "day"]), _keyed(["day", "entity"]))


# Structural mutations of correct plans.

_SWAP = {"ge": "le", "le": "ge", "gt": "lt", "lt": "gt", "eq": "ne", "ne": "eq"}


def _paths(node: object, path: tuple = ()):
    yield path, node
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _paths(v, (*path, k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _paths(v, (*path, i))


def _set(plan: dict, path: tuple, value: object) -> dict:
    out = copy.deepcopy(plan)
    target = out
    for k in path[:-1]:
        target = target[k]
    target[path[-1]] = value
    return out


def mutations(plan: dict) -> list[tuple[str, dict]]:
    """Single structural changes of one plan, each naming what it breaks."""
    out: list[tuple[str, dict]] = []
    aggregates = []
    for path, node in _paths(plan):
        if not (isinstance(node, list) and node and isinstance(node[0], str)):
            continue
        tag = node[0]
        if tag in _SWAP and len(node) == 3:
            out.append(("operator", _set(plan, path, [_SWAP[tag], node[1], node[2]])))
            if type(node[2]) is int and node[1] not in ("day",):
                out.append(("threshold", _set(plan, path, [tag, node[1], node[2] + 1])))
                if node[1] in ("cents", "units") and node[2] != 0:
                    out.append(("sign", _set(plan, path, [tag, node[1], -node[2]])))
        if tag == "count_if" and len(node) == 2:
            aggregates.append((path, node))
            out.append(("count-vs-sum", _set(plan, path, ["sum", ["if", node[1], "cents", 0]])))
        if tag == "sum" and len(node) == 2 and isinstance(node[1], list) and node[1][:1] == ["if"]:
            unit = "units" if node[1][2] == "cents" else "cents"
            out.append(("unit", _set(plan, path, ["sum", ["if", node[1][1], unit, 0]])))
        if tag == "group" and node[1] == ["entity"]:
            out.append(("grouping", _set(plan, path, ["group", ["area"], node[2]])))
        if tag == "and" and len(node) >= 3:
            out.append(("dropped", _set(plan, path, node[:-1])))
    # A term moved from one aggregate's conjunction to another's.
    for (pa, a), (pb, b) in zip(aggregates, aggregates[1:], strict=False):
        if isinstance(a[1], list) and a[1][:1] == ["and"] and len(a[1]) >= 3:
            moved = a[1][-1]
            changed = _set(plan, pa, ["count_if", a[1][:-1] if len(a[1]) > 3 else a[1][1]])
            changed = _set(changed, pb, ["count_if", ["and", b[1], moved]])
            out.append(("cross-assigned", changed))
    return out


@pytest.mark.parametrize("d,q,plan", PROVEN)
def test_every_structural_mutation_loses_the_proof_and_is_blocked_publicly(d, q, plan):
    r = binding(d)
    found = mutations(plan)
    assert found
    for kind, mutant in found:
        assert not equivalent(mutant, plan), kind
        assert proven(q, r, mutant) is not True, kind
        # The public decision guard every reused wire passes through blocks it.
        decided = span_path.guarded(q, r, _ADMITTED, dict(typed=mutant))
        assert decided.kind == "blocked" and decided.attempted and decided.sql is None, kind


def test_mutations_cover_every_requested_kind():
    kinds = {k for _, _, plan in PROVEN for k, _ in mutations(plan)}
    assert {"operator", "threshold", "sign", "count-vs-sum", "unit", "grouping", "dropped"} <= kinds
    assert "cross-assigned" in kinds


def test_a_conjunction_on_the_same_event_is_not_two_independent_conditions():
    # "a Completed operation costing more than 5000 cents": one event satisfying both.
    d, q, _, plan = PARENT_VARIANTS[1]
    r = binding(d)
    separate = dict(
        grain="parent",
        rollup={"v0": ["count_if", COMPLETED], "v1": ["count_if", ["gt", "cents", 5000]]},
        steps=[["filter", ["and", ["ge", "v0", 1], ["ge", "v1", 1]]]],
        result=["sum", "budget"],
    )
    assert not equivalent(separate, plan)
    assert "scope" in violations(q, r, separate)
    total = dict(
        grain="parent",
        rollup={"v0": ["sum", ["if", COMPLETED, "cents", 0]]},
        steps=[["filter", ["gt", "v0", 5000]]],
        result=["sum", "budget"],
    )
    # A bound on the sum of amounts is not a bound on each event's amount.
    assert not equivalent(total, plan)
    assert "scope" in violations(q, r, total)


def test_a_modifier_cannot_migrate_between_qualifying_conjuncts():
    d, q, plan = ABSENT[0][0], ABSENT[0][1], ABSENT_PLAN
    r = binding(d)
    migrated: Plan = dict(
        grain="parent",
        rollup={
            "v0": ["count_if", ["and", CANCELLED, PULLEY]],
            "v1": ["count_if", COMPLETED],
            "v2": ["count_if", PAUSED],
        },
        steps=[["filter", ["and", BASIN, ["eq", "v0", 0], ["ge", "v1", 2], ["ge", "v2", 1]]]],
        result=["count"],
    )
    assert migrated != plan
    assert not equivalent(migrated, plan)
    assert "scope" in violations(q, r, migrated)


def test_a_location_bound_to_the_report_is_not_a_location_bound_to_the_threshold():
    d = 53
    q = "For weather stations with at least 2 Leak checks, how many Leak checks were recorded at Ridge?"
    r = binding(d)

    def ridge(v0: Node) -> Plan:
        return dict(
            steps=[
                ["group", ["entity"], {"v0": v0, "v1": ["count_if", ["and", LEAK, RIDGE]]}],
                ["filter", ["ge", "v0", 2]],
            ],
            result=["sum", "v1"],
        )

    assert proven(q, r, ridge(["count_if", LEAK])) is True
    assert proven(q, r, ridge(["count_if", ["and", LEAK, RIDGE]])) is False
