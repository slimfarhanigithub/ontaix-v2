"""Lower one staged specification to the released typed plan language, and compile it.

Every operation is one the released compiler already accepts (filter, derive, group, a parent
grain with detail rollups, one final scalar that is zero on empty input), with one addition that
stays inside the trial package: a calendar day literal, `["date", "YYYY-MM-DD"]`, compiled to a
typed DATE value after it is checked to be a real calendar day. Nothing else is new, and the
compiled statement goes through the same scalar screen and admission as every other plan.

How each specification is stated:

- Row conditions are written inside each aggregate, never as an earlier row filter, whenever
  groups are formed. An entity (or an area) with rows outside the conditions therefore still
  exists with a count or sum of zero, so "sum at most N" and "smallest count" include it.
- On a release with a parent table, a quantity per entity is a rollup at parent grain: every
  permitted parent is one row, also one without detail rows.
- A spread over areas or parent regions includes every permitted one. Groups exist only for
  areas that have rows, so the plan compares the number of groups with the number of permitted
  areas in the release and, when some are missing, lets zero take part in the largest and the
  smallest value.
- A span is the day difference between the first and the last matching day; an entity without
  a matching row has no span and takes no part in a peak.

`lower` raises ValueError for anything the plan language cannot state within its bounds.
"""

from __future__ import annotations

import re
from datetime import date

import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.calculation import checked_release
from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.expressions import Term, require
from ontaix_engine.analytics.related import RelatedRelease, checked_related
from ontaix_engine.analytics.scoped_draft import Release
from trial import clause_program, frame_cardinality
from trial.role_binding import validate_filters
from trial.span_staged_spec import Rows, Spec
from trial.typed_literal import materialize

_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


class _Dated(clause_program._Calendar):
    """The trial calendar expressions with one more: a checked calendar day literal."""

    def expr(self, item: object) -> Term:
        if isinstance(item, list) and item[:1] == ["date"]:
            require(len(item) == 2 and isinstance(item[1], str) and _ISO.fullmatch(item[1]) is not None)
            date.fromisoformat(item[1])
            return Term(f"DATE '{item[1]}'", "date", item[1])
        return super().expr(item)


class _DatedEvents(_Dated, clause_program._CalendarEvents):
    pass


class _DatedRelated(_Dated, clause_program._CalendarRelated):
    pass


def dated(node: object) -> bool:
    """Whether a plan holds a calendar day literal."""
    if isinstance(node, dict):
        return any(dated(v) for v in node.values())
    if isinstance(node, list):
        return node[:1] == ["date"] or any(dated(v) for v in node)
    return False


def prepare(plan: dict, r: Release) -> Prepared:
    """The prepared statement of one plan. A plan without a day literal compiles exactly as on
    every other path."""
    if not dated(plan):
        return frame_cardinality.prepare(plan, r)
    validate_filters(plan, r)
    require("result" in plan)
    if isinstance(r, RelatedRelease):
        require("parent_top" not in plan)
        return _DatedRelated(checked_related(r), None).build(plan)
    require(set(plan) == {"steps", "result"} and len(plan["steps"]) <= 6)
    events = _DatedEvents(checked_release(r))
    for i, step in enumerate(plan["steps"]):
        events.step(step, i)
    return events.result(plan)


def widened(plan: dict, r: Release) -> str:
    """The statement with every operand promoted before arithmetic, as on every other path."""
    if not dated(plan):
        return frame_cardinality.widened(plan, r)
    tree = sqlglot.parse_one(materialize(prepare(plan, r)), read="trino")
    for node in list(tree.walk())[::-1]:
        if isinstance(node, (exp.Mul, exp.Sub, exp.Add)):
            node.set("this", exp.cast(node.left.copy(), "DECIMAL(38,0)"))
            node.set("expression", exp.cast(node.right.copy(), "DECIMAL(38,0)"))
        elif isinstance(node, exp.Sum):
            node.set("this", exp.cast(node.this.copy(), "DECIMAL(38,0)"))
    return tree.sql(dialect="trino")


def _conj(items: list) -> object:
    parts: list = []
    for item in items:
        if item not in parts:
            parts.append(item)
    require(len(parts) <= 8)
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else ["and", *parts]


def _member(field: str, tag: str, values: frozenset[str]) -> list:
    tests = [["eq", field, [tag, v]] for v in sorted(values)]
    require(1 <= len(tests) <= 8)
    return tests[0] if len(tests) == 1 else ["or", *tests]


