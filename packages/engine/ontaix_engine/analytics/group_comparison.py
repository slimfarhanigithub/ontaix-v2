"""Opt-in grouped comparisons for authorized, non-null event releases.

Each proposal describes one inner grain, two comparable operands and a
scalar result. A parent grain includes authorized parents with no visible
detail. Other grains cover observed groups. No planner or reader lives here.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field
from sqlglot import exp

from ontaix_engine.analytics.contracts import Contract
from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked


class Operand(Contract):
    metric: Literal["rows", "units", "cents", "parent"] = "rows"
    status: str | None = None
    area: str | None = None
    flag: bool | None = None
    sign: Literal["negative", "positive", "zero"] | None = None  # event cents


class Comparison(Contract):
    grain: Literal["entity", "day", "area", "entity_day", "entity_area", "area_day"]
    left: Operand
    relation: Literal["gt", "lt", "eq", "ne", "ge", "le", "both", "only"]
    right: Operand | Annotated[int, Field(ge=-(10**12), le=10**12)]
    require: Operand | None = None
    report: Literal["groups", "entities", "days", "areas", "parent", "rows", "units", "cents"] = "groups"


def _literal(value: str) -> str:
    return exp.Literal.string(value).sql(dialect="trino")


def _scope(name: str, values: tuple[str, ...]) -> str:
    return f"{name} IN (" + ", ".join(map(_literal, values)) + ")"


def compile_comparison(proposal: Comparison, release: Release) -> str:
    """Return one candidate SQL statement. Both live plans and authorization remain mandatory."""
    p = Comparison.model_validate(proposal.model_dump())
    b = _checked(release)
    r = b.detail if isinstance(b, RelatedRelease) else b
    key, entity, day, status, units, cents, _, area, flag = r.fields
    columns = {"entity": f"e.{entity}", "day": f"e.{day}", "area": f"e.{area}"}
    dimensions = p.grain.split("_")
    parent = None
    source = f"{r.table} e"
    scope = _scope(f"e.{area}", r.permitted_areas)
    if isinstance(b, RelatedRelease):
        pk, _, amount, zone = b.parent_fields
        join = "INNER"
        if p.grain == "entity":
            join = "LEFT"
            parent = f"p.{amount}"
            columns["entity"] = f"p.{pk}"
        # Restrict the right side before joining. A WHERE on the child after the join
        # would silently eliminate parents with no permitted entries.
        detail = f"SELECT {', '.join(r.fields)} FROM {r.table} WHERE {_scope(area, r.permitted_areas)}"
        source = f"{b.parent_table} p {join} JOIN ({detail}) e ON p.{pk} = e.{entity}"
        scope = _scope(f"p.{zone}", b.permitted_zones)

    def total(x: Operand) -> str:
        if x.metric == "parent":
            if parent is None or x != Operand(metric="parent"):
                raise ValueError("A parent amount requires unfiltered parent grain")
            return f"CAST({parent} AS DECIMAL(38, 0))"
        predicates = [f"e.{key} IS NOT NULL"]
        if x.status is not None:
            if x.status not in {code for _, code in r.states}:
                raise ValueError("Unreleased status")
            predicates.append(f"e.{status} = {_literal(x.status)}")
        if x.area is not None:
            if x.area not in r.permitted_areas:
                raise ValueError("Area outside the release")
            predicates.append(f"e.{area} = {_literal(x.area)}")
        if x.flag is not None:
            predicates.append(f"e.{flag}" if x.flag else f"NOT e.{flag}")
        if x.sign is not None:
            op = {"negative": "<", "positive": ">", "zero": "="}[x.sign]
            predicates.append(f"e.{cents} {op} 0")
        value = {"rows": "1", "units": f"e.{units}", "cents": f"e.{cents}"}[x.metric]
        if x.metric != "rows":
            value = f"CAST({value} AS DECIMAL(38, 0))"
        return f"SUM(CASE WHEN {' AND '.join(predicates)} THEN {value} ELSE 0 END)"

    aliases = {"entity": "subject_id", "day": "observed_day", "area": "observed_area"}
    projections = [f"{columns[k]} AS {aliases[k]}" for k in dimensions]
    grouping = [columns[k] for k in dimensions]
    if parent is not None:
        grouping.append(parent)
    projections.append(f"{total(p.left)} AS lhs")
    rhs = str(p.right)
    if isinstance(p.right, Operand):

        def unit(v: Operand):
            return "cents" if v.metric == "parent" else v.metric

        if unit(p.left) != unit(p.right) or p.left == p.right:
            raise ValueError("Expected distinct operands in the same unit")
        projections.append(f"{total(p.right)} AS rhs")
        rhs = "g.rhs"
    if p.relation in ("both", "only"):
        if not isinstance(p.right, Operand) or p.left.metric != "rows":
            raise ValueError("Presence compares two event counts")
        where = "g.lhs > 0 AND g.rhs " + ("> 0" if p.relation == "both" else "= 0")
    else:
        op = {"gt": ">", "lt": "<", "eq": "=", "ne": "<>", "ge": ">=", "le": "<="}[p.relation]
        where = f"g.lhs {op} {rhs}"
    if p.require is not None:
        if p.require.metric != "rows" or p.require == Operand():
            raise ValueError("Expected an additional event condition")
        projections.append(f"{total(p.require)} AS hits")
        where += " AND g.hits > 0"

    if p.report == "groups":
        result = "COUNT(*)"
    elif p.report in ("entities", "areas", "days"):
        axis = {"entities": "entity", "areas": "area", "days": "day"}[p.report]
        if axis not in dimensions:
            raise ValueError("Output key was lost during aggregation")
        result = f"COUNT(DISTINCT g.{aliases[axis]})"
    else:
        # A sum covers every row of each qualifying group, or its single parent amount.
        projections.append(f"{total(Operand(metric=p.report))} AS amount")
        result = "COALESCE(SUM(g.amount), 0)"
    inner = f"SELECT {', '.join(projections)} FROM {source} WHERE {scope} GROUP BY {', '.join(grouping)}"
    sql = f"SELECT {result} FROM ({inner}) g WHERE {where}"
    if len(sql) > 8192 or not _safe(sql, b):
        raise ValueError("Comparison outside the bound scalar contract")
    return sql
