"""One explicitly authorized parent to detail relationship. Pure compilation, no I/O."""

from __future__ import annotations

import re

from pydantic import model_validator
from sqlglot import exp

from ontaix_engine.analytics.calculation import _check_size, _Pipeline, checked_release
from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.contracts import Contract, EventRelease, _check_identifiers
from ontaix_engine.analytics.expressions import Term, require, unpack
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.release import require_bindings
from ontaix_engine.validation import resolve_drafted_sql

_PARENT_TYPES = ("bigint", "date", "bigint", "varchar")
_DETAIL_TYPES = ("bigint", "bigint", "date", "varchar", "bigint", "bigint", "varchar", "varchar", "boolean")


class RelatedRelease(Contract):
    """Only for scoped views with checked non-null unique keys.

    Every released detail must already belong to a released parent. The caller
    verifies both views before use, including before any detail aggregation.
    """

    catalog: Catalog
    revision: str
    scope: str
    parent_table: str
    parent_fields: tuple[str, str, str, str]
    permitted_zones: tuple[str, ...]
    detail: EventRelease

    @model_validator(mode="after")
    def check(self):
        r = checked_release(self.detail)
        require(bool(self.scope.strip()) and bool(self.revision.strip()))
        require(
            0 < len(self.permitted_zones) <= 100
            and len(set(self.permitted_zones)) == len(self.permitted_zones)
        )
        for zone in self.permitted_zones:
            require(bool(zone.strip()) and "\x00" not in zone)
            zone.encode("utf-8")
        names = self.parent_table.split(".")
        require(len(names) == 3 and len(set(self.parent_fields)) == 4 and self.parent_table != r.table)
        require(all(re.fullmatch("[a-z][a-z0-9_]{0,62}", n) for n in (*names, *self.parent_fields)))
        _check_identifiers(self.parent_table, self.parent_fields)
        c = self.catalog
        try:
            require_bindings(c)
        except EngineUnavailableError as exc:
            raise ValueError("Invalid relationship release") from exc
        require(len(c.concepts) == len(c.tables) == 2 and len(c.relationships) == 1)
        link = c.relationships[0]
        require(link.from_table.qualified == r.table and link.from_column == r.fields[1])
        require(link.to_table.qualified == self.parent_table and link.to_column == self.parent_fields[0])
        for ref, fields, kinds in (
            (link.from_table, r.fields, _DETAIL_TYPES),
            (link.to_table, self.parent_fields, _PARENT_TYPES),
        ):
            binding = next((x for x in c.concepts if x.table == ref), None)
            table = next((t for t in c.tables if t.ref == ref), None)
            if binding is None or table is None:
                raise ValueError("Missing scoped binding")
            require(binding.key == (fields[0],) and table.key in ((), binding.key))
            require({p.column for p in c.properties if p.concept == binding.concept} == set(fields))
            require(len(table.columns) == len(fields))
            require(
                {col.name: col.type.lower() for col in table.columns} == dict(zip(fields, kinds, strict=True))
            )
        require(len(c.properties) == 13)
        for prop in c.properties:
            is_status = prop.concept == link.from_concept and prop.column == r.fields[3]
            require(prop.states == (r.states if is_status else ()))
        return self


def checked_related(release: RelatedRelease) -> RelatedRelease:
    return RelatedRelease.model_validate(release.model_dump())


def parts(plan: dict) -> tuple[str, list, dict, list]:
    """The compiler and revision policy must agree on envelope, scope and step bounds."""
    _check_size(plan)
    require(
        isinstance(plan, dict)
        and {"grain", "result"} <= set(plan) <= {"grain", "result", "before", "rollup", "steps"}
    )
    grain = plan["grain"]
    require(grain in ("parent", "detail"))
    before, summary, steps = plan.get("before", []), plan.get("rollup", {}), plan.get("steps", [])
    require(isinstance(before, list) and isinstance(steps, list) and len(before) + len(steps) <= 6)
    require(isinstance(summary, dict))
    if "rollup" in plan:
        require(grain == "parent" and 1 <= len(summary) <= 8)
        require(all(re.fullmatch("v[0-9]", k) for k in summary))
    else:
        require("before" not in plan)
    for i, step in enumerate([*before, *steps]):
        op, args = unpack(step)
        require(op in ("filter", "derive", "group", "window"))
        if i < len(before) and op in ("window", "group"):
            require(bool(args) and isinstance(args[0], list) and "entity" in args[0])
    return grain, before, summary, steps


