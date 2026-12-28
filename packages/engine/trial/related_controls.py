"""Development controls. Hand-written plans, evaluated separately from any planner scores."""

from __future__ import annotations

from collections import defaultdict

from ontaix_engine.analytics.related import compile_related
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial.postgres_load import _check
from trial.related_data import example
from trial.typed_literal import materialize


def controls() -> dict[str, dict]:
    def parent(result, **parts):
        return dict(grain="parent", result=result, **parts)

    def detail(result, **parts):
        return dict(grain="detail", result=result, **parts)

    return {
        "parents": parent(["count"]),
        "all_amounts": parent(["sum", "budget"], rollup={"v0": ["count"]}),
        "missing_amounts": parent(
            ["sum", "budget"], rollup={"v0": ["count"]}, steps=[["filter", ["eq", "v0", 0]]]
        ),
        "below": parent(["count_if", ["lt", "v0", "budget"]], rollup={"v0": ["sum", "cents"]}),
        "late": detail(["count_if", ["gt", "day", "opened"]]),
        "zone": detail(["sum", "units"], steps=[["filter", ["eq", "region", ["zone", "North"]]]]),
        "latest": parent(
            ["sum", "v1"],
            before=[["window", ["entity"], {"v0": ["row", "desc"]}], ["filter", ["eq", "v0", 1]]],
            rollup={"v1": ["sum", "cents"]},
        ),
        "no_dispatch": parent(
            ["count_if", ["null", "v0"]],
            before=[["filter", ["eq", "status", ["state", "D"]]]],
            rollup={"v0": ["min", "day"]},
        ),
        "absent_notes": parent(["sum", "v0"], rollup={"v0": ["count_if", ["null", "note"]]}),
        "top": parent(
            ["sum", "budget"],
            rollup={"v0": ["count"]},
            steps=[
                ["window", ["region"], {"v1": ["row_by", ["v0", "desc"], ["entity", "asc"]]}],
                ["filter", ["eq", "v1", 1]],
            ],
        ),
    }


def expected(parents: list[tuple], details: list[tuple]) -> dict[str, int]:
    grouped = defaultdict(list)
    for c in details:
        grouped[c[1]].append(c)
    late = zone = below = latest = no_dispatch = 0
    best = {}
    for i, opened, budget, region in parents:
        children = grouped[i]
        late += sum(c[2] > opened for c in children)
        if region == "North":
            zone += sum(c[4] for c in children)
        below += sum(c[5] for c in children) < budget
        if children:
            latest += max(children, key=lambda c: (c[2], c[0]))[5]
        no_dispatch += not any(c[3] == "D" for c in children)
        rank = (len(children), -i, budget)
        if region not in best or rank > best[region]:
            best[region] = rank
    return dict(
        parents=len(parents),
        all_amounts=sum(p[2] for p in parents),
        missing_amounts=sum(p[2] for p in parents if not grouped[p[0]]),
        below=below,
        late=late,
        zone=zone,
        latest=latest,
        no_dispatch=no_dispatch,
        absent_notes=sum(c[6] is None for c in details),
        top=sum(x[2] for x in best.values()),
    )


def compile_controls() -> dict[str, str]:
    r = example()
    result = {}
    for name, plan in controls().items():
        sql = materialize(compile_related(plan, r))
        check, tree = resolve_drafted_sql(sql, r.catalog)
        _check(check.ok and single_aggregate(tree))
        result[name] = sql
    return result