def predicate(rows: Rows, regions: bool = True) -> object:
    """The row test of some conditions, or None for every row. `regions` writes a parent region
    condition as a row test (detail grain only)."""
    parts: list = []
    if rows.states is not None:
        parts.append(_member("status", "state", rows.states))
    parts += [["ne", "status", ["state", s]] for s in sorted(rows.no_states)]
    if rows.flag is not None:
        parts.append("flag" if rows.flag else ["not", "flag"])
    if rows.areas is not None:
        parts.append(_member("area", "place", rows.areas))
    if rows.zones is not None and regions:
        parts.append(_member("region", "zone", rows.zones))
    if rows.weekdays is not None:
        parts += _weekdays(rows.weekdays)
    parts += [[op, "day", ["date", day]] for op, day in rows.days]
    parts += [[op, field, n] for field, op, n in rows.bounds]
    if regions:
        parts += opened(rows)
    return _conj(parts)


def opened(rows: Rows) -> list:
    """The tests of the parent's own day: its bounds and its weekdays."""
    parts: list = []
    if rows.opened_weekdays is not None:
        parts += _weekdays(rows.opened_weekdays, "opened")
    parts += [[op, "opened", ["date", day]] for op, day in rows.opened]
    return parts


def _weekdays(days: frozenset[int], field: str = "day") -> list:
    """The tests of a set of ISO weekdays: one day, a run of days, or every day outside it."""
    require(bool(days) and days <= frozenset(range(1, 8)))
    weekday = ["weekday", field]
    low, high = min(days), max(days)
    if len(days) == 1:
        return [["eq", weekday, low]]
    if len(days) == high - low + 1:
        return [*([["ge", weekday, low]] if low > 1 else []), *([["le", weekday, high]] if high < 7 else [])]
    return [["ne", weekday, n] for n in range(1, 8) if n not in days]


def _both(scope: Rows, rows: Rows) -> Rows:
    merged = scope.merge(rows)
    if merged is None:
        raise ValueError("Conflicting row conditions")
    return merged


class _Names:
    def __init__(self) -> None:
        self.n = 0

    def __call__(self) -> str:
        require(self.n < 10)
        self.n += 1
        return f"v{self.n - 1}"


def _aggregate(kind: str, field: str, test: object) -> list:
    if kind == "rows":
        return ["count"] if test is None else ["count_if", test]
    if kind == "sum":
        return ["sum", field] if test is None else ["sum", ["if", test, field, 0]]
    if kind == "distinct":
        return ["distinct", field] if test is None else ["distinct", ["if", test, field]]
    require(kind in ("min", "max"))
    return [kind, field] if test is None else [kind, ["if", test, field]]