class _Related(_Pipeline):
    def __init__(self, release: RelatedRelease):
        super().__init__(release.detail)
        self.related = release
        self.join_kind = ""

    def expr(self, item: object) -> Term:
        if isinstance(item, list) and item and item[0] == "zone":
            require(len(item) == 2 and isinstance(item[1], str) and item[1] in self.related.permitted_zones)
            return Term(self.bind(item[1]), "zone", item[1])
        return super().expr(item)

    def source_material(self, tree: exp.Select) -> dict:
        expected = {self.related.parent_table}
        if self.join_kind:
            expected.add(self.release.table)
        physical = [table.sql(dialect="trino") for table in tree.find_all(exp.Table)]
        require(len(physical) == len(expected) and set(physical) == expected)
        joins = list(tree.find_all(exp.Join))
        require(len(joins) == int(bool(self.join_kind)))
        if joins:
            join = joins[0]
            require((join.side or join.kind) == self.join_kind)
            on = join.args.get("on")
            require(isinstance(on, exp.EQ) and on.sql(dialect="trino") == "p._entity = d._entity")
        check, _ = resolve_drafted_sql(tree.sql(dialect="trino"), self.related.catalog)
        require(check.ok and set(check.tables) == expected)
        return self.related.model_dump()

    def attach(self, grain: str, summary: dict) -> None:
        parents = grain == "parent"
        if parents and not summary:
            # Drop the unused detail scan including its parameters.
            self.values.clear()
            self.notes.clear()
        key, day, amount, zone = self.related.parent_fields
        columns = [f"{key} AS _entity", f"{day} AS _opened", f"{zone} AS _region"]
        fields = {
            "opened": Term("_opened", "date", "parent opening date"),
            "region": Term("_region", "zone", "parent region"),
        }
        projection = ["p._entity", "p._opened", "p._region"]
        if parents:
            columns.append(f"{amount} AS _budget")
            fields["budget"] = Term("_budget", "number", "parent amount in cents")
            fields["entity"] = self.field("entity")
            projection.append("p._budget")
            self.identity = {"entity"}
            for name, agg in summary.items():
                term = self.field(name)
                fields[name] = term
                col = f"d.{term.sql}"
                if agg[0] in ("count", "count_if", "distinct", "sum"):
                    col = f"COALESCE({col}, 0)"
                projection.append(f"{col} AS {term.sql}")
            self.notes.append("Keep one row per permitted parent including those with no qualifying details.")
            if summary:
                self.join_kind = "LEFT"
                self.notes.append("Missing counts and sums are zero. Missing extrema are null.")
        else:
            fields.update(self.fields)
            projection.extend(f"d.{v.sql}" for k, v in self.fields.items() if k != "entity")
            self.join_kind = "INNER"
            self.notes.append("Keep only permitted details with a permitted parent.")
        zones = ", ".join(self.bind(x) for x in self.related.permitted_zones)
        base = f"SELECT {', '.join(columns)} FROM {self.related.parent_table} WHERE {zone} IN ({zones})"
        joined = f"SELECT {', '.join(projection)} FROM ({base}) AS p"
        if self.join_kind:
            joined += f" {self.join_kind} JOIN ({self.sql}) AS d ON p._entity = d._entity"
        self.sql = joined
        self.fields = fields

    def build(self, plan: dict) -> Prepared:
        grain, before, summary, steps = parts(plan)
        if summary:
            for i, step in enumerate(before):
                self.step(step, i)
            self.step(["group", ["entity"], summary], len(before))
        self.attach(grain, summary)
        for i, step in enumerate(steps, len(before) + 1):
            self.step(step, i)
        return self.result(plan)


def compile_related(plan: dict, release: RelatedRelease) -> Prepared:
    """No model-supplied relation, SQL, scope or join key. Validate and plan before execution."""
    return _Related(checked_related(release)).build(plan)
