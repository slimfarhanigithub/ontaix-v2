"""The plan algebra: a typed plan that names no query language, checked against the release catalog.

A plan is `{"steps": [...], "answer": {"step": S, "column": c}, "empty": n}`. Each step is
`{"name": n, "from": SOURCE, "do": [OPERATION, ...]}`; a step reads only earlier steps. The answer is
the one whole number in column c of step S, a step of at most one row; with no row, or an undefined
value, the answer is `empty`.

Sources:

    "rows", "parents"              the tables of the release, only what it permits
    "<step>"                       an earlier step
    {"list": "places" | "regions" | "states"}
                                   one row per listed value, also a value without any row
    {"periods": UNIT, "from": B, "to": B}
                                   one row per period of UNIT (day, week, month, quarter, year)
                                   from the period that holds B to the one that holds the other B,
                                   both included, also a period without any row; B is a written
                                   day or {"step": S, "column": c}, a day of a step of at most one
                                   row; columns `period` (its first day) and, by unit, `year`,
                                   `month`, `quarter`, `iso_year` and `iso_week`
    {"cross": [MEMBER, MEMBER]}    every pair of a row of one member with a row of the other; a
                                   member is a source or {"source": SOURCE, "suffix": "_x"}, whose
                                   columns then end in the suffix

Operations, applied in the order written:

    {"filter": COND}               the rows for which COND is true
    {"derive": {name: EXPR}}       a value per row; a later entry may read an earlier one
    {"group": [columns], "agg": {name: AGG}}
                                   one row per combination of the columns that occurs; with no
                                   column exactly one row, also on no row
    {"join": {"step": S, "kind": K, "on": [...], "where": COND, "as": name}}
                                   K is inner, left (the other columns undefined where nothing
                                   matches), semi (the rows with a match), anti (the rows without)
                                   or mark (a true-or-false column `as`: whether a match exists);
                                   "on" lists [mine, theirs] pairs of column names, a name with
                                   itself where both sides call it the same; "where" may read the
                                   other side's column c as
                                   ["their", c]; inner and left need S unique on its "on" columns,
                                   so no row is repeated
    {"order": [[column, "asc" | "desc"], ...], "take": n, "skip": k}
                                   rows k+1 to k+n in that order; the order names the columns that
                                   identify a row, so it never ties
    {"window": {name: {"fn", "of", "per", "order", "offset", "frame"}}}
                                   a value from other rows of the same "per" columns
    {"distinct": [columns]}        the different combinations of these columns
    {"union" | "intersect" | "except": S}
                                   set operations with step S of the same columns, distinct rows

Values: whole numbers, decimals, true and false, days, text, states, places, regions, and
undefined. Text, and listed values as stored, order by code point; true and false have no order.
A comparison with an undefined value is not true; "and", "or" and "not" follow the
three values of true, false and unknown; an aggregate leaves undefined values out; an order puts
them last; two undefined values are the same group and the same partition.

The meaning of every operation and function is the row evaluator, `span_algebra_eval`; the
compilers of `span_algebra_sql` write it in one query language each.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date

from ontaix_engine.analytics.related import RelatedRelease
from trial.span_draft_catalog import (
    BOOL,
    CATEGORIES,
    DATE,
    INT,
    PARENTS,
    REAL,
    ROWS,
    Catalog,
)

TEXT = "text"
MAX_STEPS = 40
MAX_OPS = 16
MAX_NODES = 2000
MAX_DEPTH = 24
MAX_NUMBER = 10**12
MAX_PERIODS = 10000
_NAME = re.compile(r"[a-z][a-z0-9_]{0,47}")
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")

UNITS = ("day", "week", "month", "quarter", "year")
KINDS = ("inner", "left", "semi", "anti", "mark")
MODES = ("exact", "floor", "ceil", "trunc", "nearest")
MONTH_RULES = ("end", "day", "calendar")
SHIFT_RULES = ("end", "next")
SET_OPS = ("union", "intersect", "except")
WINDOWS = (
    "row_number",
    "rank",
    "dense_rank",
    "lag",
    "lead",
    "first",
    "last",
    "sum",
    "count",
    "min",
    "max",
    "avg",
)
FRAMED = ("sum", "count", "min", "max", "avg")
AGGREGATES = ("count", "sum", "avg", "min", "max", "count_distinct", "first", "last", "any", "all")
COMPARISONS = ("eq", "ne", "lt", "le", "gt", "ge")
LOGIC = ("and", "or", "not")
TESTS = ("in", "between", "is_undefined")
DAY_PARTS = ("weekday", "year", "month", "day_of_month", "day_number", "quarter", "iso_week", "iso_year")
TEXT_FNS = ("length", "trim", "contains", "starts_with", "ends_with")
FUNCTIONS = (
    "add",
    "sub",
    "mul",
    "div",
    "percent",
    "round",
    "abs",
    "mod",
    "least",
    "greatest",
    "if",
    "coalesce",
    "days_between",
    "count_days",
    "months_between",
    "add_months",
    "period_start",
    "period_end",
    *DAY_PARTS,
    *TEXT_FNS,
)


def capabilities() -> frozenset[str]:
    """Every identifier of the algebra a backend can declare: sources, operations, functions with
    their modes, and aggregates."""
    found = {"src:table", "src:list", "src:cross", *(f"src:periods.{u}" for u in UNITS)}
    found |= {"src:periods.bound", "op:filter", "op:derive", "op:group", "op:order", "op:distinct"}
    found |= {f"op:join.{k}" for k in KINDS} | {f"op:set.{s}" for s in SET_OPS}
    found |= {f"op:window.{w}" for w in WINDOWS} | {"op:window.frame.before", "op:window.frame.rows"}
    found |= {f"agg:{a}" for a in AGGREGATES}
    found |= {f"fn:{c}" for c in (*COMPARISONS, *LOGIC, *TESTS)}
    for fn in FUNCTIONS:
        if fn in ("div", "percent"):
            found |= {f"fn:{fn}.{m}" for m in MODES}
        elif fn == "round":
            found |= {f"fn:round.{m}" for m in MODES[1:]}
        elif fn == "months_between":
            found |= {f"fn:months_between.{r}" for r in MONTH_RULES}
        elif fn == "add_months":
            found |= {f"fn:add_months.{r}" for r in SHIFT_RULES}
        elif fn in ("period_start", "period_end"):
            found |= {f"fn:{fn}.{u}" for u in UNITS if u != "day"}
        else:
            found.add(f"fn:{fn}")
    return frozenset(found)


CAPABILITIES = capabilities()


class AlgebraError(ValueError):
    """A plan that does not check against the catalog or the algebra."""


@dataclass(frozen=True)
class X:
    """A typed expression: an operation over typed arguments, with its parameters (a mode, a
    rule, a unit, weekdays), or a leaf: ("col", name), ("their", name), ("lit", value)."""

    op: str
    args: tuple = ()
    kind: str = INT
    param: tuple = ()


@dataclass(frozen=True)
class Agg:
    fn: str
    arg: X | None
    cond: X | None
    order: tuple[tuple[str, str], ...]
    kind: str


@dataclass(frozen=True)
class Win:
    fn: str
    of: X | None
    per: tuple[str, ...]
    order: tuple[tuple[str, str], ...]
    offset: int
    frame: object  # None (running, or the whole partition without an order), "before" or rows
    kind: str


Columns = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Source:
    """A source: kind table, list, periods, step or cross; `out` holds its columns."""

    kind: str
    name: str = ""  # the table, the listed kind, the unit or the step
    low: object = None  # a period bound: a day, or (step, column)
    high: object = None
    members: tuple[tuple[Source, str], ...] = ()
    out: Columns = ()
    keys: tuple[tuple[str, ...], ...] = ()


@dataclass(frozen=True)
class Op:
    """One operation: kind filter, derive, group, join, order, window, distinct or a set
    operation; `out` holds the columns after it and `keys` the column sets that identify a row."""

    kind: str
    cond: X | None = None
    items: tuple = ()  # derive (name, X); group aggregates (name, Agg); window (name, Win)
    columns: tuple[str, ...] = ()  # group and distinct columns
    order: tuple[tuple[str, str], ...] = ()
    take: int = 0
    skip: int = 0
    step: str = ""  # join and set operations
    join: str = ""  # the kind of join
    pairs: tuple[tuple[str, str], ...] = ()  # (mine, theirs)
    added: Columns = ()  # the columns a left or inner join adds, by their name in the other step
    mark: str = ""
    out: Columns = ()
    keys: tuple[tuple[str, ...], ...] = ()


@dataclass(frozen=True)
class Step:
    name: str
    source: Source
    ops: tuple[Op, ...]
    out: Columns
    keys: tuple[tuple[str, ...], ...]
    # The positions of a row_number per some columns, by column: a filter that keeps position 1
    # leaves one row per combination of those columns, in this step or one that reads it.
    numbered: tuple[tuple[str, tuple[str, ...]], ...] = ()


@dataclass(frozen=True)
class Checked:
    """A checked plan: its steps, the answer, the default, and the identifiers it uses."""

    steps: tuple[Step, ...]
    answer: tuple[str, str]
    empty: int
    uses: frozenset[str]
    text_fields: tuple[str, ...] = ()


def check(plan: object, cat: Catalog, text_fields: tuple[str, ...] = ()) -> Checked:
    """The checked plan, or AlgebraError for anything that does not check. `text_fields` are the
    free-text fields of the release a plan may read, by name."""
    try:
        return _Checker(cat, text_fields).plan(plan)
    except RecursionError as error:
        raise AlgebraError("too deep") from error


def refusal(plan: Checked, name: str, available: frozenset[str]) -> str:
    """The refusal of a target that lacks an identifier the plan uses; "" where it has them all."""
    missing = sorted(plan.uses - available)
    if not missing:
        return ""
    return f"the target {name} cannot evaluate {', '.join(missing)}"


def base_columns(cat: Catalog, table: str, text_fields: tuple[str, ...] = ()) -> Columns:
    """The columns of a table of the release by name and type."""
    cols = [(c.name, c.kind) for c in cat.columns(table).values()]
    if table == ROWS:
        event = cat.release.detail if isinstance(cat.release, RelatedRelease) else cat.release
        cols += [(f, TEXT) for f in text_fields if f == event.fields[6]]
    return tuple(cols)


def periods(unit: str, low: date, high: date) -> list[date]:
    """The first days of the periods of a unit from the one that holds `low` to the one that
    holds `high`, both included; none where `high` is before `low`."""
    first, last = period_start(low, unit), period_start(high, unit)
    out: list[date] = []
    day = first
    while day <= last:
        out.append(day)
        if len(out) > MAX_PERIODS:
            raise AlgebraError(f"more than {MAX_PERIODS} periods")
        day = next_period(day, unit)
    return out


def period_start(day: date, unit: str) -> date:
    if unit == "day":
        return day
    if unit == "week":
        return date.fromordinal(day.toordinal() - day.isoweekday() + 1)
    if unit == "month":
        return day.replace(day=1)
    if unit == "quarter":
        return date(day.year, (day.month - 1) // 3 * 3 + 1, 1)
    return date(day.year, 1, 1)


def next_period(day: date, unit: str) -> date:
    if unit == "day":
        return date.fromordinal(day.toordinal() + 1)
    if unit == "week":
        return date.fromordinal(day.toordinal() + 7)
    months = {"month": 1, "quarter": 3, "year": 12}[unit]
    total = day.year * 12 + day.month - 1 + months
    return date(total // 12, total % 12 + 1, 1)


def period_columns(unit: str) -> Columns:
    extra = {
        "day": (),
        "week": (("iso_year", INT), ("iso_week", INT)),
        "month": (("year", INT), ("month", INT)),
        "quarter": (("year", INT), ("quarter", INT)),
        "year": (("year", INT),),
    }[unit]
    return (("period", DATE), *extra)


def period_keys(unit: str) -> tuple[tuple[str, ...], ...]:
    extra = {
        "day": (),
        "week": (("iso_year", "iso_week"),),
        "month": (("year", "month"),),
        "quarter": (("year", "quarter"),),
        "year": (("year",),),
    }[unit]
    return (("period",), *extra)


def _first_positions(cond: X) -> list[str]:
    """The columns of positions a condition keeps at 1: a test that one is 1, or at most 1, alone or
    as one condition of an "and"."""
    if cond.op == "and":
        return [c for part in cond.args for c in _first_positions(part)]
    if cond.op in ("eq", "le"):
        a, b = cond.args
        if a.op == "col" and b.op == "lit" and b.args[0] == 1 and b.kind == INT:
            return [a.args[0]]
    return []


def _many(name: str, keys: tuple[tuple[str, ...], ...]) -> str:
    """What a plan whose answer reads a step of many rows is told."""
    held = f"one row per {', '.join(keys[0])}" if keys else "any number of rows"
    return (
        f"the answer must read a step of at most one row; step {name} holds {held}: "
        'end it with {"group": [], "agg": {...}}'
    )


def _need(ok: object, why: str) -> None:
    if not ok:
        raise AlgebraError(why)


def _numeric(kind: str) -> bool:
    return kind in (INT, REAL)


@dataclass
class _Scope:
    columns: dict[str, str]
    their: dict[str, str] = field(default_factory=dict)  # the other side of a join, in "where"


class _Checker:
    def __init__(self, cat: Catalog, text_fields: tuple[str, ...]):
        self.cat = cat
        self.text_fields = text_fields
        self.steps: dict[str, Step] = {}
        self.written: set[str] = set()  # the names of every step of the plan
        self.uses: set[str] = set()
        self.nodes = 0
        self.depth = 0
        self.periodic: set[str] = set()  # the period columns the current step carries

    def plan(self, plan: object) -> Checked:
        _need(isinstance(plan, dict), "a plan is an object")
        assert isinstance(plan, dict)
        _need({"steps", "answer"} <= set(plan) <= {"steps", "answer", "empty"}, "unknown key in the plan")
        steps = plan["steps"]
        _need(isinstance(steps, list) and 0 < len(steps) <= MAX_STEPS, "a plan has 1 to 40 steps")
        self.written = {s["name"] for s in steps if isinstance(s, dict) and isinstance(s.get("name"), str)}
        for step in steps:
            self.step(step)
        answer = plan["answer"]
        _need(
            isinstance(answer, dict) and set(answer) == {"step", "column"},
            'the answer is {"step": S, "column": c}',
        )
        assert isinstance(answer, dict)
        last = self.steps.get(answer["step"]) if isinstance(answer["step"], str) else None
        _need(last is not None, "the answer names a step")
        assert last is not None
        _need(() in last.keys, _many(answer["step"], last.keys))
        kinds = dict(last.out)
        _need(answer["column"] in kinds, "the answer names a column of its step")
        _need(kinds[answer["column"]] == INT, "the answer is a whole number")
        empty = plan.get("empty", 0)
        _need(type(empty) is int and abs(empty) <= MAX_NUMBER, "empty is a whole number")
        return Checked(
            tuple(self.steps.values()),
            (answer["step"], answer["column"]),
            empty,
            frozenset(self.uses),
            self.text_fields,
        )

    # --- steps and sources --------------------------------------------------------------------
    def step(self, step: object) -> None:
        _need(
            isinstance(step, dict) and {"name", "from"} <= set(step) <= {"name", "from", "do"}, "a bad step"
        )
        assert isinstance(step, dict)
        name = step["name"]
        _need(isinstance(name, str) and _NAME.fullmatch(name) is not None, "a bad step name")
        _need(name not in self.steps and name not in (ROWS, PARENTS), "a step name is used twice")
        source = self.source(step["from"])
        self.periodic = self.period_names(source)
        ops = step.get("do", [])
        _need(isinstance(ops, list) and len(ops) <= MAX_OPS, "the operations of a step are a list")
        out, keys = source.out, source.keys
        done = []
        numbered = dict(self.steps[step["from"]].numbered) if source.kind == "step" else {}
        for raw in ops:
            op = self.op(raw, out, keys)
            if op.kind == "window":
                numbered.update({n: w.per for n, w in op.items if w.fn == "row_number" and w.per})
            elif op.kind == "filter":
                assert op.cond is not None
                firsts = [numbered[c] for c in _first_positions(op.cond) if c in numbered]
                op = Op("filter", cond=op.cond, out=op.out, keys=(*op.keys, *firsts))
            elif op.kind in ("group", "distinct", "set"):
                numbered = {}
            done.append(op)
            out, keys = op.out, op.keys
        self.steps[name] = Step(name, source, tuple(done), out, keys, tuple(numbered.items()))

    def source(self, node: object) -> Source:
        if isinstance(node, str):
            if node in self.steps:
                found = self.steps[node]
                return Source("step", node, out=found.out, keys=found.keys)
            _need(node in (ROWS, PARENTS) and node in self.cat.sources(), f"unknown source {node}")
            self.uses.add("src:table")
            out = base_columns(self.cat, node, self.text_fields)
            return Source("table", node, out=out, keys=(self.cat.key(node),))
        _need(isinstance(node, dict) and len(node) >= 1, "a bad source")
        assert isinstance(node, dict)
        if set(node) == {"list"}:
            listed = {"places": "area", "regions": "region", "states": "status"}
            _need(node["list"] in listed, "a list is of places, regions or states")
            _need(node["list"] != "regions" or self.cat.related, "this release lists no regions")
            col = self.cat.role(listed[node["list"]])
            self.uses.add("src:list")
            return Source("list", node["list"], out=((col.name, col.kind),), keys=((col.name,),))
        if set(node) == {"periods", "from", "to"}:
            unit = node["periods"]
            _need(unit in UNITS, "a unit is day, week, month, quarter or year")
            low, high = self.bound(node["from"]), self.bound(node["to"])
            self.uses.add(f"src:periods.{unit}")
            if not (isinstance(low, date) and isinstance(high, date)):
                self.uses.add("src:periods.bound")
            else:
                periods(unit, low, high)
            return Source("periods", unit, low, high, out=period_columns(unit), keys=period_keys(unit))
        if set(node) == {"cross"}:
            members = node["cross"]
            _need(isinstance(members, list) and len(members) == 2, "a cross has two members")
            parts: list[tuple[Source, str]] = []
            for member in members:
                suffix = ""
                if isinstance(member, dict) and "source" in member:
                    _need(set(member) == {"source", "suffix"}, "a member is a source and a suffix")
                    suffix = member["suffix"]
                    _need(isinstance(suffix, str) and re.fullmatch(r"_[a-z0-9]{1,8}", suffix), "a bad suffix")
                    member = member["source"]
                part = self.source(member)
                _need(part.kind != "cross", "a cross member is no cross")
                parts.append((part, suffix))
            out = tuple((f"{n}{s}", k) for part, s in parts for n, k in part.out)
            names = [n for n, _ in out]
            _need(len(set(names)) == len(names), "the two members of a cross share a column name")
            _need(all(_NAME.fullmatch(n) for n in names), "a column name of a cross is too long")
            keys = tuple(
                tuple(f"{c}{parts[0][1]}" for c in a) + tuple(f"{c}{parts[1][1]}" for c in b)
                for a in parts[0][0].keys
                for b in parts[1][0].keys
            )
            self.uses.add("src:cross")
            return Source("cross", members=tuple(parts), out=out, keys=keys)
        raise AlgebraError("a bad source")

    def period_names(self, source: Source) -> set[str]:
        """The names of period columns a source carries, directly, through a cross or a step."""
        if source.kind == "periods":
            return {n for n, _ in source.out}
        if source.kind == "cross":
            return {f"{n}{s}" for m, s in source.members for n in self.period_names(m)}
        if source.kind == "step":
            found = self.steps[source.name]
            return self.period_names(found.source) & {n for n, _ in found.out}
        return set()

    def bound(self, node: object) -> object:
        if isinstance(node, str):
            return self.day(node)
        _need(isinstance(node, dict) and set(node) == {"step", "column"}, "a bound is a day or a step value")
        assert isinstance(node, dict)
        found = self.steps.get(node["step"]) if isinstance(node["step"], str) else None
        _need(found is not None and () in found.keys, "a bound reads a step of at most one row")
        assert found is not None
        _need(dict(found.out).get(node["column"]) == DATE, "a bound is a day")
        return (node["step"], node["column"])

    def day(self, text: str) -> date:
        _need(_ISO.fullmatch(text) is not None, 'a written day is "YYYY-MM-DD"')
        try:
            return date.fromisoformat(text)
        except ValueError as error:
            raise AlgebraError("no such calendar day") from error

    # --- operations ---------------------------------------------------------------------------
    def op(self, raw: object, out: Columns, keys: tuple[tuple[str, ...], ...]) -> Op:
        _need(isinstance(raw, dict) and len(raw) >= 1, "an operation is an object")
        assert isinstance(raw, dict)
        cols = dict(out)
        head = next(iter(raw))
        if set(raw) == {"filter"}:
            self.uses.add("op:filter")
            return Op("filter", cond=self.cond(raw["filter"], _Scope(cols)), out=out, keys=keys)
        if set(raw) == {"derive"}:
            items = raw["derive"]
            _need(isinstance(items, dict) and 0 < len(items) <= 16, "derive holds values by name")
            scope = _Scope(dict(cols))
            done = []
            for name, node in items.items():
                self.new(name, scope.columns)
                x = self.expr(node, scope)
                _need(x.kind != BOOL, "a derived value is no condition: write it where it is used")
                scope.columns[name] = x.kind
                done.append((name, x))
            self.uses.add("op:derive")
            return Op("derive", items=tuple(done), out=tuple(scope.columns.items()), keys=keys)
        if "group" in raw and set(raw) <= {"group", "agg"}:
            return self.group(raw, cols, keys)
        if set(raw) == {"join"}:
            return self.join(raw["join"], cols, out, keys)
        if "order" in raw and set(raw) <= {"order", "take", "skip"}:
            order = self.order(raw["order"], cols, keys, needs_key=True)
            take, skip = raw.get("take", 1), raw.get("skip", 0)
            _need(
                type(take) is int and 1 <= take <= 1000 and type(skip) is int and 0 <= skip <= 1000,
                "a bad take",
            )
            self.uses.add("op:order")
            single = keys if take > 1 else ((), *keys)
            return Op("order", order=order, take=take, skip=skip, out=out, keys=single)
        if set(raw) == {"window"}:
            return self.windows(raw["window"], cols, keys)
        if set(raw) == {"distinct"}:
            names = raw["distinct"]
            _need(
                isinstance(names, list) and names and all(n in cols for n in names), "distinct names columns"
            )
            _need(len(set(names)) == len(names), "distinct names a column once")
            self.uses.add("op:distinct")
            return Op(
                "distinct", columns=tuple(names), out=tuple((n, cols[n]) for n in names), keys=(tuple(names),)
            )
        if head in SET_OPS and len(raw) == 1:
            other = self.steps.get(raw[head]) if isinstance(raw[head], str) else None
            _need(other is not None, f"{head} names an earlier step")
            assert other is not None
            _need(other.out == out, f"{head} needs a step of the same columns in the same order")
            self.uses.add(f"op:set.{head}")
            return Op("set", step=raw[head], join=head, out=out, keys=(tuple(n for n, _ in out),))
        raise AlgebraError("an unknown operation")

    def group(self, raw: dict, cols: dict[str, str], keys: tuple[tuple[str, ...], ...]) -> Op:
        names = raw["group"]
        _need(isinstance(names, list) and all(isinstance(n, str) for n in names), "group columns")
        _need(len(set(names)) == len(names) <= 8, "group columns")
        for n in names:
            _need(n in cols, f"no column {n}")
            _need(cols[n] not in (REAL, BOOL), "a group column is no decimal and no true or false")
        aggs = raw.get("agg", {})
        _need(isinstance(aggs, dict) and len(aggs) <= 16, "aggregates are an object")
        _need(bool(names) or bool(aggs), "a group has a column or an aggregate")
        inside = tuple(tuple(c for c in k if c not in names) for k in keys)
        out = {n: cols[n] for n in names}
        done = []
        for name, node in aggs.items():
            self.new(name, out)
            a = self.agg(node, _Scope(cols), inside)
            out[name] = a.kind
            done.append((name, a))
        self.uses.add("op:group")
        return Op(
            "group", items=tuple(done), columns=tuple(names), out=tuple(out.items()), keys=(tuple(names),)
        )

    def later(self, name: object) -> str:
        """What a join to a step not yet written is told."""
        if isinstance(name, str) and name in self.written:
            return f"step {name} is written after this step: a join reads a step written before it"
        return f"{name} is no step: a join reads a step written before it"

    def join(self, spec: object, cols: dict[str, str], out: Columns, keys: tuple[tuple[str, ...], ...]) -> Op:
        _need(
            isinstance(spec, dict)
            and {"step", "kind", "on"} <= set(spec) <= {"step", "kind", "on", "where", "as"},
            "a bad join",
        )
        assert isinstance(spec, dict)
        other = self.steps.get(spec["step"]) if isinstance(spec["step"], str) else None
        _need(other is not None, self.later(spec["step"]))
        assert other is not None
        kind = spec["kind"]
        _need(kind in KINDS, "a join is inner, left, semi, anti or mark")
        theirs = dict(other.out)
        pairs = []
        on = spec["on"]
        _need(isinstance(on, list), "on is a list")
        for item in on:
            _need(
                isinstance(item, list) and len(item) == 2 and all(isinstance(n, str) for n in item),
                'on lists [mine, theirs] pairs of column names, ["day", "day"] where both sides say day',
            )
            mine, their = item
            _need(mine in cols and their in theirs, f"no join column {item}")
            _need(
                cols[mine] == theirs[their] or (_numeric(cols[mine]) and _numeric(theirs[their])),
                "join columns differ in type",
            )
            pairs.append((mine, their))
        where = None
        if "where" in spec:
            where = self.cond(spec["where"], _Scope(cols, theirs))
        added: Columns = ()
        new = list(out)
        if kind in ("inner", "left"):
            joined = {t for _, t in pairs}
            _need(
                any(set(k) <= joined for k in other.keys),
                "an inner or left join needs a step unique on its columns; for pairs of rows that share "
                'a value, cross the step with itself ({"cross": [S, {"source": S, "suffix": "_b"}]}) and '
                "keep the pairs that share it with a filter",
            )
            added = tuple((n, k) for n, k in other.out if n not in joined)
            for n, _ in added:
                _need(
                    n not in self.periodic or n not in cols,
                    f"the joined column {n} is named like a column of the periods this step reads",
                )
                _need(n not in cols, f"a joined column is named like another: {n}")
            new += list(added)
        mark = ""
        if kind == "mark":
            mark = spec.get("as", "")
            self.new(mark, cols)
            new.append((mark, BOOL))
        else:
            _need("as" not in spec, '"as" names the column of a mark join')
        self.uses.add(f"op:join.{kind}")
        return Op(
            "join",
            cond=where,
            step=spec["step"],
            join=kind,
            pairs=tuple(pairs),
            added=added,
            mark=mark,
            out=tuple(new),
            keys=keys,
        )

    def windows(self, raw: object, cols: dict[str, str], keys: tuple[tuple[str, ...], ...]) -> Op:
        _need(isinstance(raw, dict) and 0 < len(raw) <= 8, "windows are an object")
        assert isinstance(raw, dict)
        scope = dict(cols)
        done = []
        for name, node in raw.items():
            self.new(name, scope)
            w = self.window(node, scope, keys)
            done.append((name, w))
            scope[name] = w.kind
        return Op("window", items=tuple(done), out=tuple(scope.items()), keys=keys)

    def window(self, node: object, cols: dict[str, str], keys: tuple[tuple[str, ...], ...]) -> Win:
        _need(isinstance(node, dict) and "fn" in node, "a window is an object with fn")
        assert isinstance(node, dict)
        _need(set(node) <= {"fn", "of", "per", "order", "offset", "frame"}, "a window holds no other key")
        fn = node["fn"]
        _need(fn in WINDOWS, "an unknown window function")
        per = node.get("per", [])
        _need(
            isinstance(per, list) and all(isinstance(c, str) and c in cols for c in per), "per names columns"
        )
        rests = tuple(tuple(c for c in k if c not in per) for k in keys)
        self.uses.add(f"op:window.{fn}")
        of = None
        if fn not in ("row_number", "rank", "dense_rank", "count"):
            of = self.expr(node.get("of"), _Scope(cols))
            _need(of.kind != BOOL, "a window value is no condition")
        else:
            _need("of" not in node, f"{fn} has no of")
        order: tuple[tuple[str, str], ...] = ()
        offset, frame = 1, None
        kind = INT
        if fn in FRAMED:
            if "order" in node:
                order = self.order(node["order"], cols, rests, needs_key=True)
                frame = node.get("frame")
                _need(
                    frame is None or frame == "before" or (type(frame) is int and 1 <= frame <= 1000),
                    "a bad frame",
                )
                if frame == "before":
                    self.uses.add("op:window.frame.before")
                elif frame is not None:
                    self.uses.add("op:window.frame.rows")
            else:
                _need("frame" not in node, "a frame needs an order")
            if fn == "count":
                kind = INT
            else:
                assert of is not None
                _need(_numeric(of.kind) or (fn in ("min", "max") and of.kind == DATE), "a bad window value")
                kind = REAL if fn == "avg" else of.kind
        else:
            _need("order" in node and "frame" not in node, f"{fn} needs an order and has no frame")
            total = fn in ("lag", "lead", "first", "last", "row_number")
            order = self.order(node["order"], cols, rests, needs_key=total)
            if not total:
                named = {c for c, _ in order}
                _need(not any(r and set(r) <= named for r in rests), "a rank orders by the ranked value only")
            if fn in ("lag", "lead"):
                offset = node.get("offset", 1)
                _need(type(offset) is int and 1 <= offset <= 1000, "an offset is 1 to 1000")
            else:
                _need("offset" not in node, "only lag and lead take an offset")
            if fn in ("first", "last"):
                _need(bool(per), "a first or last value in a window is within a group")
            if of is not None:
                kind = of.kind
        return Win(fn, of, tuple(per), order, offset, frame, kind)

    def order(
        self, node: object, cols: dict[str, str], keys: tuple[tuple[str, ...], ...], needs_key: bool
    ) -> tuple[tuple[str, str], ...]:
        _need(isinstance(node, list) and 0 < len(node) <= 8, "an order is a list of [column, direction]")
        assert isinstance(node, list)
        done = []
        for item in node:
            _need(isinstance(item, list) and len(item) == 2 and item[1] in ("asc", "desc"), "a bad order")
            _need(isinstance(item[0], str) and item[0] in cols, "an order names a column")
            _need(cols[item[0]] != BOOL, "an order is not on true or false")
            done.append((item[0], item[1]))
        if needs_key:
            named = {c for c, _ in done}
            _need(
                any(set(k) <= named for k in keys) or not keys, "the order does not decide between two rows"
            )
        return tuple(done)

    def agg(self, node: object, scope: _Scope, inside: tuple[tuple[str, ...], ...]) -> Agg:
        _need(isinstance(node, list) and node and node[0] in AGGREGATES, "an unknown aggregate")
        assert isinstance(node, list)
        fn, args = node[0], node[1:]
        self.uses.add(f"agg:{fn}")
        if fn == "count":
            _need(len(args) <= 1, "count takes a condition at most")
            return Agg(fn, None, self.cond(args[0], scope) if args else None, (), INT)
        if fn in ("any", "all"):
            _need(len(args) == 1, f"{fn} takes a condition")
            return Agg(fn, None, self.cond(args[0], scope), (), BOOL)
        if fn in ("first", "last"):
            _need(len(args) in (2, 3), f"{fn} takes a value, an order and a condition")
            e = self.expr(args[0], scope)
            _need(e.kind != BOOL, "a bad aggregate value")
            order = self.order(args[1], scope.columns, inside, needs_key=True)
            c = self.cond(args[2], scope) if len(args) == 3 else None
            return Agg(fn, e, c, order, e.kind)
        _need(len(args) in (1, 2), f"{fn} takes a value and a condition")
        e = self.expr(args[0], scope)
        c = self.cond(args[1], scope) if len(args) == 2 else None
        if fn == "sum":
            _need(_numeric(e.kind), "a sum is of a number")
            return Agg(fn, e, c, (), e.kind)
        if fn == "avg":
            _need(_numeric(e.kind), "an average is of a number")
            return Agg(fn, e, c, (), REAL)
        if fn == "count_distinct":
            _need(e.kind not in (REAL, BOOL), "a bad aggregate value")
            return Agg(fn, e, c, (), INT)
        _need(e.kind != BOOL, "a bad aggregate value")
        return Agg(fn, e, c, (), e.kind)

    def new(self, name: object, cols: dict[str, str]) -> None:
        _need(
            isinstance(name, str) and _NAME.fullmatch(name) is not None,
            f"{json.dumps(name)} is no column name: a new column is named in lower case letters, digits "
            "and _, starting with a letter, at most 48 characters",
        )
        _need(
            name not in self.periodic or name not in cols,
            f"the name {name} is a column of the periods this step reads: give the new column another name",
        )
        _need(name not in cols, f"the name {name} is used twice")

    # --- expressions --------------------------------------------------------------------------
    def cond(self, node: object, scope: _Scope) -> X:
        x = self.expr(node, scope)
        _need(x.kind == BOOL, "a condition is true or false")
        return x

    def expr(self, node: object, scope: _Scope, want: str | None = None) -> X:
        self.nodes += 1
        _need(self.nodes <= MAX_NODES, "the plan is too large")
        self.depth += 1
        _need(self.depth <= MAX_DEPTH, "the plan is too deep")
        try:
            return self._expr(node, scope, want)
        finally:
            self.depth -= 1

    def _expr(self, node: object, scope: _Scope, want: str | None) -> X:
        if isinstance(node, bool):
            return X("lit", (node,), BOOL)
        if type(node) is int:
            _need(abs(node) <= MAX_NUMBER, "a number is too large")
            return X("lit", (node,), INT)
        if isinstance(node, str):
            return self.word(node, scope, want)
        _need(isinstance(node, list) and node and isinstance(node[0], str), "a bad expression")
        assert isinstance(node, list)
        op, args = node[0], node[1:]
        if op == "their":
            _need(len(args) == 1 and args[0] in scope.their, "their names a column of the other step")
            return X("their", (args[0],), scope.their[args[0]])
        if op == "text":
            _need(
                len(args) == 1 and isinstance(args[0], str) and len(args[0]) <= 200, "text holds one string"
            )
            return X("lit", (args[0],), TEXT)
        if op in ("and", "or"):
            _need(1 <= len(args) <= 16, f"{op} takes conditions")
            self.uses.add(f"fn:{op}")
            return X(op, tuple(self.cond(a, scope) for a in args), BOOL)
        if op == "not":
            _need(len(args) == 1, "not takes one")
            self.uses.add("fn:not")
            return X(op, (self.cond(args[0], scope),), BOOL)
        if op in COMPARISONS:
            _need(len(args) == 2, "a comparison takes two")
            a, b = self.pair(args[0], args[1], scope)
            self.comparable(a, b, op in ("eq", "ne"))
            self.uses.add(f"fn:{op}")
            return X(op, (a, b), BOOL)
        if op == "in":
            _need(len(args) == 2 and isinstance(args[1], list) and 0 < len(args[1]) <= 16, "in takes a list")
            x = self.expr(args[0], scope)
            values = tuple(self.expr(v, scope, x.kind) for v in args[1])
            for v in values:
                _need(v.op == "lit", "in lists written values")
                self.comparable(x, v, True)
            self.uses.add("fn:in")
            return X(op, (x, *values), BOOL)
        if op == "between":
            _need(len(args) == 3, "between takes a value and two ends")
            x = self.expr(args[0], scope)
            low, high = self.expr(args[1], scope, x.kind), self.expr(args[2], scope, x.kind)
            self.comparable(x, low, False)
            self.comparable(x, high, False)
            self.uses.add("fn:between")
            return X(op, (x, low, high), BOOL)
        if op == "is_undefined":
            _need(len(args) == 1, "is_undefined takes one")
            self.uses.add("fn:is_undefined")
            return X(op, (self.expr(args[0], scope),), BOOL)
        _need(op in FUNCTIONS, f"unknown operation {op}")
        if op in ("add", "sub", "mul"):
            _need(len(args) == 2, f"{op} takes two")
            a, b = self.expr(args[0], scope), self.expr(args[1], scope)
            self.uses.add(f"fn:{op}")
            if op != "mul" and a.kind == DATE and b.kind == INT:
                return X(op, (a, b), DATE)
            # 1 added to a number of days between two days, or -1 taken from it; the gap less 1 is
            # the number of days strictly between.
            added = op == "add" and any(
                x.op == "days_between" and y.op == "lit" and y.args[0] == 1 for x, y in ((a, b), (b, a))
            )
            taken = op == "sub" and a.op == "days_between" and b.op == "lit" and b.args[0] == -1
            _need(
                not (added or taken),
                "1 is never added to a number of days between two days: count_days is the number of "
                "days with both end days counted, days_between the gap; write the one the question "
                "states",
            )
            _need(_numeric(a.kind) and _numeric(b.kind), f"{op} is of numbers, or a day and a whole number")
            return X(op, (a, b), INT if a.kind == b.kind == INT else REAL)
        if op in ("div", "percent"):
            _need(len(args) == 3 and args[2] in MODES, f"{op} takes two numbers and a mode")
            a, b = self.expr(args[0], scope), self.expr(args[1], scope)
            _need(_numeric(a.kind) and _numeric(b.kind), f"{op} is of numbers")
            self.uses.add(f"fn:{op}.{args[2]}")
            return X(op, (a, b), REAL if args[2] == "exact" else INT, (args[2],))
        if op == "round":
            _need(len(args) == 2 and args[1] in MODES[1:], "round takes a number and a mode")
            x = self.expr(args[0], scope)
            _need(_numeric(x.kind), "round is of a number")
            self.uses.add(f"fn:round.{args[1]}")
            return X(op, (x,), INT, (args[1],))
        if op == "abs":
            _need(len(args) == 1, "abs takes one")
            x = self.expr(args[0], scope)
            _need(_numeric(x.kind), "abs is of a number")
            self.uses.add("fn:abs")
            return X(op, (x,), x.kind)
        if op == "mod":
            _need(len(args) == 2, "mod takes two")
            a, b = self.expr(args[0], scope), self.expr(args[1], scope)
            _need(a.kind == b.kind == INT, "mod is of whole numbers")
            self.uses.add("fn:mod")
            return X(op, (a, b), INT)
        if op in ("least", "greatest"):
            _need(len(args) == 2, f"{op} takes two")
            a, b = self.pair(args[0], args[1], scope)
            _need(
                (_numeric(a.kind) and _numeric(b.kind)) or a.kind == b.kind == DATE,
                f"{op} is of numbers or days",
            )
            self.uses.add(f"fn:{op}")
            return X(op, (a, b), a.kind if a.kind == b.kind else REAL)
        if op == "if":
            _need(len(args) == 3, "if takes a condition and two values")
            c = self.cond(args[0], scope)
            a, b = self.pair(args[1], args[2], scope)
            _need(a.kind == b.kind or (_numeric(a.kind) and _numeric(b.kind)), "if gives one type")
            _need(a.kind != BOOL, "if gives a value")
            self.uses.add("fn:if")
            return X(op, (c, a, b), a.kind if a.kind == b.kind else REAL)
        if op == "coalesce":
            _need(len(args) == 2, "coalesce takes two")
            a, b = self.pair(args[0], args[1], scope)
            _need(a.kind == b.kind or (_numeric(a.kind) and _numeric(b.kind)), "coalesce gives one type")
            self.uses.add("fn:coalesce")
            return X(op, (a, b), a.kind if a.kind == b.kind else REAL)
        if op == "days_between":
            _need(len(args) == 2, "days_between takes two days")
            self.uses.add("fn:days_between")
            return X(op, self.days(args, scope), INT)
        if op == "count_days":
            _need(len(args) in (2, 3), "count_days takes two days and weekdays")
            days = (1, 2, 3, 4, 5, 6, 7)
            if len(args) == 3:
                _need(
                    isinstance(args[2], list)
                    and args[2]
                    and all(type(n) is int and 1 <= n <= 7 for n in args[2]),
                    "weekdays are numbers 1 to 7",
                )
                days = tuple(sorted(set(args[2])))
            self.uses.add("fn:count_days")
            return X(op, self.days(args[:2], scope), INT, (days,))
        if op == "months_between":
            _need(len(args) == 3 and args[2] in MONTH_RULES, "months_between takes two days and a rule")
            self.uses.add(f"fn:months_between.{args[2]}")
            return X(op, self.days(args[:2], scope), INT, (args[2],))
        if op == "add_months":
            _need(len(args) == 3 and args[2] in SHIFT_RULES, "add_months takes a day, a number and a rule")
            d, n = self.expr(args[0], scope, DATE), self.expr(args[1], scope)
            _need(d.kind == DATE and n.kind == INT, "add_months takes a day and a whole number")
            self.uses.add(f"fn:add_months.{args[2]}")
            return X(op, (d, n), DATE, (args[2],))
        if op in ("period_start", "period_end"):
            _need(len(args) == 2 and args[1] in UNITS[1:], f"{op} takes a day and a unit")
            d = self.expr(args[0], scope, DATE)
            _need(d.kind == DATE, f"{op} takes a day")
            self.uses.add(f"fn:{op}.{args[1]}")
            return X(op, (d,), DATE, (args[1],))
        if op in DAY_PARTS:
            _need(len(args) == 1, f"{op} takes one day")
            d = self.expr(args[0], scope, DATE)
            _need(d.kind == DATE, f"{op} takes a day")
            self.uses.add(f"fn:{op}")
            return X(op, (d,), INT)
        assert op in TEXT_FNS
        if op in ("length", "trim"):
            _need(len(args) == 1, f"{op} takes one text")
            t = self.expr(args[0], scope)
            _need(t.kind == TEXT, f"{op} takes a text")
            self.uses.add(f"fn:{op}")
            return X(op, (t,), INT if op == "length" else TEXT)
        _need(len(args) == 2, f"{op} takes two texts")
        t, s = self.expr(args[0], scope), self.expr(args[1], scope, TEXT)
        _need(t.kind == s.kind == TEXT, f"{op} takes two texts")
        self.uses.add(f"fn:{op}")
        return X(op, (t, s), BOOL)

    def days(self, args: list, scope: _Scope) -> tuple[X, X]:
        a, b = self.expr(args[0], scope, DATE), self.expr(args[1], scope, DATE)
        _need(a.kind == b.kind == DATE, "two days are needed")
        return a, b

    def word(self, word: str, scope: _Scope, want: str | None) -> X:
        if word in scope.columns:
            return X("col", (word,), scope.columns[word])
        if want in CATEGORIES:
            domain = self.cat.domain(want)  # type: ignore[arg-type]
            _need(word in domain, f"{word} is no listed value")
            return X("lit", (domain[word],), want)  # type: ignore[arg-type]
        if want == TEXT:
            raise AlgebraError(f'{word} is no column: a written text is ["text", "..."]')
        if _ISO.fullmatch(word) and want in (None, DATE):
            return X("lit", (self.day(word),), DATE)
        raise AlgebraError(f"{word} is no column and no value here{self.elsewhere(word)}")

    def elsewhere(self, word: str) -> str:
        """Where a name that this step lacks is a column: of the rows or of the parents of the
        release, or of an earlier step."""
        places = [
            s
            for s in (ROWS, PARENTS)
            if s in self.cat.sources() and word in dict(base_columns(self.cat, s, self.text_fields))
        ]
        places += [name for name, step in self.steps.items() if word in dict(step.out)]
        return f": {word} is a column of {', '.join(places)}, not of this step" if places else ""

    def pair(self, a: object, b: object, scope: _Scope) -> tuple[X, X]:
        """Two expressions compared or combined: a written value takes the type of the other side."""
        if self.literal(a, scope) and not self.literal(b, scope):
            right = self.expr(b, scope)
            return self.expr(a, scope, right.kind), right
        left = self.expr(a, scope)
        return left, self.expr(b, scope, left.kind)

    def literal(self, node: object, scope: _Scope) -> bool:
        return isinstance(node, str) and node not in scope.columns

    def comparable(self, a: X, b: X, equality: bool) -> None:
        if _numeric(a.kind) and _numeric(b.kind):
            return
        _need(a.kind == b.kind, "two different types are compared")
        _need(equality or a.kind != BOOL, "true and false have no order")