class _Lower:
    def __init__(self, spec: Spec, r: Release):
        self.spec = spec
        self.r = r
        self.related = isinstance(r, RelatedRelease)
        self.name = _Names()
        self.outputs: dict[str, list] = {}
        self.cache: dict[str, str] = {}

    def test(self, rows: Rows, regions: bool) -> object:
        return predicate(_both(self.spec.scope, rows), regions)

    def out(self, agg: list) -> str:
        key = repr(agg)
        if key not in self.cache:
            v = self.name()
            self.outputs[v] = agg
            self.cache[key] = v
        return self.cache[key]

    def plain(self, measure: tuple, regions: bool) -> str:
        """The output of a count, sum or distinct-day measure inside the grouping."""
        kind = measure[0]
        if kind == "rows":
            return self.out(_aggregate("rows", "", self.test(measure[1], regions)))
        if kind == "sum":
            return self.out(_aggregate("sum", measure[1], self.test(measure[2], regions)))
        if kind == "days":
            return self.out(_aggregate("distinct", "day", self.test(measure[1], regions)))
        if kind == "entities":
            return self.out(_aggregate("distinct", "entity", self.test(measure[1], regions)))
        raise ValueError("Unsupported quantity")

    def envelope(self, steps: list, result: list, grain: str | None, rollup: bool) -> dict:
        plan: dict = dict(steps=steps, result=result)
        if self.related:
            plan["grain"] = grain or "detail"
            if rollup and self.outputs:
                plan["rollup"] = dict(self.outputs)
        return plan

    # --- no grouping ------------------------------------------------------------------------------
    def scalar(self) -> dict:
        res = self.spec.result
        kind = res[0]
        test = self.test(res[-1], True)
        steps: list = [] if test is None else [["filter", test]]
        if kind == "rows":
            return self.envelope(steps, ["count"], None, False)
        if kind == "sum":
            return self.envelope(steps, ["sum", res[1]], None, False)
        if kind == "entities":
            return self.envelope(steps, ["distinct", "entity"], None, False)
        require(kind == "span")
        a, b, c = self.name(), self.name(), self.name()
        steps += [["group", [], {a: ["min", "day"], b: ["max", "day"]}], ["derive", {c: ["days", a, b]}]]
        return self.envelope(steps, ["sum", c], None, False)

    # --- one row per entity -----------------------------------------------------------------------
    def entity(self) -> dict:
        spec = self.spec
        parent = self.related
        conds: list = []
        if parent and spec.scope.zones is not None:
            conds.append(_member("region", "zone", spec.scope.zones))
        if parent:
            conds += opened(spec.scope)
        derive: dict[str, list] = {}
        for m, op, n in spec.keeps:
            if m[0] == "budget":
                require(parent)
                conds.append([op, "budget", n])
            else:
                conds.append([op, self.plain(m, False), n])
        res = spec.result
        kind = res[0]
        peak = None
        if kind in ("rows", "sum"):
            result = ["sum", self.plain(res, False)]
        elif kind == "groups":
            result = ["count"]
        elif kind == "groups_with":
            conds.append(["ge", self.plain(("rows", res[1]), False), 1])
            result = ["count"]
        elif kind == "budget":
            require(parent)
            result = ["sum", "budget"]
        else:
            require(kind == "peak" and spec.measure is not None)
            m = spec.measure
            assert m is not None
            if m[0] == "span":
                test = self.test(m[1], False)
                first = self.out(_aggregate("min", "day", test))
                last = self.out(_aggregate("max", "day", test))
                value = self.name()
                derive[value] = ["days", first, last]
            elif m[0] == "wait":
                require(parent)
                test = self.test(m[1], False)
                first = self.out(_aggregate("min", "day", test))
                conds.append(["ge", self.out(_aggregate("rows", "", test)), 1])
                value = self.name()
                derive[value] = ["days", "opened", first]
            elif m[0] == "budget":
                require(parent)
                value = "budget"
            else:
                value = self.plain(m, False)
            top = self.name()
            peak = ["group", [], {top: [res[1], value]}]
            result = ["sum", top]
        steps: list = []
        if not parent:
            require(bool(self.outputs))
            steps.append(["group", ["entity"], dict(self.outputs)])
        guard = _conj(conds)
        if guard is not None:
            steps.append(["filter", guard])
        if derive:
            steps.append(["derive", derive])
        if peak is not None:
            steps.append(peak)
        return self.envelope(steps, result, "parent" if parent else None, True)

    # --- one row per area or parent region --------------------------------------------------------
    def spread(self) -> dict:
        spec = self.spec
        m = spec.measure
        assert m is not None
        event = self.r.detail if isinstance(self.r, RelatedRelease) else self.r
        signed = m[0] in ("sum", "budget")
        steps: list = []
        if spec.group == "area":
            count = len(event.permitted_areas)
            value = self.name()
            steps.append(["group", ["area"], {value: self._area_aggregate(m)}])
            grain, rollup = None, False
        else:
            require(isinstance(self.r, RelatedRelease))
            assert isinstance(self.r, RelatedRelease)
            count = len(self.r.permitted_zones)
            grain, rollup = "parent", True
            if m[0] in ("budget", "parents"):
                # A parent amount or a parent count has no detail rows to restrict; only the
                # parent's own day may restrict the parents.
                require(
                    Rows(opened=spec.scope.opened, opened_weekdays=spec.scope.opened_weekdays) == spec.scope
                )
                agg = ["sum", "budget"] if m[0] == "budget" else ["count"]
            elif m[0] == "entities":
                agg = ["count_if", ["ge", self.plain(("rows", m[1]), False), 1]]
            else:
                agg = ["sum", self.plain(m, False)]
            value = self.name()
            parents = _conj(opened(spec.scope))
            if parents is not None:
                steps.append(["filter", parents])
            steps.append(["group", ["region"], {value: agg}])
        high, low, groups, gap = self.name(), self.name(), self.name(), self.name()
        steps.append(["group", [], {high: ["max", value], low: ["min", value], groups: ["count"]}])
        missing = ["lt", groups, count]
        if signed:
            top = ["if", ["and", missing, ["lt", high, 0]], 0, high]
            bottom = ["if", ["and", missing, ["gt", low, 0]], 0, low]
        else:
            top = high
            bottom = ["if", missing, 0, low]
        steps.append(["derive", {gap: ["sub", top, bottom]}])
        return self.envelope(steps, ["sum", gap], grain, rollup)

    def _area_aggregate(self, m: tuple) -> list:
        kind = m[0]
        if kind == "rows":
            return _aggregate("rows", "", self.test(m[1], True))
        if kind == "sum":
            return _aggregate("sum", m[1], self.test(m[2], True))
        require(kind == "entities")
        return _aggregate("distinct", "entity", self.test(m[1], True))


def lower(spec: Spec, r: Release) -> dict:
    """The typed plan of one specification. Raises ValueError when it cannot be stated."""
    low = _Lower(spec, r)
    if spec.group is None:
        return low.scalar()
    if spec.group == "entity":
        return low.entity()
    require(spec.group in ("area", "region") and spec.result[0] == "spread")
    return low.spread()
