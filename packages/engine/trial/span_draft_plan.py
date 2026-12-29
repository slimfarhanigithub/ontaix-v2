"""The typed plan of the drafting route: checked against the release catalog, compiled to one
statement and rendered in plain English, all in one walk.

A plan is a JSON object `{"steps": [...], "answer": expression, "empty": whole number}`. A model
drafts it; nothing of it reaches the statement as written. Every name is looked up in the catalog
or in an earlier step, every value in the values the release lists, every number and day is
parsed and written again, and every expression is typed. One thing that does not check raises
`PlanError` and no statement exists.

Sources. `rows`, `parents`, `places`, `regions` (see `span_draft_catalog`) and every earlier step;
`{"pairs": S}`, every pair of two different rows of an earlier step S; `{"years": [Y1, Y2]}`, one
row per year from Y1 to Y2, both included, with the column `year`, also a year without any row.

A step is `{"name": n, "from": source, "do": [operation, ...]}`. The operations are applied in the
order written, each to the rows the one before left:

    {"filter": condition}      keeps the rows for which the condition is true
    {"join": {"step": s, "on": [columns]}}
                               adds the columns of the one row of a grouped step whose group
                               columns equal these columns; undefined where no row matches
    {"group": [columns], "agg": {name: aggregate}}
                               one row per combination that occurs; an empty list gives exactly
                               one row, also when there is no row; the columns are then the group
                               columns and the aggregates
    {"window": {name: {"fn", "of", "per", "order", "offset", "frame"}}}
                               a value from other rows; a sum, count, min, max or avg with an
                               order runs from the first row up to the current one, with the
                               frame "before" over the earlier rows only, with a frame N over
                               the current row and the N - 1 before it; lag and lead reach
                               "offset" rows back or ahead, 1 when not given; a later entry
                               may name an earlier one
    {"calc": {name: expression}}
                               values per row, in the order written; a later one may name an
                               earlier
    {"top": {"order": [[column, "asc" or "desc"], ...], "n": N, "skip": K}}
                               the rows K+1 to K+N in that order; the order must name every
                               column that identifies a row

Aggregates. ["count"] and ["count", condition] are 0 on nothing; ["sum", e] and ["sum", e,
condition] are 0 on nothing; ["min" | "max" | "avg", e, condition?] and ["first" | "last", e,
order, condition?] are undefined on nothing; ["distinct", e, condition?] counts different values.

Expressions. A whole number, a column, a quoted value of the column it is compared with, a day
"YYYY-MM-DD", and:

    ["add" | "sub" | "mul", a, b]   of numbers; add and sub also move a day by whole days
    ["div", a, b, mode]         a / b; mode exact (a decimal), floor, ceil, trunc or nearest
                                (a half goes away from zero); undefined when b is 0
    ["percent", a, b, mode]     100 * a / b, as div
    ["round", x, mode]          a decimal to a whole number
    ["days", d1, d2, ends]      the number of days from d1 to d2; ends is "gap" (d2 minus d1:
                                the same day is 0, the next day 1) or "both" (both end days
                                counted: the same day is 1; 0 when d2 is before d1)
    ["weekday", d]              1 Monday to 7 Sunday
    ["year", d], ["month", d]   whole numbers
    ["day", d]                  the day of the month, 1 to 31
    ["daynum", d]               whole days since 2000-01-01; compared only with another day
                                number, never with a written number
    ["abs", x], ["least", a, b], ["greatest", a, b]
    ["if", condition, a, b], ["coalesce", a, b]
    ["from", source, aggregate] one value over all rows of a source or an earlier step
    ["rows", aggregate]         in a step over parents, places or regions: over the rows of
                                that parent, place or region
    ["parents", aggregate]      in a step over regions: over the parents of that region
    ["calendar_days", d1, d2]   as ["days", d1, d2, "both"]; a third item lists the weekdays
                                that count; d1 and d2 are written days or any expressions of
                                days
    ["shift", d, n, unit, rule] the day n years or n months (unit "years" or "months") after d,
                                n a whole number, negative for before; where the month reached
                                lacks the day of the month of d, rule "clamped" takes the last
                                day of that month and "next" the first day of the next month

Conditions. ["and" | "or", ...], ["not", c], ["eq" | "ne" | "lt" | "le" | "gt" | "ge", a, b],
["in", x, [values]], ["between", x, low, high] (both ends included), ["null", x],
["exists", step, [columns]] (a row of that step has the same values in these columns; with a fourth
item [day, low, high], one whose day lies from low to high days after this row's day), a
true-or-false column, true, false. A comparison with an undefined value is not true.

The answer is one whole number. An undefined answer is reported as `empty`, 0 when not given.

End days. A plan says of every number of days how its end days count, and nothing else adds
the second end day: 1 added to a gap is refused. A rank orders by the ranked value only: an
order that names every column that identifies a row never ties. A comparison has two different
sides. A group has a column or an aggregate. Arithmetic of written numbers is done here, and
the statement holds its result.

Groups. The walk notes every order (top, first, last, an ordered window) and every largest or
smallest value taken over groups: places, regions, or the things the rows belong to, grouped,
listed or carried by a window "per" one of them. It says over which groups each is taken: those
that have a matching row, every listed one (a group without a matching row takes part, a count or
a sum of it is 0), or partly the one and partly the other (`Features.picks`). An order or a value
inside each group is no such pick. Neither is the largest value over groups of a value never below
0 (a count, the days from the earliest to the latest day of a group), read as the answer itself
with 0 for an undefined answer, directly or as the value of the first group in its descending
order: the two readings give the same figure there. The statement and the wording do not change.

Names. A step is named once. A calculated, windowed or joined column takes a name no column of
the step carries at that point. After a group the columns are the group columns and the
aggregates, so an aggregate may take the name of a column that is not grouped on.

The statement. Every step is a common table expression. The last line reads one figure through
one aggregate, as the shared screen of the trial asks: where the answer is built from counts,
sums and averages over one source or step, that line is the aggregate itself over that step;
otherwise the answer is formed in a one-row relation and the last line sums that row.

Text is ordered by code point. An undefined value stands last in every order.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from datetime import date, timedelta

from ontaix_engine.analytics.related import RelatedRelease
from trial.span_draft_catalog import (
    BOOL,
    CATEGORIES,
    DATE,
    INT,
    PARENTS,
    PLACE,
    PLACES,
    REAL,
    REGION,
    REGIONS,
    ROWS,
    STATE,
    Catalog,
)

MAX_STEPS = 8
MAX_OPS = 10
MAX_NODES = 600
MAX_DEPTH = 14
MAX_NUMBER = 10**12
_NAME = re.compile(r"[a-z][a-z0-9_]{0,47}")
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
_CMP = {"eq": "=", "ne": "<>", "lt": "<", "le": "<=", "gt": ">", "ge": ">="}
_CMP_TEXT = {
    "eq": "is",
    "ne": "is not",
    "lt": "is below",
    "le": "is at most",
    "gt": "is above",
    "ge": "is at least",
}
_MODES = ("exact", "floor", "ceil", "trunc", "nearest")
_MODE_TEXT = {
    "exact": "as a decimal",
    "floor": "rounded down",
    "ceil": "rounded up",
    "trunc": "cut towards zero",
    "nearest": "rounded to the nearest whole number, a half away from zero",
}
_WINDOWS = (
    "lag",
    "lead",
    "first",
    "last",
    "row_number",
    "rank",
    "dense_rank",
    "sum",
    "count",
    "min",
    "max",
    "avg",
)
_FRAMED = ("sum", "count", "min", "max", "avg")
_WINDOW_KEYS = ("fn", "of", "per", "order", "offset", "frame")
_BAD_WINDOW = (
    'a window is {"fn": F, "of": EXPR, "per": [columns], "order": ORDER} and may hold "offset" '
    '(lag and lead: how many rows back or ahead) or "frame" (sum, count, min, max, avg with an '
    'order: "before" or a number of rows); it holds no other key'
)
_BAD_DAYS = (
    'days takes two days and how the end days count: ["days", d1, d2, "gap"] is d2 minus d1 (the '
    'same day is 0, the next day 1); ["days", d1, d2, "both"] counts both end days (the same day '
    "is 1)"
)
_PLUS_ONE = (
    'a number of days with both end days counted is ["days", d1, d2, "both"]: 1 is never added to a gap'
)
_CARRIED = ("min", "max", "avg", "sum", "first", "last")
_MONTHS = ("clamped", "day", "calendar")
_SHIFTS = ("clamped", "next")
_BAD_SHIFT = (
    'shift takes a day, a whole number, a unit and a rule: ["shift", d, n, "years" or "months", '
    '"clamped" or "next"] is the day n years or months after d; where the month reached lacks the day '
    'of the month of d, "clamped" takes the last day of that month and "next" the first day of the next'
)
_BAD_YEARS = (
    '{"years": [Y1, Y2]} lists the years from Y1 to Y2, both included: two written years, at most 100 apart'
)
_BAD_MONTHS = (
    'months takes two days and a rule: ["months", d1, d2, "clamped"] counts whole months, n months '
    'after d1 keeping its day of the month or the last day of a shorter month; "day" counts whole '
    'months reached only on the same day of the month; "calendar" counts the months between their months'
)  # aggregates that hand a gap on
_WEEKDAYS = ("", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_EPOCH = "CAST('2000-01-01' AS DATE)"  # a Saturday
_BAD_AGG = (
    'an aggregate is a list such as ["count"], ["count", COND], ["sum", EXPR] or ["max", EXPR, COND]; '
    'arithmetic stands around ["from", ...] values, never inside one'
)
# What the last line of a statement may hold beside its aggregates.
_FLAT_AGGS = ("count", "sum", "avg", "distinct")
_FLAT_OPS = ("add", "sub", "mul", "div", "percent", "round", "abs", "coalesce")
_FLAT_MODES = ("exact", "floor", "ceil", "nearest")


class PlanError(ValueError):
    """A plan that does not check against the catalog or the language."""


@dataclass(frozen=True)
class Term:
    """One checked expression: its statement text, its type and its plain wording."""

    sql: str
    kind: str
    text: str
    value: int | None = None  # the number itself, where the expression is a written number


@dataclass
class Features:
    """What a plan names and does, for the checks on a draft."""

    states: set[str] = field(default_factory=set)  # stored codes
    places: set[str] = field(default_factory=set)
    regions: set[str] = field(default_factory=set)
    numbers: list[int] = field(default_factory=list)
    dates: set[str] = field(default_factory=set)
    weekdays: bool = False
    flag: bool = False
    signed: bool = False  # the answer is a subtraction that is not made unsigned
    ops: set[str] = field(default_factory=set)
    sources: set[str] = field(default_factory=set)
    columns: set[str] = field(default_factory=set)
    empty: int = 0  # the figure reported when the answer is undefined
    # How the numbers of days of the plan count their end days: gap, both, or period for the
    # days of a written period.
    ends: set[str] = field(default_factory=set)
    # Aggregates that a listed place or region without any row would change, each as text.
    left_out: list[str] = field(default_factory=list)
    # Counts that count something once per place it has rows at, each as text.
    pairs: list[str] = field(default_factory=list)
    # Sums and averages of a value of the parent record taken over detail rows, each as text.
    repeated: list[str] = field(default_factory=list)
    # Counts of the rows of a step that keeps one row, each as text.
    one_row: list[str] = field(default_factory=list)
    # Every order and every largest or smallest value taken over groups, each as (shape, over,
    # text): over is "place", "region" or "entity"; shape says which groups take part, "matched"
    # (those with a matching row), "every" (every listed one, also one without a matching row)
    # or "mixed" (some without a matching row and not others).
    picks: list[tuple[str, str, str]] = field(default_factory=list)
    # Averages and counts taken across groups whose groups depend on the reading, each as
    # (shape, over, text) as in `picks`.
    spread: list[tuple[str, str, str]] = field(default_factory=list)
    # Roundings of a value that can be below 0, each as text.
    rounded: list[str] = field(default_factory=list)
    # The rules of every number of months the plan counts: clamped, day or calendar.
    months: set[str] = field(default_factory=set)
    # Numbers of days from a day to the day of the row before it, or from the day of the row after
    # it to that day, in the order of that day: never above 0, each as text.
    backward: list[str] = field(default_factory=list)
    # The rules of every day the plan moves by years or months: clamped or next.
    shifts: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class Compiled:
    sql: str
    text: str
    features: Features
    # The same statement with every "if" undefined where its condition is undefined: where the
    # two give different figures, an undefined comparison decided the answer.
    strict: str = ""
    # The wording in which an aggregate over the parent records of a region states its condition
    # "over the rows": the rendering the requests "days", "ends", "words" and "own" show to the
    # comparison. `text` names those records and says that each counts once.
    rows_text: str = ""
    # The wording of `text` that also says, of a group over the listed places or regions that
    # occur among the rows of a step, that one without any of those rows takes no part.
    part_text: str = ""
    # The wording of `part_text` in which a step that filters or picks rows is read as the rows
    # that remain at the end of it, after its last filter, and its rows are counted as "these rows".
    remains_text: str = ""


@dataclass(frozen=True)
class _Col:
    sql: str  # the column name in the statement
    kind: str
    gap: bool = False  # a number of days taken as a gap
    listed: bool = False  # a value of the list of places or regions, not a column of a table
    record: bool = False  # a value of the parent record, the same on each of its detail rows
    # A value per group (shape, over), as `Features.picks` names them: a total, a count or another
    # aggregate of the records of one place, region or entity.
    per: tuple[str, str] | None = None
    floor: bool = False  # a value never below 0: a count, or the days from the first to the last
    # The aggregate a value of a group is, as ("min" or "max", what it takes), for the days from the
    # earliest to the latest of the same value.
    origin: tuple[str, str] | None = None
    positive: bool = False  # a count of the rows of a group, at least 1 for every group that occurs
    numbered: tuple[str, ...] = ()  # the "per" columns of a row_number window
    yearly: bool = False  # the year of a day, calculated from the rows


@dataclass(frozen=True)
class _Table:
    """A source or a finished step as later steps see it."""

    sql: str  # the name in the statement
    columns: dict[str, _Col]
    key: tuple[str, ...]  # the columns that identify a row; () for exactly one row
    unit: str | None  # parents, places or regions where a row is still one of those
    grouped: tuple[str, ...] | None
    text: str
    # Set where the rows are the listed places or regions that occur among rows or parents, so
    # one with nothing has no row: the tag of that grouping.
    partial: str | None = None
    whole: bool = False  # the rows are every listed place or region, each once
    single: bool = False  # the step keeps the first row of an order: one row at most
    narrowed: bool = False  # a step that filters or picks rows: it ends with fewer than it took
    groups: tuple[str, str] | None = None  # the rows are groups (shape, over), as `_Col.per`
    cut: bool = False  # a filter or a pick removed rows on the way here


@dataclass
class _State:
    """A step while its operations are applied."""

    sql: str
    columns: dict[str, _Col]
    key: tuple[str, ...]
    unit: str | None
    grouped: tuple[str, ...] | None
    partial: str | None = None
    whole: bool = False
    single: bool = False
    groups: tuple[str, str] | None = None
    cut: bool = False


@dataclass
class _Scope:
    columns: dict[str, _Col]
    alias: str
    unit: str | None = None
    inline: dict[str, Term] = field(default_factory=dict)
    gaps: set[str] = field(default_factory=set)  # names added by this operation that are gaps
    partial: str | None = None
    grouped: tuple[str, ...] | None = None
    groups: tuple[str, str] | None = None  # the rows are groups (shape, over)
    pers: dict[str, tuple[str, str]] = field(default_factory=dict)  # values per group added here
    within: tuple[str, ...] = ()  # the kinds of group an order or an aggregate here stays inside
    single: bool = False  # each group of `within` holds one row: an order inside it picks nothing


def compile_plan(plan: object, cat: Catalog) -> Compiled:
    """The statement and the wording of a plan. Raises PlanError for anything that does not check."""
    try:
        found = _Walk(cat).plan(plan)
        strict = _Walk(cat, strict=True).plan(plan).sql
        rows_text = _Walk(cat, rows_wording=True).plan(plan).text
        part_text = _Walk(cat, part_wording=True).plan(plan).text
        remains_text = _Walk(cat, part_wording=True, remains_wording=True).plan(plan).text
        return Compiled(found.sql, found.text, found.features, strict, rows_text, part_text, remains_text)
    except RecursionError as error:
        raise PlanError("too deep") from error


def _need(ok: object, why: str) -> None:
    if not ok:
        raise PlanError(why)


def _quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _listed(columns: dict[str, _Col], alias: str = "t") -> str:
    return ", ".join(f"{alias}.{c.sql}" for c in columns.values())


_ARITHMETIC = ("add", "sub", "mul", "div", "percent", "round", "abs", "coalesce", "least", "greatest")


def _values(node: object) -> list[str]:
    """The names an expression takes its value from: through arithmetic and the two values of
    an "if", not through a condition."""
    if isinstance(node, str):
        return [node]
    if not isinstance(node, list) or not node or not isinstance(node[0], str):
        return []
    if node[0] == "if":
        return [name for arg in node[2:] for name in _values(arg)]
    if node[0] in _ARITHMETIC:
        return [name for arg in node[1:] for name in _values(arg)]
    return []


def _numeric(kind: str) -> bool:
    return kind in (INT, REAL)


class _Walk:
    def __init__(
        self,
        cat: Catalog,
        strict: bool = False,
        rows_wording: bool = False,
        part_wording: bool = False,
        remains_wording: bool = False,
    ):
        self.cat = cat
        self.strict = strict
        self.rows_wording = rows_wording  # words the plan as `Compiled.rows_text` does
        self.part_wording = part_wording  # words the plan as `Compiled.part_text` does
        self.remains_wording = remains_wording  # with part_wording, as `Compiled.remains_text` does
        self.features = Features()
        self.tables: dict[str, _Table] = {}
        self.ctes: list[tuple[str, str]] = []
        self.used: set[str] = set()
        self.flat: str | None = None  # the one source the last line of the statement reads
        self.tables_sql: dict[str, str] = {}
        self.nodes = 0
        self.depth = 0
        self.partials = 0
        self.counted: set[str] = set()  # the partial groupings whose rows the plan counts
        self.sensitive: list[tuple[str, str]] = []  # (partial grouping, what it would change)
        self.physical = {c.name for c in (*cat.detail, *cat.parent)}
        self.reading: str | None = None  # the source or step a ["from", ...] value reads
        self.current: str = ""  # the step whose operations are applied
        # The largest value over groups of a value never below 0, and the first group in the
        # descending order of such a value, each as (its place in `Features.picks`, step, column).
        self.largest: list[tuple[int, str | None, str]] = []
        self.firsts: list[tuple[int, str | None, str]] = []
        # Picks taken back: the same figure in both readings.
        self.dropped: set[int] = set()
        # The picks of a position or rank per group by a count, taken back where the step keeps
        # only the first position.
        self.pending: dict[tuple[str, str], list[int]] = {}  # by (step, column)
        # The positions a step reading their step keeps the first of, with its first filter.
        self.confirmed: set[tuple[str, str]] = set()
        self.source = ""  # the source or step the current step reads
        self.layer = 0  # the operation of the current step being applied, from 1
        self.ranked: list[int] = []  # the picks of the window just read, where `pending` takes them
        self.reads: dict[str, int] = {}  # how often each step is read

    # --- the plan -----------------------------------------------------------------------------
    def plan(self, plan: object) -> Compiled:
        _need(isinstance(plan, dict), "a plan is an object")
        assert isinstance(plan, dict)
        _need({"answer"} <= set(plan) <= {"steps", "answer", "empty"}, "unknown key in the plan")
        steps = plan.get("steps", [])
        _need(isinstance(steps, list) and len(steps) <= MAX_STEPS, "too many steps")
        lines: list[str] = []
        for step in steps:
            lines.append(self.step(step))
        empty = plan.get("empty", 0)
        _need(type(empty) is int and abs(empty) <= MAX_NUMBER, "empty is a whole number")
        self.features.numbers.append(empty)
        self.features.empty = empty
        node = plan["answer"]
        _need(
            not (isinstance(node, list) and node[:1] == ["daynum"]),
            'a day number is no answer; the day of the month is ["day", d]',
        )
        self.flat = _flat_source(node)
        self.features.signed = _signed(node)
        answer = self.expr(plan["answer"], _Scope({}, ""))
        _need(
            answer.kind == INT,
            "the answer must be a whole number: round a division or an average with a mode",
        )
        lines.append(f"Answer: {answer.text}. When that is undefined, the answer is {empty}.")
        self._value_answer(node, empty)
        for step, column in self.confirmed:
            if self.reads.get(step) == 1:
                self.dropped |= set(self.pending.get((step, column), []))
        self.features.picks = [p for at, p in enumerate(self.features.picks) if at not in self.dropped]
        self.features.left_out = [text for tag, text in self.sensitive if tag not in self.counted]
        heads = [
            (f"src_{name}", self._base(name))
            for name in (ROWS, PARENTS, PLACES, REGIONS)
            if name in self.used
        ]
        if self.flat is not None:
            last = f"SELECT COALESCE({answer.sql}, {empty}) AS answer FROM {self.tables_sql[self.flat]} AS x"
            tail: list[tuple[str, str]] = []
        else:
            last = f"SELECT COALESCE(SUM(a.c_answer), {empty}) AS answer FROM s_answer AS a"
            tail = [("s_answer", f"SELECT {answer.sql} AS c_answer")]
        ctes = [f"{name} AS ({sql})" for name, sql in (*heads, *self.ctes, *tail)]
        return Compiled(f"WITH {', '.join(ctes)} {last}", "\n".join(lines), self.features)

    def _base(self, source: str) -> str:
        """The statement of a base source: only what the release permits."""
        cat = self.cat
        release = cat.release
        event = release.detail if isinstance(release, RelatedRelease) else release
        places = ", ".join(_quote(p) for p in cat.places)
        area = cat.role("area").name
        if source == PLACES:
            return " UNION ALL ".join(f"SELECT {_quote(p)} AS {area}" for p in cat.places)
        if not isinstance(release, RelatedRelease):
            cols = ", ".join(c.name for c in cat.detail)
            return f"SELECT {cols} FROM {event.table} WHERE {area} IN ({places})"
        parent_table = release.parent_table
        key, region = cat.role("key").name, cat.role("region").name
        regions = ", ".join(_quote(z) for z in cat.regions)
        own = [c.name for c in cat.parent if c.role != "key"]
        entity = cat.role("entity").name
        if source == REGIONS:
            return " UNION ALL ".join(f"SELECT {_quote(z)} AS {region}" for z in cat.regions)
        if source == PARENTS:
            cols = ", ".join([f"{key} AS {entity}", *own])
            return f"SELECT {cols} FROM {parent_table} WHERE {region} IN ({regions})"
        cols = ", ".join([*(f"d.{c.name}" for c in cat.detail), *(f"p.{name}" for name in own)])
        return (
            f"SELECT {cols} FROM {event.table} AS d JOIN {parent_table} AS p ON d.{entity} = p.{key} "
            f"WHERE d.{area} IN ({places}) AND p.{region} IN ({regions})"
        )

    def table(self, name: object) -> _Table:
        _need(isinstance(name, str), "a source is a name")
        assert isinstance(name, str)
        if name in self.tables:
            self.reads[name] = self.reads.get(name, 0) + 1
            return self.tables[name]
        _need(
            name in self.cat.sources(),
            f"unknown source {name}: a source is rows, parents, places, regions or a step written "
            "before this one",
        )
        self.used.add(name)
        self.features.sources.add(name)
        cat = self.cat
        listed = name in (PLACES, REGIONS)
        own = {c.name for c in cat.parent if c.role != "key"} if name == ROWS else set()
        columns = {
            c.name: _Col(c.name, c.kind, listed=listed, record=c.name in own)
            for c in cat.columns(name).values()
        }
        text = {
            ROWS: f"the {cat.item} rows",
            PARENTS: f"the {cat.entity} records, each once, also one without any {cat.item}",
            PLACES: f"the listed {cat.role('area').name} values, each once, also one without any row",
            REGIONS: "the listed regions, each once, also one without any row",
        }[name]
        self.tables_sql[name] = f"src_{name}"
        over = {PLACES: "place", REGIONS: "region", PARENTS: "entity"}.get(name)
        return _Table(
            f"src_{name}",
            columns,
            cat.key(name),
            None if name == ROWS else name,
            None,
            text,
            groups=("every", over) if over else None,
        )

    # --- one step -----------------------------------------------------------------------------
    def step(self, step: object) -> str:
        _need(isinstance(step, dict), "a step is an object")
        assert isinstance(step, dict)
        _need({"name", "from"} <= set(step) <= {"name", "from", "do"}, "unknown key in a step")
        name = step["name"]
        bad = "a step name is lower-case letters, digits and single underscores, at most 48"
        _need(isinstance(name, str) and _NAME.fullmatch(name) is not None, bad)
        _need("__" not in name, bad)
        _need(name not in self.tables and name not in self.cat.sources(), "a step name is used twice")
        _need(name not in self.physical, "a step is named like a column")
        if isinstance(step["from"], dict) and set(step["from"]) == {"years"}:
            source = self._years(step["from"]["years"], name)
        elif isinstance(step["from"], dict):
            source = self._pairs(step["from"], name)
        else:
            source = self.table(step["from"])
        self.current = name
        self.source = step["from"] if isinstance(step["from"], str) else ""
        ops = step.get("do", [])
        _need(isinstance(ops, list) and len(ops) <= MAX_OPS, "the operations of a step are a list")
        state = _State(
            source.sql,
            dict(source.columns),
            source.key,
            source.unit,
            source.grouped,
            source.partial,
            source.whole,
            source.single,
            source.groups,
            source.cut,
        )
        parts = [f"Step {name}: take {source.text}"]
        for layer, op in enumerate(ops, 1):
            self.layer = layer
            _need(isinstance(op, dict) and bool(op), "an operation is an object")
            assert isinstance(op, dict)
            keys = set(op)
            _need(
                not {"name", "from"} <= keys,
                'a step stands inside another: "steps" is a flat list, and a later step reads an '
                'earlier one by its name in "from"',
            )
            sql: str
            if keys == {"filter"}:
                cond = self.cond(op["filter"], self._scope(state))
                sql = f"SELECT {_listed(state.columns)} FROM {state.sql} AS t WHERE {cond.sql}"
                parts.append(f"keep only the rows where {cond.text}")
                self._kept(op["filter"], state)
            elif keys == {"join"}:
                sql = self._join(op["join"], state, parts)
            elif "group" in keys and keys <= {"group", "agg"}:
                sql = self._group(op, state, parts, f"s_{name}__{layer}a")
            elif keys == {"window"}:
                raw = op["window"]
                _need(isinstance(raw, dict) and 0 < len(raw) <= 6, "windows are an object")
                added: dict[str, Term] = {}
                gaps: set[str] = set()
                pers: dict[str, tuple[str, str]] = {}
                numbered: dict[str, tuple[str, ...]] = {}
                sides: dict[str, tuple[str, str]] = {}
                part = 0
                for win_name, node in raw.items():
                    if _strings(node) & set(added):
                        # A window that reads an earlier one of this operation stands a layer later.
                        part += 1
                        self.ctes.append(
                            (f"s_{name}__{layer}w{part}", self._added(state, added, parts, gaps, pers))
                        )
                        state.sql = f"s_{name}__{layer}w{part}"
                        added, gaps, pers = {}, set(), {}
                    self._new_name(win_name, state.columns, added)
                    scope = self._scope(state)
                    self.ranked = []
                    added[win_name] = self.window(node, scope, state.key)
                    if self.ranked:
                        self.pending[(name, win_name)] = self.ranked
                    if isinstance(node, dict) and node.get("fn") == "row_number" and node.get("per"):
                        numbered[win_name] = tuple(node["per"])
                    side = _side(node)
                    if side is not None:
                        sides[win_name] = side
                    if self._gap_window(node, scope):
                        gaps.add(win_name)
                    per = self._window_per(node, scope, state)
                    if per is not None:
                        pers[win_name] = per
                sql = self._added(state, added, parts, gaps, pers)
                state.columns = {
                    n: replace(c, numbered=numbered.get(n, c.numbered), origin=sides.get(n, c.origin))
                    for n, c in state.columns.items()
                }
            elif keys == {"calc"}:
                raw = op["calc"]
                _need(isinstance(raw, dict) and 0 < len(raw) <= 12, "calculated columns are an object")
                scope = self._scope(state)
                added = {}
                tallies: set[str] = set()
                yearly: set[str] = set()
                for calc_name, node in raw.items():
                    self._new_name(calc_name, state.columns, added)
                    term = self.expr(node, scope)
                    _need(
                        term.kind != BOOL,
                        'a calculated column is a value, not a condition: write ["if", COND, 1, 0], or '
                        "the condition where it is used",
                    )
                    added[calc_name] = term
                    if isinstance(node, list) and node[:1] == ["year"]:
                        yearly.add(calc_name)
                    scope.inline[calc_name] = Term(f"({term.sql})", term.kind, calc_name)
                    if self._gap(node, scope):
                        scope.gaps.add(calc_name)
                    per = self._calc_per(node, scope, state)
                    if per is not None:
                        scope.pers[calc_name] = per
                    if self._never_negative(node, scope):
                        tallies.add(calc_name)
                sql = self._added(state, added, parts, scope.gaps, scope.pers, tallies)
                for n in yearly:
                    state.columns[n] = replace(state.columns[n], yearly=True)
            elif keys == {"top"}:
                sql = self._top(op["top"], state, parts)
                state.cut = True
            else:
                raise PlanError("an unknown operation in a step")
            state.sql = f"s_{name}__{layer}"
            self.ctes.append((state.sql, sql))
        final = f"s_{name}"
        self.tables_sql[name] = final
        if not ops or "top" not in ops[-1]:
            # The first group of an order stands for the largest value only where the step ends there.
            self.firsts = [f for f in self.firsts if f[1] != name]
        self.ctes.append((final, f"SELECT {_listed(state.columns)} FROM {state.sql} AS t"))
        kinds = {key for op in ops for key in op}
        narrowed = self.remains_wording and bool(kinds & {"filter", "top"})
        said = f"the rows of step {name}"
        if narrowed:
            # "The rows of step s" reads as every row the step took: a step that filters or picks
            # says which of them a later step or the answer reads.
            said = f"the rows that remain at the end of step {name}"
            said += ", after its last filter" if "filter" in kinds else ""
        self.tables[name] = _Table(
            final,
            state.columns,
            state.key,
            state.unit,
            state.grouped,
            said,
            state.partial,
            state.whole,
            state.single,
            narrowed,
            state.groups,
            state.cut,
        )
        return "; then ".join(parts) + "."

    def _years(self, span: object, name: str) -> _Table:
        """One row per year of a written range, both ends included, also a year without any row."""
        _need(
            isinstance(span, list)
            and len(span) == 2
            and all(type(y) is int and 1900 <= y <= 2200 for y in span)
            and 0 <= span[1] - span[0] <= 100,
            _BAD_YEARS,
        )
        assert isinstance(span, list)
        low, high = span
        self.features.numbers += [low, high]
        table = f"s_{name}__years"
        self.ctes.append((table, " UNION ALL ".join(f"SELECT {y} AS c_year" for y in range(low, high + 1))))
        self.features.ops.add("years")
        text = f"the years from {low} to {high}, both included, each once, also one without any row"
        return _Table(table, {"year": _Col("c_year", INT)}, ("year",), None, None, text)

    def _pairs(self, spec: dict, name: str) -> _Table:
        """Every pair of two different rows of an earlier step, each pair once: the columns of
        the row first in the order of the step's key end in _a, those of the other in _b."""
        _need(
            set(spec) == {"pairs"} and isinstance(spec["pairs"], str) and spec["pairs"] in self.tables,
            'a source is a name, or {"pairs": S} for every pair of two different rows of the earlier step S',
        )
        other = self.tables[spec["pairs"]]
        self.reads[spec["pairs"]] = self.reads.get(spec["pairs"], 0) + 1
        _need(bool(other.key), "pairs need a step whose rows are told apart by their columns")
        columns: dict[str, _Col] = {}
        select = []
        for side in ("a", "b"):
            for c, col in other.columns.items():
                paired = f"{c}_{side}"
                _need(
                    _NAME.fullmatch(paired) is not None and paired not in self.physical,
                    f"the name {paired} is too long",
                )
                columns[paired] = replace(col, sql=f"c_{paired}", listed=False, record=False, numbered=())
                select.append(f"{side}.{col.sql} AS c_{paired}")
        before = []
        for at, k in enumerate(other.key):
            same = [f"a.{other.columns[e].sql} = b.{other.columns[e].sql}" for e in other.key[:at]]
            before.append(
                "(" + " AND ".join([*same, f"a.{other.columns[k].sql} < b.{other.columns[k].sql}"]) + ")"
            )
        sql = (
            f"SELECT {', '.join(select)} FROM {other.sql} AS a JOIN {other.sql} AS b ON {' OR '.join(before)}"
        )
        table = f"s_{name}__pairs"
        self.ctes.append((table, sql))
        self.features.ops.add("pairs")
        # Which groups take part decides which pairs there are.
        shapes: dict[str, set[str]] = {}
        for per in (other.groups, *(col.per for col in other.columns.values())):
            for kind, shape in _split(per):
                if shape != "all":
                    shapes.setdefault(kind, set()).add(shape)
        for kind, found in shapes.items():
            shape = found.pop() if len(found) == 1 else "mixed"
            self.features.spread.append(
                (shape, kind, f"the pairs of step {spec['pairs']} are pairs of {kind} values")
            )
        key = (*(f"{k}_a" for k in other.key), *(f"{k}_b" for k in other.key))
        text = (
            f"every pair of two different rows of step {spec['pairs']}, each pair once: the columns of the "
            f"row first in the order of {', '.join(other.key)} end in _a, those of the other row in _b"
        )
        return _Table(table, columns, key, None, None, text, groups=other.groups, cut=other.cut)

    def _scope(self, state: _State) -> _Scope:
        return _Scope(
            state.columns, "t", state.unit, partial=state.partial, grouped=state.grouped, groups=state.groups
        )

    def _added(
        self,
        state: _State,
        added: dict[str, Term],
        parts: list[str],
        gaps: set[str] | None = None,
        pers: dict[str, tuple[str, str]] | None = None,
        tallies: set[str] | None = None,
    ) -> str:
        select = [_listed(state.columns), *(f"{t.sql} AS c_{n}" for n, t in added.items())]
        sql = f"SELECT {', '.join(select)} FROM {state.sql} AS t"
        new = {
            n: _Col(f"c_{n}", t.kind, n in (gaps or ()), per=(pers or {}).get(n), floor=n in (tallies or ()))
            for n, t in added.items()
        }
        state.columns = dict(state.columns, **new)
        parts.append("add " + "; ".join(f"{n} = {t.text}" for n, t in added.items()))
        return sql

    def _join(self, join: object, state: _State, parts: list[str]) -> str:
        _need(isinstance(join, dict) and set(join) == {"step", "on"}, "a join names a step and columns")
        assert isinstance(join, dict)
        other = self.tables.get(join["step"]) if isinstance(join["step"], str) else None
        _need(other is not None and other.grouped is not None, "a join needs an earlier grouped step")
        self.reads[join["step"]] = self.reads.get(join["step"], 0) + 1
        assert other is not None and other.grouped is not None
        on = join["on"]
        _need(
            isinstance(on, list) and bool(on) and all(isinstance(c, str) for c in on),
            'a join names the group columns of its step in "on", at least one; a value of a one-row '
            'step is ["from", step, ["max", column]]',
        )
        _need(sorted(on) == sorted(other.grouped), "a join is on the group columns of its step")
        tests = []
        columns = state.columns
        joined: dict[str, _Col] = {}
        for c in on:
            _need(c in columns and columns[c].kind == other.columns[c].kind, f"no join column {c}")
            tests.append(f"t.{columns[c].sql} = j.{other.columns[c].sql}")
        for c, col in other.columns.items():
            if c not in on:
                _need(c not in columns, f"a joined column is named like another: {c}")
                held = dict(_split(state.groups))
                # A value of the groups that have a matching row read onto every listed one, or
                # the other way round: undefined for some groups, defined for others.
                pairs = [(k, "mixed" if k in held and held[k] != v else v) for k, v in _split(col.per)]
                joined[c] = replace(col, per=_pack(pairs) if pairs else None)
        select = [_listed(columns), *(f"j.{c.sql} AS {c.sql}" for c in joined.values())]
        state.columns = dict(columns, **joined)
        parts.append(
            f"give each row the columns {', '.join(joined) or 'none'} of the row of step {join['step']} "
            f"that has the same {', '.join(on)} (undefined where there is none)"
        )
        self.features.ops.add("join")
        if all(columns[c].listed for c in on):
            # A listed place or region is no column of a table, so there is no relationship to
            # name in a join: each value is read from the one row of the step that has it.
            where = " AND ".join(f"j.{other.columns[c].sql} = t.{columns[c].sql}" for c in on)
            read = [
                f"(SELECT MAX(j.{c.sql}) FROM {other.sql} AS j WHERE {where}) AS {c.sql}"
                for c in joined.values()
            ]
            return f"SELECT {', '.join([_listed(columns), *read])} FROM {state.sql} AS t"
        return (
            f"SELECT {', '.join(select)} FROM {state.sql} AS t LEFT JOIN {other.sql} AS j ON "
            + " AND ".join(tests)
        )

    def _group(self, op: dict, state: _State, parts: list[str], before: str) -> str:
        group = op["group"]
        _need(isinstance(group, list) and all(isinstance(c, str) for c in group), "group columns")
        _need(len(set(group)) == len(group) <= 6, "group columns")
        columns = state.columns
        for c in group:
            _need(c in columns, f"no group column {c}")
            _need(columns[c].kind not in (REAL, BOOL), "a group column is not a decimal or true or false")
        self.features.columns.update(group)
        raw = op.get("agg", {})
        _need(isinstance(raw, dict) and len(raw) <= 12, "aggregates are an object")
        _need(bool(group) or bool(raw), "a group has a column or an aggregate")
        # A first or last value needs a row number inside each group before the rows are grouped.
        ranks: list[str] = []
        partition = [f"t.{columns[c].sql}" for c in group]
        # An aggregate inside a group that keeps the listed column, or the entity, is taken per
        # place or per entity: nothing is left out of it and nothing is counted twice.
        kinds = tuple(k for k in (self._kind(c, columns[c]) for c in group) if k is not None)
        scope = _Scope(
            columns,
            "t",
            state.unit,
            partial=None if group else state.partial,
            grouped=None if self.cat.role("entity").name in group else state.grouped,
            groups=state.groups,
            within=kinds,
            single=bool(group) and set(state.key) <= set(group),
        )
        bases = self._takings(kinds, state)
        aggs: dict[str, Term] = {}
        handed: set[str] = set()
        pers: dict[str, tuple[str, str] | None] = {}
        tallies: set[str] = set()
        positives: set[str] = set()
        origins: dict[str, tuple[str, str]] = {}
        grouped = {c: columns[c] for c in group}
        for agg_name, node in raw.items():
            self._new_name(agg_name, grouped, aggs)
            inside = tuple(c for c in state.key if c not in group)
            aggs[agg_name] = self.agg(node, scope, inside, partition, ranks)
            if self._gap_agg(node, scope):
                handed.add(agg_name)
            pers[agg_name] = _shape(bases, _conditioned(node), kinds)
            if isinstance(node, list) and node[:1] in (["count"], ["distinct"]):
                tallies.add(agg_name)
            elif (
                isinstance(node, list) and node[:1] in (["sum"], ["avg"], ["min"], ["max"]) and len(node) >= 2
            ):
                if self._never_negative(node[1], scope):
                    tallies.add(agg_name)
            if node == ["count"] or (isinstance(node, list) and node[:1] == ["distinct"] and len(node) == 2):
                positives.add(agg_name)
            if isinstance(node, list) and node[:1] in (["min"], ["max"]):
                origins[agg_name] = (node[0], json.dumps(node[1:], sort_keys=True))
        current = state.sql
        if ranks:
            self.ctes.append((before, f"SELECT {', '.join([_listed(columns), *ranks])} FROM {current} AS t"))
            current = before
        out = {c: replace(columns[c], record=False) for c in group}
        select = [f"t.{columns[c].sql}" for c in group]
        for agg_name, term in aggs.items():
            out[agg_name] = _Col(
                f"c_{agg_name}",
                term.kind,
                agg_name in handed,
                per=pers[agg_name],
                floor=agg_name in tallies,
                origin=origins.get(agg_name),
                positive=agg_name in positives,
            )
            select.append(f"{term.sql} AS c_{agg_name}")
        sql = f"SELECT {', '.join(select) or '1 AS one_row'} FROM {current} AS t"
        if group:
            sql += " GROUP BY " + ", ".join(f"t.{columns[c].sql}" for c in group)
        if not select:
            out = {"one_row": _Col("one_row", INT)}
        listed = bool(group) and all(columns[c].kind in (PLACE, REGION) for c in group)
        full = state.whole or state.unit in (PLACES, REGIONS)
        state.whole = listed and full
        state.partial = None
        if listed and not full:
            self.partials += 1
            state.partial = f"{', '.join(group)} #{self.partials}"
        state.columns = out
        state.key = tuple(group)
        state.unit = None
        state.grouped = tuple(group)
        state.groups = _pack(list(zip(kinds, bases, strict=True)))
        made = f"make one row per {', '.join(group)}" if group else "make exactly one row in all"
        if self.part_wording and state.partial is not None:
            named = ", ".join(group)
            made += (
                f" that occurs among these rows: only a {named} with at least one of these rows takes "
                f"part, and one without any has no row at all (it does not take part as 0)"
            )
        parts.append(made + "".join(f"; {n} = {t.text}" for n, t in aggs.items()))
        self.features.ops.add("group")
        return sql

    def _top(self, top: object, state: _State, parts: list[str]) -> str:
        _need(isinstance(top, dict) and {"order"} <= set(top) <= {"order", "n", "skip"}, "a bad top")
        assert isinstance(top, dict)
        if any(state.columns[k].yearly for k in state.key if k in state.columns):
            # A pick among the years that occur among the rows: a year without any takes no part.
            self.features.ops.add("pick:year")
        n, skip = top.get("n", 1), top.get("skip", 0)
        _need(type(n) is int and 1 <= n <= 1000 and type(skip) is int and 0 <= skip <= 1000, "a bad top")
        columns = state.columns
        scope = self._scope(state)
        order_sql, order_text = self.order(top["order"], scope, state.key)
        self._fewest(top["order"], scope)
        before = len(self.features.picks)
        self._pick(scope, _ordered(top["order"]), f"a pick of the first rows in the order {order_text}")
        lead = top["order"][0]
        if n == 1 and not skip and len(self.features.picks) > before and lead[1] == "desc":
            col = columns.get(lead[0])
            if col is not None and col.floor:
                self.firsts += [(at, self.current, lead[0]) for at in range(before, len(self.features.picks))]
        number = f"ROW_NUMBER() OVER (ORDER BY {order_sql}) AS rn_top"
        ranked = f"SELECT {_listed(columns)}, {number} FROM {state.sql} AS t"
        which = f"the first {n} row{'s' if n > 1 else ''}" if not skip else f"rows {skip + 1} to {skip + n}"
        parts.append(f"keep only {which} in the order {order_text}")
        self.features.ops.add("top")
        state.single = state.single or n == 1
        if skip:
            self.features.numbers.append(skip + 1)
        if n > 1:
            self.features.numbers.append(n)
        kept = f"t.rn_top > {skip} AND t.rn_top <= {skip + n}"
        return f"SELECT {_listed(columns)} FROM ({ranked}) AS t WHERE {kept}"

    def _fewest(self, order: object, scope: _Scope) -> None:
        """Notes a pick of the smallest among the listed places or regions that occur."""
        if not scope.partial or not isinstance(order, list) or not order:
            return
        lead = order[0]
        if isinstance(lead, list) and len(lead) == 2 and lead[1] == "asc":
            if lead[0] not in (scope.grouped or ()):
                self._left_out(scope, f"a pick of the smallest {lead[0]}")

    def _left_out(self, scope: _Scope, what: str) -> None:
        assert scope.partial is not None
        listed = scope.partial.split(" #")[0]
        self.sensitive.append(
            (
                scope.partial,
                f"{what} is taken over the {listed} values that have a row: one with none is left out",
            )
        )

    # --- which groups take part in a pick ------------------------------------------------------
    def _kind(self, name: str, col: _Col) -> str | None:
        """The kind of group a column names: a place, a region, the thing the rows belong to."""
        if col.kind == PLACE:
            return "place"
        if col.kind == REGION:
            return "region"
        return "entity" if name == self.cat.role("entity").name else None

    def _takings(self, kinds: tuple[str, ...], state: _State) -> list[str]:
        """Which groups of each kind a group over `kinds` holds: "matched" (those with a row
        here), "every" (every listed one), "mixed", or "all" where the two are the same groups:
        the things the rows of a release without parent records belong to, over rows that nothing
        removed."""
        held = dict(_split(state.groups))
        shapes = []
        for kind in kinds:
            if kind in held:
                shapes.append(held[kind])
            elif kind in ("place", "region") or self.cat.related or state.cut:
                shapes.append("matched")
            else:
                shapes.append("all")
        return shapes

    def _per(self, name: str, scope: _Scope) -> tuple[str, str] | None:
        if name in scope.pers:
            return scope.pers[name]
        col = scope.columns.get(name)
        return col.per if col is not None and name not in scope.inline else None

    def _pick(
        self, scope: _Scope, names: list[str], what: str, rows: bool = True, first: bool = False
    ) -> list[int]:
        """Notes an order or a largest or smallest value over groups, one pick per kind of group
        it is taken over, and gives the places in `Features.picks` of those taken over groups
        inside each group of `scope.within`. `rows` says that the rows themselves are ordered, so
        that a pick over groups by their name alone reads which groups have a row; a largest or
        smallest value reads only its values. `first` says that the pick is the first in the
        descending order of a count of rows, inside each group of `scope.within`: a group without
        a matching row counts 0 there and never comes first, so only which groups of
        `scope.within` take part is a pick."""
        if scope.single:
            return []
        found = [_split(per) for per in (self._per(n, scope) for n in names) if per]
        groups = _split(scope.groups)
        if rows and groups and (any(shape != "every" for _, shape in groups) or found):
            found.append(groups)
        inner: dict[str, set[str]] = {}
        outer: dict[str, set[str]] = {}
        for pairs in found:
            for kind, shape in pairs:
                if shape != "all":
                    (outer if kind in scope.within else inner).setdefault(kind, set()).add(shape)
        if not inner:
            return []
        added: list[int] = []
        for kind, shapes in [*([] if first else inner.items()), *outer.items()]:
            if kind not in outer:
                added.append(len(self.features.picks))
            shape = shapes.pop() if len(shapes) == 1 else "mixed"
            noun = {
                "place": self.cat.role("area").name,
                "region": self.cat.role("region").name if self.cat.related else "region",
                "entity": self.cat.entity,
            }[kind]
            taken = {
                "matched": f"over the {noun} values that have a matching row; one without any takes no part",
                "every": f"over every listed {noun}, each once; one without a matching row takes part",
                "mixed": f"over {noun} values of which some take part without a matching row and some do not",
            }[shape]
            self.features.picks.append((shape, kind, f"{what} is taken {taken}"))
        return added

    def _spread(self, fn: str, node: list, scope: _Scope) -> None:
        """Notes an average or a count across groups whose groups depend on the reading: a group
        without a matching record changes it, as 0 or as one more group."""
        found: dict[str, set[str]] = {}
        cond = node[1] if fn == "count" and len(node) == 2 else None
        # A count that 0 passes counts a group without a matching record in one reading only.
        counts_zero = (
            cond is not None
            and not _not_at_zero(cond)
            and any(self._per(name, scope) for name in _strings(cond))
        )
        # Every listed place, region or parent record as it stands is no choice of groups, unless
        # the step carries a value per each listed place or region and the aggregate is their
        # average or the number of all of them: then that number is the divisor of an average
        # across groups. A count of those that meet a condition is no such divisor.
        valued = {kind for col in scope.columns.values() for kind, _ in _split(col.per) if kind != "entity"}
        for kind, shape in _split(scope.groups):
            if shape == "all" or kind in scope.within:
                continue
            if shape == "every" and not (kind in valued and (fn == "avg" or cond is None)):
                continue
            if fn == "avg" or shape in ("mixed", "every") or counts_zero:
                found.setdefault(kind, set()).add(shape)
        if fn == "avg" and len(node) >= 2:
            for name in sorted(_strings(node[1])):
                for kind, shape in _split(self._per(name, scope)):
                    if shape != "all" and kind not in scope.within:
                        found.setdefault(kind, set()).add(shape)
        for kind, shapes in found.items():
            shape = shapes.pop() if len(shapes) == 1 else "mixed"
            noun = {
                "place": self.cat.role("area").name,
                "region": self.cat.role("region").name if self.cat.related else "region",
                "entity": self.cat.entity,
            }[kind]
            taken = {
                "matched": f"over the {noun} values that have a matching row; one without any takes no part",
                "every": f"over every listed {noun}, each once; one without a matching row takes part",
                "mixed": f"over {noun} values of which some take part without a matching row and some do not",
            }[shape]
            word = {"avg": "an average", "count": "a count", "distinct": "a count"}[fn]
            self.features.spread.append((shape, kind, f"{word} across groups is taken {taken}"))

    def _value_answer(self, answer: object, empty: int) -> None:
        """Takes back the picks whose figure is the same in both readings: the largest value over
        groups of a value never below 0, as the answer itself with 0 when it is undefined, read as
        the largest of the groups or as the value of the first group in its descending order. A
        group without a matching record counts 0 or nothing there, so it changes the largest only
        where no group has a matching record, and the answer is 0 then in both readings."""
        if empty != 0:
            return
        if isinstance(answer, list) and len(answer) == 3 and answer[0] == "coalesce" and answer[2] == 0:
            answer = answer[1]
        if not isinstance(answer, list) or len(answer) != 3 or answer[0] != "from":
            return
        _, source, agg = answer
        if not isinstance(agg, list) or len(agg) != 2 or agg[0] not in ("max", "sum"):
            return
        self.dropped |= {at for at, step, column in self.largest if step == source and agg == ["max", column]}
        if isinstance(source, str) and self.reads.get(source) == 1:
            self.dropped |= {at for at, step, column in self.firsts if step == source and agg[1] == column}

    def _backward(self, ends: list, scope: _Scope) -> bool:
        """Whether the first of two days is that of the row after the second, or the second that
        of the row before the first, in the order of that day: the later day comes first."""
        if not all(isinstance(e, str) for e in ends):
            return False
        first, last = (scope.columns.get(e) for e in ends)
        return (first is not None and first.origin == ("after", ends[1])) or (
            last is not None and last.origin == ("before", ends[0])
        )

    def _never_negative(self, node: object, scope: _Scope) -> bool:
        """Whether an expression is never below 0: a count, the days from the earliest to the
        latest of one value, and what keeps such values at 0 or above."""
        if type(node) is int:
            return node >= 0
        if isinstance(node, str):
            col = scope.columns.get(node)
            return col is not None and col.floor and node not in scope.inline
        if not isinstance(node, list) or not node or not isinstance(node[0], str):
            return False
        op, args = node[0], node[1:]
        if _counting(node) or op in ("abs", "calendar_days", "months"):
            return True
        if op == "days" and len(args) == 3:
            if args[2] == "both":
                return True
            first, last = (scope.columns.get(a) if isinstance(a, str) else None for a in args[:2])
            if args[2] == "gap" and isinstance(args[0], str) and isinstance(args[1], str):
                # The value of the row before in the order of a day, to that day; or that day to
                # the value of the row after it.
                if first is not None and first.origin == ("before", args[1]):
                    return True
                if last is not None and last.origin == ("after", args[0]):
                    return True
            return (
                args[2] == "gap"
                and first is not None
                and last is not None
                and first.origin is not None
                and last.origin is not None
                and first.origin[0] == "min"
                and last.origin[0] == "max"
                and first.origin[1] == last.origin[1]
            )
        if op == "greatest" and len(args) == 2:
            return any(self._never_negative(a, scope) for a in args)
        if op in ("div", "percent") and len(args) == 3:
            return all(self._never_negative(a, scope) for a in args[:2])
        if op == "round" and len(args) == 2:
            return self._never_negative(args[0], scope)
        if op in ("from", "rows", "parents") and args:
            agg = args[-1]
            if not isinstance(agg, list) or not agg:
                return False
            if agg[0] in ("count", "distinct"):
                return True
            source = args[0] if op == "from" else op
            table = self.tables.get(source) if isinstance(source, str) else None
            inner = _Scope(table.columns if table is not None else {}, "x")
            return (
                agg[0] in ("sum", "avg", "min", "max")
                and len(agg) >= 2
                and self._never_negative(agg[1], inner)
            )
        if op in ("add", "mul", "coalesce", "least") and len(args) == 2:
            return all(self._never_negative(a, scope) for a in args)
        if op == "if" and len(args) == 3:
            return all(self._never_negative(a, scope) for a in args[1:])
        return False

    def _counted_first(self, order: object, scope: _Scope) -> bool:
        """Whether an order puts first the group with the most rows: its lead is a count of the
        rows of each group, descending."""
        lead = order[0] if isinstance(order, list) and order else None
        if not (isinstance(lead, list) and len(lead) == 2 and lead[1] == "desc" and isinstance(lead[0], str)):
            return False
        col = scope.columns.get(lead[0])
        return col is not None and col.positive and lead[0] not in scope.inline

    def _kept(self, node: object, state: _State) -> None:
        """A filter: groups kept by a test on their records are those with a matching record;
        the first position per group keeps one row of each."""
        state.cut = True
        scope = self._scope(state)
        for column in _first_positions(node):
            self.dropped |= set(self.pending.pop((self.current, column), []))
            if self.layer == 1 and (self.source, column) in self.pending:
                # Taken back at the end where this is the only step that reads the positions.
                self.confirmed.add((self.source, column))
            col = state.columns.get(column)
            if col is not None and col.numbered:
                # One row per combination of the "per" columns of the position remains.
                state.key = col.numbered
                state.grouped = col.numbered
        overs = {kind for per in (self._per(n, scope) for n in _strings(node)) for kind, _ in _split(per)}
        unit = {PLACES: "place", REGIONS: "region", PARENTS: "entity"}.get(state.unit or "")
        if unit and _records(node):
            overs.add(unit)
        # A test that a value per group is not 0 leaves a group without a matching record out in
        # both readings: the groups that remain are the same groups.
        zeroless = {kind for column in _not_at_zero(node) for kind, _ in _split(self._per(column, scope))}
        if not overs:
            return

        def kept(per: tuple[str, str] | None) -> tuple[str, str] | None:
            pairs = _split(per)
            if not pairs:
                return per
            return _pack(
                [
                    (k, "all" if k in zeroless else "matched" if k in overs and v == "every" else v)
                    for k, v in pairs
                ]
            )

        state.groups = kept(state.groups)
        state.columns = {name: replace(col, per=kept(col.per)) for name, col in state.columns.items()}

    def _calc_per(self, node: object, scope: _Scope, state: _State) -> tuple[str, str] | None:
        """The groups a calculated value is per: those of what it reads, or of the place, region
        or parent record whose records it aggregates."""
        found = [_split(per) for per in (self._per(n, scope) for n in sorted(_strings(node))) if per]
        unit = {PLACES: "place", REGIONS: "region", PARENTS: "entity"}.get(state.unit or "")
        if unit and _records(node):
            found.append([(unit, dict(_split(state.groups)).get(unit, "every"))])
        return _joined(found)

    def _window_per(self, node: object, scope: _Scope, state: _State) -> tuple[str, str] | None:
        """The groups a window value is per: a total or another aggregate within each place,
        region or entity, or the value of what it reads."""
        if not isinstance(node, dict):
            return None
        found = [
            _split(per) for per in (self._per(n, scope) for n in sorted(_strings(node.get("of")))) if per
        ]
        per = node.get("per", [])
        fn = node.get("fn")
        if isinstance(per, list) and fn in (*_FRAMED, "first", "last"):
            kinds = tuple(
                k for k in (self._kind(c, scope.columns[c]) for c in per if c in scope.columns) if k
            )
            if kinds:
                conditioned = "if" in _heads([node.get("of")])
                shaped = _shape(self._takings(kinds, state), conditioned, kinds)
                if shaped is not None:
                    found.append(_split(shaped))
        return _joined(found)

    def _gap(self, node: object, scope: _Scope) -> bool:
        """Whether an expression is a number of days taken as a gap, or hands one on."""
        if isinstance(node, str):
            if node in scope.inline:
                return node in scope.gaps
            col = scope.columns.get(node)
            return col is not None and col.gap
        if not isinstance(node, list) or not node or not isinstance(node[0], str):
            return False
        op, args = node[0], node[1:]
        if op == "days":
            return len(args) == 3 and args[2] == "gap"
        if op == "sub":
            return len(args) == 2 and all(isinstance(a, list) and a[:1] == ["daynum"] for a in args)
        if op in ("abs", "round", "coalesce", "least", "greatest"):
            return any(self._gap(a, scope) for a in args)
        if op == "if":
            return len(args) == 3 and (self._gap(args[1], scope) or self._gap(args[2], scope))
        if op == "from" and len(args) == 2:
            table = self.tables.get(args[0]) if isinstance(args[0], str) else None
            return self._gap_agg(args[1], _Scope(table.columns if table else {}, "x"))
        if op in ("rows", "parents") and len(args) == 1:
            return self._gap_agg(args[0], _Scope({}, "r"))
        return False

    def _gap_agg(self, node: object, scope: _Scope) -> bool:
        return isinstance(node, list) and len(node) >= 2 and node[0] in _CARRIED and self._gap(node[1], scope)

    def _gap_window(self, node: object, scope: _Scope) -> bool:
        return (
            isinstance(node, dict)
            and node.get("fn") in ("lag", "lead", "first", "last", "min", "max", "sum", "avg")
            and self._gap(node.get("of"), scope)
        )

    def _new_name(self, name: object, columns: dict[str, _Col], added: dict[str, Term]) -> None:
        _need(isinstance(name, str) and _NAME.fullmatch(name) is not None, "a bad column name")
        assert isinstance(name, str)
        _need(
            name not in columns and name not in added,
            f"the name {name} is used twice: give the new column a name of its own",
        )
        _need(name not in self.cat.sources(), f"the name {name} is taken by a source")
        _need(f"c_{name}" not in self.physical, f"the name {name} is taken")

    # --- orders, windows, aggregates ----------------------------------------------------------
    def order(self, node: object, scope: _Scope, key: tuple[str, ...]) -> tuple[str, str]:
        _need(
            isinstance(node, list) and 0 < len(node) <= 6,
            'an order is a list of [column, "asc" or "desc"], at least one; a value of a one-row step '
            'is ["from", step, ["max", column]]',
        )
        assert isinstance(node, list)
        sql, text, named = [], [], set()
        for item in node:
            _need(isinstance(item, list) and len(item) == 2 and item[1] in ("asc", "desc"), "a bad order")
            _need(isinstance(item[0], str) and item[0] in scope.columns, "an order names a column")
            col = scope.columns[item[0]]
            _need(col.kind != BOOL, "an order is not on true or false")
            named.add(item[0])
            sql.append(f"{scope.alias}.{col.sql} {item[1].upper()} NULLS LAST")
            text.append(f"{item[0]} {'ascending' if item[1] == 'asc' else 'descending'}")
        _need(set(key) <= named, "the order does not decide between two rows: name " + ", ".join(key))
        return ", ".join(sql), ", then ".join(text)

    def window(self, node: object, scope: _Scope, key: tuple[str, ...]) -> Term:
        _need(isinstance(node, dict) and "fn" in node, _BAD_WINDOW)
        assert isinstance(node, dict)
        extra = sorted(str(k)[:20] for k in node if k not in _WINDOW_KEYS)
        _need(not extra, f"{_BAD_WINDOW} (found: {', '.join(extra[:4])})")
        fn = node["fn"]
        _need(
            fn in _WINDOWS,
            "an unknown window function: F is lag, lead, first, last, row_number, rank, dense_rank, sum, "
            "count, min, max or avg",
        )
        _need("offset" not in node or fn in ("lag", "lead"), 'only lag and lead take "offset"')
        _need(
            "frame" not in node or (fn in _FRAMED and "order" in node),
            '"frame" stands with sum, count, min, max or avg and an "order"',
        )
        per = node.get("per", [])
        _need(isinstance(per, list) and all(isinstance(c, str) and c in scope.columns for c in per), "per")
        inside = replace(
            scope,
            within=tuple(k for k in (self._kind(c, scope.columns[c]) for c in per) if k is not None),
            single=bool(per) and set(key) <= set(per),
        )
        if "order" in node and isinstance(node["order"], list):
            ranked = fn in ("row_number", "rank", "dense_rank")
            first = ranked and bool(inside.within) and self._counted_first(node["order"], scope)
            added = self._pick(
                inside, [*_ordered(node["order"]), *_strings(node.get("of"))], f"a {fn} in an order"
            )
            if first:
                # The first position by a count of rows is the same in both readings; any other
                # position is not, so the pick stands unless the step keeps the first only.
                self.ranked = added
        elif fn in ("min", "max"):
            self._pick(inside, sorted(_strings(node.get("of"))), f"the {fn} of a window", rows=False)
        over = []
        if per:
            over.append("PARTITION BY " + ", ".join(f"{scope.alias}.{scope.columns[c].sql}" for c in per))
        where = f"within the same {', '.join(per)}" if per else "over all rows"
        self.features.ops.add("window:" + fn)
        if fn in _FRAMED:
            if "order" in node:
                rest = tuple(c for c in key if c not in per)
                order_sql, order_text = self.order(node["order"], scope, rest)
                frame = node.get("frame")
                among = "" if not per else " " + where
                if frame is None:
                    rows = "UNBOUNDED PRECEDING AND CURRENT ROW"
                    where = f"over the rows{among} from the first up to this one in the order {order_text}"
                elif frame == "before":
                    rows = "UNBOUNDED PRECEDING AND 1 PRECEDING"
                    where = (
                        f"over the rows{among} before this one in the order {order_text}, without this one"
                    )
                else:
                    _need(
                        type(frame) is int and 1 <= frame <= 1000,
                        'a frame is "before" or a number of rows from 1 to 1000',
                    )
                    rows = f"{frame - 1} PRECEDING AND CURRENT ROW"
                    self.features.numbers.append(frame)
                    where = (
                        f"over this row and the {frame - 1} rows before it{among} in the order {order_text} "
                        "(fewer at the start)"
                    )
                over.append(f"ORDER BY {order_sql} ROWS BETWEEN {rows}")
            if fn == "count":
                _need(
                    "of" not in node,
                    'count has no "of": a count of the matching rows is {"fn": "sum", "of": ["if", COND, 1, '
                    "0], ...}",
                )
                return Term(f"COUNT(*) OVER ({' '.join(over)})", INT, f"the number of rows {where}")
            of = self.expr(node.get("of"), scope)
            _need(_numeric(of.kind) or (fn in ("min", "max") and of.kind == DATE), "a bad window argument")
            if fn == "avg":
                return Term(
                    f"AVG(CAST({of.sql} AS DOUBLE)) OVER ({' '.join(over)})",
                    REAL,
                    f"the average of {of.text} {where} (undefined on no row)",
                )
            word = {"sum": "the sum", "min": "the smallest", "max": "the largest"}[fn]
            return Term(
                f"{fn.upper()}({of.sql}) OVER ({' '.join(over)})", of.kind, f"{word} of {of.text} {where}"
            )
        _need("order" in node, "this window needs an order")
        total = fn in ("lag", "lead", "first", "last", "row_number")
        rest = tuple(c for c in key if c not in per)
        order_sql, order_text = self.order(node["order"], scope, rest if total else ())
        if not total:
            named = {item[0] for item in node["order"]}
            _need(
                not rest or not set(rest) <= named,
                "a rank orders by the ranked value only: an order that names the columns that identify a "
                "row never gives two rows the same rank; a position with a tie rule is row_number",
            )
        over.append("ORDER BY " + order_sql)
        if fn in ("first", "last"):
            _need(
                per,
                f'a {fn} value in a window is within a group: name the group in "per"; one value over '
                f'all rows of a step is ["from", step, ["{fn}", EXPR, ORDER]]',
            )
            of = self.expr(node.get("of"), scope)
            _need(of.kind != BOOL, "a bad window argument")
            over.append("ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING")
            return Term(
                f"{fn.upper()}_VALUE({of.sql}) OVER ({' '.join(over)})",
                of.kind,
                f"{of.text} of the {fn} row {where} in the order {order_text}",
            )
        if fn in ("lag", "lead"):
            of = self.expr(node.get("of"), scope)
            _need(of.kind != BOOL, "a bad window argument")
            offset = node.get("offset", 1)
            _need(type(offset) is int and 1 <= offset <= 1000, "an offset is a number of rows from 1 to 1000")
            word = "previous" if fn == "lag" else "next"
            text = f"{of.text} of the {word} row {where} in the order {order_text} (undefined for the first)"
            if fn == "lead":
                text = text.replace("for the first", "for the last")
            if offset == 1:
                return Term(f"{fn.upper()}({of.sql}) OVER ({' '.join(over)})", of.kind, text)
            self.features.numbers.append(offset)
            side = "before" if fn == "lag" else "after"
            return Term(
                f"{fn.upper()}({of.sql}, {offset}) OVER ({' '.join(over)})",
                of.kind,
                f"{of.text} of the row {offset} places {side} this one {where} in the order {order_text} "
                "(undefined where there is none)",
            )
        _need("of" not in node, "a rank has no argument")
        word = {
            "row_number": "the position of the row",
            "rank": "the rank of the row (equal rows share a rank, the next rank is skipped)",
            "dense_rank": "the rank of the row (equal rows share a rank, no rank is skipped)",
        }[fn]
        return Term(
            f"{fn.upper()}() OVER ({' '.join(over)})", INT, f"{word} {where} in the order {order_text}"
        )

    def agg(
        self,
        node: object,
        scope: _Scope,
        key: tuple[str, ...],
        partition: list[str] | None = None,
        ranks: list[str] | None = None,
    ) -> Term:
        """One aggregate over the rows of `scope`. `partition` and `ranks` are given where the
        rows are grouped next; without them a first or last value is not available."""
        _need(isinstance(node, list) and bool(node) and isinstance(node[0], str), _BAD_AGG)
        assert isinstance(node, list)
        fn = node[0]
        self.features.ops.add("agg:" + fn)
        if fn in ("avg", "count", "distinct") and not scope.single:
            self._spread(fn, node, scope)
        if scope.partial and fn in ("min", "avg"):
            self._left_out(scope, "the smallest value" if fn == "min" else "an average")
        if fn == "count":
            _need(len(node) <= 2, "a bad count")
            entity, place = self.cat.role("entity").name, self.cat.role("area").name
            if scope.grouped and entity in scope.grouped and place in scope.grouped:
                self.features.pairs.append(
                    f"the plan counts rows that hold each {entity} once per {place}, so one with rows at "
                    f"two {place} values is counted twice"
                )
            if len(node) == 1:
                return Term("COUNT(*)", INT, "the number of rows")
            c = self.cond(node[1], scope)
            return Term(f"COUNT(CASE WHEN {c.sql} THEN 1 END)", INT, f"the number of rows where {c.text}")
        if fn in ("first", "last"):
            _need(
                len(node) in (3, 4) and partition is not None and ranks is not None,
                f"{fn} is not available here",
            )
            assert partition is not None and ranks is not None
            e = self.expr(node[1], scope)
            _need(e.kind != BOOL, "a bad aggregate argument")
            order = node[2]
            if fn == "last" and isinstance(order, list):
                order = [
                    [o[0], "desc" if o[1] == "asc" else "asc"] if isinstance(o, list) and len(o) == 2 else o
                    for o in order
                ]
            order_sql, order_text = self.order(order, scope, key)
            self._fewest(order, scope)
            first = bool(scope.within) and self._counted_first(order, scope)
            self._pick(scope, _ordered(order), f"the {fn} value in the order {order_text}", first=first)
            c = self.cond(node[3], scope) if len(node) == 4 else None
            test = f"CASE WHEN {c.sql} THEN 1 ELSE 0 END" if c is not None else "1"
            rank = f"rn_{len(ranks) + 1}"
            ranks.append(
                f"ROW_NUMBER() OVER (PARTITION BY {', '.join([*partition, test])} "
                f"ORDER BY {order_sql}) AS {rank}"
            )
            hit = f"t.{rank} = 1" + (f" AND {c.sql}" if c is not None else "")
            among = f" among the rows where {c.text}" if c is not None else ""
            return Term(
                f"MAX(CASE WHEN {hit} THEN {e.sql} END)",
                e.kind,
                f"{e.text} of the first row{among} in the order {order_text} (undefined when there is none)",
            )
        _need(fn in ("sum", "min", "max", "avg", "distinct") and len(node) in (2, 3), _BAD_AGG)
        e = self.expr(node[1], scope)
        if fn in ("sum", "avg"):
            for name in _values(node[1]):
                if name in scope.columns and scope.columns[name].record:
                    word = "adds up" if fn == "sum" else "averages"
                    self.features.repeated.append(
                        f"the plan {word} {name}, a value of the {self.cat.entity} record, over "
                        f"{self.cat.item} rows, so a record with several rows counts several times"
                    )
        c = self.cond(node[2], scope) if len(node) == 3 else None
        inner = f"CASE WHEN {c.sql} THEN {e.sql} END" if c is not None else e.sql
        where = f" over the rows where {c.text}" if c is not None else ""
        if fn == "sum":
            _need(_numeric(e.kind), "a sum is of a number")
            return Term(
                f"COALESCE(SUM({inner}), 0)", e.kind, f"the sum of {e.text}{where} (0 when there is none)"
            )
        if fn == "avg":
            _need(_numeric(e.kind), "an average is of a number")
            return Term(
                f"AVG(CAST({inner} AS DOUBLE))",
                REAL,
                f"the average of {e.text}{where} (undefined when there is none)",
            )
        if fn == "distinct":
            _need(e.kind != REAL and e.kind != BOOL, "a bad aggregate argument")
            return Term(f"COUNT(DISTINCT {inner})", INT, f"the number of different values of {e.text}{where}")
        _need(e.kind != BOOL, "a bad aggregate argument")
        word = "smallest" if fn == "min" else "largest"
        if e.kind == DATE:
            word = "earliest" if fn == "min" else "latest"
        before = len(self.features.picks)
        self._pick(scope, sorted(_strings(node[1])), f"the {word} {e.text}", rows=False)
        read = scope.columns.get(node[1]) if isinstance(node[1], str) else None
        if fn == "max" and len(self.features.picks) > before and read is not None and read.floor:
            self.largest += [(at, self.reading, node[1]) for at in range(before, len(self.features.picks))]
        return Term(
            f"{fn.upper()}({inner})", e.kind, f"the {word} {e.text}{where} (undefined when there is none)"
        )

    # --- expressions --------------------------------------------------------------------------
    def expr(self, node: object, scope: _Scope, want: str | None = None, quiet: bool = False) -> Term:
        self.nodes += 1
        _need(self.nodes <= MAX_NODES, "the plan is too large")
        self.depth += 1
        _need(self.depth <= MAX_DEPTH, "the plan is too deep")
        try:
            return self._expr(node, scope, want, quiet)
        finally:
            self.depth -= 1

    def _expr(self, node: object, scope: _Scope, want: str | None, quiet: bool) -> Term:
        if isinstance(node, bool):
            return Term("TRUE" if node else "FALSE", BOOL, "true" if node else "false")
        if type(node) is int:
            _need(abs(node) <= MAX_NUMBER, "a number is too large")
            if not quiet:
                self.features.numbers.append(node)
            return Term(str(node) if node >= 0 else f"({node})", INT, str(node), node)
        if isinstance(node, str):
            return self._word(node, scope, want)
        _need(
            isinstance(node, list) and bool(node) and isinstance(node[0], str),
            "an expression is a whole number, a name or a list that starts with the name of an "
            'operation, such as ["add", a, b]',
        )
        assert isinstance(node, list)
        op, args = node[0], node[1:]
        if op in ("and", "or", "not", "in", "between", "null", "exists") or op in _CMP:
            return self.cond(node, scope)
        self.features.ops.add(op)
        if op in ("add", "sub", "mul"):
            _need(len(args) == 2, f"{op} takes two")
            a, b = self.expr(args[0], scope), self.expr(args[1], scope)
            one = type(args[1]) is int and args[1] == (1 if op == "add" else -1)
            _need(not (op != "mul" and one and self._gap(args[0], scope)), _PLUS_ONE)
            _need(
                not (op == "add" and type(args[0]) is int and args[0] == 1 and self._gap(args[1], scope)),
                _PLUS_ONE,
            )
            if op != "mul" and a.kind == DATE and b.kind == INT:
                shift = b.sql if op == "add" else f"(0 - {b.sql})"
                word = "after" if op == "add" else "before"
                return Term(
                    f"DATE_ADD('day', {shift}, {a.sql})", DATE, f"the day {b.text} days {word} {a.text}"
                )
            _need(_numeric(a.kind) and _numeric(b.kind), f"{op} is of numbers")
            sign, word = {"add": ("+", "plus"), "sub": ("-", "minus"), "mul": ("*", "times")}[op]
            kind = INT if a.kind == b.kind == INT else REAL
            if a.value is not None and b.value is not None:
                # Written numbers are combined here, so the statement holds one number.
                value = {"add": a.value + b.value, "sub": a.value - b.value, "mul": a.value * b.value}[op]
                _need(abs(value) <= MAX_NUMBER, "a number is too large")
                written = str(value) if value >= 0 else f"({value})"
                return Term(written, INT, f"({a.text} {word} {b.text})", value)
            return Term(f"({a.sql} {sign} {b.sql})", kind, f"({a.text} {word} {b.text})")
        if op in ("div", "percent"):
            _need(len(args) == 3 and args[2] in _MODES, f"{op} takes two numbers and a mode")
            a, b = self.expr(args[0], scope), self.expr(args[1], scope)
            _need(_numeric(a.kind) and _numeric(b.kind), f"{op} is of numbers")
            times = " * 100" if op == "percent" else ""
            raw = f"(CAST({a.sql} AS DOUBLE){times} / NULLIF({b.sql}, 0))"
            lead = "100 times " if op == "percent" else ""
            mode = _MODE_TEXT[args[2]]
            text = f"({lead}{a.text} divided by {b.text}, {mode}; undefined when the divisor is 0)"
            if args[2] != "exact" and not self._never_negative(node, scope):
                self.features.rounded.append(text)
            return self._rounded(raw, args[2], text)
        if op == "round":
            _need(len(args) == 2 and args[1] in _MODES[1:], "round takes a number and a mode")
            x = self.expr(args[0], scope)
            _need(_numeric(x.kind), "round is of a number")
            text = f"({x.text}, {_MODE_TEXT[args[1]]})"
            if not self._never_negative(node, scope):
                self.features.rounded.append(text)
            return self._rounded(f"CAST({x.sql} AS DOUBLE)", args[1], text)
        if op == "days":
            _need(len(args) == 3 and args[2] in ("gap", "both"), _BAD_DAYS)
            if self._backward(args[:2], scope):
                self.features.backward.append(f"the days from {args[0]} to {args[1]}")
            if args[2] == "both":
                return self._both(args[:2], scope)
            a, b = self.expr(args[0], scope, DATE), self.expr(args[1], scope, DATE)
            _need(a.kind == b.kind == DATE, "days takes two days")
            self.features.ends.add("gap")
            return Term(
                f"DATE_DIFF('day', {a.sql}, {b.sql})",
                INT,
                f"the whole days from {a.text} to {b.text} (the same day is 0, the next day 1)",
            )
        if op in ("weekday", "year", "month", "day", "daynum"):
            _need(len(args) == 1, f"{op} takes one day")
            d = self.expr(args[0], scope, DATE)
            _need(d.kind == DATE, f"{op} takes a day")
            if op == "weekday":
                self.features.weekdays = True
                return Term(f"DAY_OF_WEEK({d.sql})", INT, f"the weekday of {d.text} (1 Monday to 7 Sunday)")
            if op == "daynum":
                return Term(
                    f"DATE_DIFF('day', CAST('2000-01-01' AS DATE), {d.sql})",
                    INT,
                    f"the day number of {d.text} (whole days since 2000-01-01)",
                )
            start, length = {"year": (1, 4), "month": (6, 2), "day": (9, 2)}[op]
            return Term(
                f"CAST(SUBSTR(CAST({d.sql} AS VARCHAR), {start}, {length}) AS BIGINT)",
                INT,
                f"the day of the month of {d.text}" if op == "day" else f"the {op} of {d.text}",
            )
        if op == "months":
            _need(len(args) == 3 and args[2] in _MONTHS, _BAD_MONTHS)
            a, b = self.expr(args[0], scope, DATE), self.expr(args[1], scope, DATE)
            _need(a.kind == b.kind == DATE, "months takes two days")
            self.features.months.add(args[2])
            return self._months(a, b, args[2])
        if op == "shift":
            _need(len(args) == 4 and args[2] in ("years", "months") and args[3] in _SHIFTS, _BAD_SHIFT)
            d, n = self.expr(args[0], scope, DATE), self.expr(args[1], scope)
            _need(d.kind == DATE and n.kind == INT, _BAD_SHIFT)
            self.features.shifts.add(args[3])
            self.features.ops.add("shift")
            return _shifted(d, n, args[2], args[3])
        if op == "month_end":
            _need(len(args) == 1, "month_end takes one day")
            d = self.expr(args[0], scope, DATE)
            _need(d.kind == DATE, "month_end takes a day")
            y, m, day = _parts(d.sql)
            self.features.ops.add("month_end")
            return Term(
                f"DATE_ADD('day', {_month_length(y, m)} - {day}, {d.sql})",
                DATE,
                f"the last day of the month of {d.text}",
            )
        if op == "abs":
            _need(len(args) == 1, "abs takes one")
            x = self.expr(args[0], scope)
            _need(_numeric(x.kind), "abs is of a number")
            return Term(f"ABS({x.sql})", x.kind, f"the size of {x.text} without its sign")
        if op in ("least", "greatest"):
            _need(len(args) == 2, f"{op} takes two")
            a, b = self._pair(args[0], args[1], scope)
            _need(
                (_numeric(a.kind) and _numeric(b.kind)) or a.kind == b.kind == DATE,
                f"{op} is of numbers or days",
            )
            kind = a.kind if a.kind == b.kind else REAL
            word = "smaller" if op == "least" else "larger"
            return Term(f"{op.upper()}({a.sql}, {b.sql})", kind, f"the {word} of {a.text} and {b.text}")
        if op == "if":
            _need(len(args) == 3, "if takes a condition and two values")
            c = self.cond(args[0], scope)
            a, b = self._pair(args[1], args[2], scope)
            _need(a.kind == b.kind or (_numeric(a.kind) and _numeric(b.kind)), "if gives one type")
            _need(a.kind != BOOL, "if gives a value")
            kind = a.kind if a.kind == b.kind else REAL
            other = f"WHEN NOT {c.sql} THEN {b.sql}" if self.strict else f"ELSE {b.sql}"
            return Term(
                f"CASE WHEN {c.sql} THEN {a.sql} {other} END",
                kind,
                f"({a.text} if {c.text}, otherwise {b.text})",
            )
        if op == "coalesce":
            _need(len(args) == 2, "coalesce takes two")
            a, b = self._pair(args[0], args[1], scope)
            _need(a.kind == b.kind or (_numeric(a.kind) and _numeric(b.kind)), "coalesce gives one type")
            kind = a.kind if a.kind == b.kind else REAL
            return Term(
                f"COALESCE({a.sql}, {b.sql})", kind, f"({a.text}, or {b.text} when that is undefined)"
            )
        if op == "date":
            _need(
                len(args) == 1 and isinstance(args[0], str),
                'a written day is "YYYY-MM-DD"; a day counted from another is ["add", day, n] or '
                '["sub", day, n]',
            )
            return self._day(args[0])
        if op == "from":
            _need(len(args) == 2, "from takes a source and an aggregate")
            table = self.table(args[0])
            inner = _Scope(
                table.columns, "x", None, partial=table.partial, grouped=table.grouped, groups=table.groups
            )
            node_agg = args[1]
            if node_agg == ["count"] and table.partial:
                self.counted.add(table.partial)
            if table.single and isinstance(node_agg, list) and node_agg[:1] == ["count"]:
                self.features.one_row.append(
                    f"the plan counts {table.text}, which keeps one row only, so the count is 0 or 1"
                )
            if isinstance(node_agg, list) and node_agg[:1] in (["first"], ["last"]):
                return self._picked(node_agg, table, inner)
            self.reading = args[0] if isinstance(args[0], str) else None
            try:
                term = self.agg(node_agg, inner, table.key)
            finally:
                self.reading = None
            if table.narrowed:
                said = term.text.replace("the number of rows", "the number of these rows", 1)
                term = replace(term, text=said.replace(" over the rows where ", " over these rows where ", 1))
            if self.flat is not None and scope.alias == "":
                return Term(term.sql, term.kind, f"over {table.text}: {term.text}")
            return Term(
                f"(SELECT {term.sql} FROM {table.sql} AS x)", term.kind, f"over {table.text}: {term.text}"
            )
        if op in ("rows", "parents"):
            _need(len(args) == 1, f"{op} takes an aggregate")
            _need(scope.unit is not None and scope.alias == "t", f"{op} is not available in this step")
            _need(op == ROWS or scope.unit == REGIONS, "parents is available over regions only")
            table = self.table(op)
            link = self.cat.key(scope.unit or "")[0]
            _need(link in scope.columns and link in table.columns, f"{op} is not available in this step")
            term = self.agg(args[0], _Scope(table.columns, "r", None), table.key)
            noun = {PARENTS: self.cat.entity, PLACES: link, REGIONS: "region"}[scope.unit or ""]
            what = f"{self.cat.item} rows" if op == ROWS else f"{self.cat.entity} records"
            said = term.text.replace("the number of rows", f"the number of these {what}")
            head = f"over the {what} of this {noun}"
            if op != ROWS and not self.rows_wording:
                # "Rows" names the detail rows in the catalog: an aggregate over the parent records
                # of a region says which records it reads, each once, in its condition too.
                said = said.replace(" over the rows where ", f" over these {what} where ")
                head += ", each once"
            return Term(
                f"(SELECT {term.sql} FROM {table.sql} AS r WHERE r.{link} = t.{scope.columns[link].sql})",
                term.kind,
                f"{head}: {said}",
            )
        if op == "calendar_days":
            return self._both(args, scope)
        raise PlanError(f"unknown operation {op}")

    def _both(self, args: list, scope: _Scope) -> Term:
        """The calendar days from one day to another, both end days counted; a third item lists
        the weekdays that count."""
        _need(len(args) in (2, 3), "calendar_days takes two days")
        written = (isinstance(a, str) and _ISO.fullmatch(a) and self._literal(a, scope) for a in args[:2])
        if not all(written):
            return self._span(args, scope)
        first, last = self._iso(args[0]), self._iso(args[1])
        days = list(range(1, 8))
        if len(args) == 3:
            days = args[2]
            _need(
                isinstance(days, list) and bool(days) and all(type(n) is int and 1 <= n <= 7 for n in days),
                "weekdays are numbers 1 to 7",
            )
            self.features.weekdays = True
        count = sum(
            1 for n in range((last - first).days + 1) if (first + timedelta(days=n)).isoweekday() in days
        )
        self.features.dates.update({first.isoformat(), last.isoformat()})
        self.features.ends.add("period")
        only = "" if len(args) == 2 else " that fall on " + ", ".join(_WEEKDAYS[n] for n in sorted(set(days)))
        return Term(
            str(count),
            INT,
            f"the number of calendar days from {first} to {last}, both included{only} ({count})",
        )

    def _span(self, args: list, scope: _Scope) -> Term:
        """The calendar days from one day expression to another, both included, per row."""
        a, b = self.expr(args[0], scope, DATE), self.expr(args[1], scope, DATE)
        _need(a.kind == b.kind == DATE, "calendar_days takes two days")
        first = f"(DATE_DIFF('day', {_EPOCH}, {a.sql}) - 1)"
        last = f"DATE_DIFF('day', {_EPOCH}, {b.sql})"
        only = ""
        if len(args) == 2:
            count = f"({last} - {first})"
        else:
            days = args[2]
            _need(
                isinstance(days, list) and bool(days) and all(type(n) is int and 1 <= n <= 7 for n in days),
                "weekdays are numbers 1 to 7",
            )
            self.features.weekdays = True
            # Day number n falls on weekday w when n - (w + 1) is a multiple of 7; the days up to
            # n that do number FLOOR((n - (w + 1)) / 7) + 1, and the difference of two such
            # numbers counts the days between.
            terms = []
            for w in sorted(set(days)):
                shift = (w + 1) % 7
                terms.append(
                    f"(FLOOR(CAST(({last} - {shift}) AS DOUBLE) / 7) - "
                    f"FLOOR(CAST(({first} - {shift}) AS DOUBLE) / 7))"
                )
            count = "CAST((" + " + ".join(terms) + ") AS BIGINT)"
            only = " that fall on " + ", ".join(_WEEKDAYS[n] for n in sorted(set(days)))
        self.features.ops.add("calendar_days")
        self.features.ends.add("both")
        return Term(
            f"GREATEST({count}, 0)",
            INT,
            f"the number of calendar days from {a.text} to {b.text}, both included{only} "
            "(0 when the second day is before the first)",
        )

    def _months(self, a: Term, b: Term, mode: str) -> Term:
        """The months from one day to another: calendar months between their months, or whole
        months, with a month-end rule; undefined where the second day is before the first."""
        y1, m1, d1 = _parts(a.sql)
        y2, m2, d2 = _parts(b.sql)
        span = f"(({y2} * 12 + {m2}) - ({y1} * 12 + {m1}))"
        early = f"DATE_DIFF('day', {a.sql}, {b.sql}) < 0"
        if mode == "calendar":
            whole, said = span, "the calendar months from the month of {a} to the month of {b}"
        elif mode == "day":
            whole = f"({span} - CASE WHEN {d2} < {d1} THEN 1 ELSE 0 END)"
            said = (
                "the whole months from {a} to {b}: a month ends on the same day of the month as {a}, "
                "and a day of the month that the later month lacks is never reached"
            )
        else:
            last = _month_length(y2, m2)
            whole = f"({span} - CASE WHEN LEAST({d1}, {last}) > {d2} THEN 1 ELSE 0 END)"
            said = (
                "the whole months from {a} to {b}: n months after {a} keeps its day of the month, or is "
                "the last day of a shorter month, counted from {a} itself"
            )
        return Term(
            f"CASE WHEN {early} THEN NULL ELSE {whole} END",
            INT,
            said.format(a=a.text, b=b.text) + " (undefined when the second day is before the first)",
        )

    def _picked(self, node: list, table: _Table, scope: _Scope) -> Term:
        """A first or last value over all rows of a source: one ordered pick."""
        _need(len(node) in (3, 4), "a bad aggregate")
        self.features.ops.add("agg:" + node[0])
        e = self.expr(node[1], scope)
        _need(e.kind != BOOL, "a bad aggregate argument")
        order = node[2]
        if node[0] == "last" and isinstance(order, list):
            order = [
                [o[0], "desc" if o[1] == "asc" else "asc"] if isinstance(o, list) and len(o) == 2 else o
                for o in order
            ]
        order_sql, order_text = self.order(order, scope, table.key)
        self._fewest(order, scope)
        self._pick(scope, _ordered(order), f"the {node[0]} value in the order {order_text}")
        c = self.cond(node[3], scope) if len(node) == 4 else None
        where = f" WHERE {c.sql}" if c is not None else ""
        among = f" among the rows where {c.text}" if c is not None else ""
        if table.narrowed and c is not None:
            among = f" among these rows where {c.text}"
        number = f"ROW_NUMBER() OVER (ORDER BY {order_sql}) AS rn_pick"
        ranked = f"SELECT {e.sql} AS picked, {number} FROM {table.sql} AS x{where}"
        return Term(
            f"(SELECT p.picked FROM ({ranked}) AS p WHERE p.rn_pick = 1)",
            e.kind,
            f"over {table.text}: {e.text} of the first row{among} in the order {order_text} "
            "(undefined when there is none)",
        )

    def _rounded(self, raw: str, mode: str, text: str) -> Term:
        if mode == "exact":
            return Term(raw, REAL, text)
        inner = {
            "floor": f"FLOOR({raw})",
            "ceil": f"CEIL({raw})",
            "trunc": f"CASE WHEN {raw} >= 0 THEN FLOOR({raw}) ELSE CEIL({raw}) END",
            "nearest": f"ROUND({raw})",
        }[mode]
        self.features.ops.add("round:" + mode)
        return Term(f"CAST({inner} AS BIGINT)", INT, text)

    def _iso(self, value: object) -> date:
        _need(
            isinstance(value, str) and _ISO.fullmatch(value) is not None,
            'a written day is "YYYY-MM-DD"',
        )
        assert isinstance(value, str)
        try:
            return date.fromisoformat(value)
        except ValueError as error:
            raise PlanError("no such calendar day") from error

    def _day(self, value: str) -> Term:
        day = self._iso(value).isoformat()
        self.features.dates.add(day)
        return Term(f"CAST('{day}' AS DATE)", DATE, day)

    def _word(self, word: str, scope: _Scope, want: str | None) -> Term:
        if word in scope.inline:
            return scope.inline[word]
        if word in scope.columns:
            col = scope.columns[word]
            if col.kind == BOOL:
                self.features.flag = True
            self.features.columns.add(word)
            return Term(f"{scope.alias}.{col.sql}", col.kind, word)
        if want in CATEGORIES:
            domain = self.cat.domain(want)
            _need(word in domain, f"{word} is no listed value")
            stored = domain[word]
            {STATE: self.features.states, PLACE: self.features.places, REGION: self.features.regions}[
                want
            ].add(stored)
            label = (
                next((name for name, code in self.cat.states if code == stored), stored)
                if want == STATE
                else stored
            )
            return Term(_quote(stored), want, label)
        if _ISO.fullmatch(word) and want in (None, DATE):
            return self._day(word)
        raise PlanError(f"{word} is no column and no value here")

    def _literal(self, node: object, scope: _Scope) -> bool:
        return isinstance(node, str) and node not in scope.columns and node not in scope.inline

    def _pair(self, a: object, b: object, scope: _Scope, quiet: bool = False) -> tuple[Term, Term]:
        """Two expressions that are compared or combined: a quoted value takes the type of the
        other side."""
        if self._literal(a, scope) and not self._literal(b, scope):
            right = self.expr(b, scope, quiet=quiet)
            return self.expr(a, scope, right.kind, quiet), right
        left = self.expr(a, scope, quiet=quiet)
        return left, self.expr(b, scope, left.kind, quiet)

    # --- conditions ---------------------------------------------------------------------------
    def cond(self, node: object, scope: _Scope) -> Term:
        self.nodes += 1
        _need(self.nodes <= MAX_NODES, "the plan is too large")
        self.depth += 1
        _need(self.depth <= MAX_DEPTH, "the plan is too deep")
        try:
            term = self._cond(node, scope)
        finally:
            self.depth -= 1
        _need(term.kind == BOOL, "a condition is true or false")
        return term

    def _cond(self, node: object, scope: _Scope) -> Term:
        if isinstance(node, (bool, str)):
            return self._expr(node, scope, None, False)
        _need(isinstance(node, list) and bool(node) and isinstance(node[0], str), "a bad condition")
        assert isinstance(node, list)
        op, args = node[0], node[1:]
        self.features.ops.add(op)
        if op in ("and", "or"):
            _need(1 <= len(args) <= 12, f"{op} takes conditions")
            parts = [self.cond(a, scope) for a in args]
            if len(parts) == 1:
                return parts[0]
            return Term(
                "(" + f" {op.upper()} ".join(p.sql for p in parts) + ")",
                BOOL,
                "(" + f" {op} ".join(p.text for p in parts) + ")",
            )
        if op == "not":
            _need(len(args) == 1, "not takes one condition")
            c = self.cond(args[0], scope)
            plain = isinstance(args[0], str)
            return Term(f"(NOT {c.sql})", BOOL, f"{c.text} is false" if plain else f"not ({c.text})")
        if op in _CMP:
            _need(len(args) == 2, "a comparison takes two")
            quiet = any(
                isinstance(a, list) and a[:1] in (["weekday"], ["month"], ["year"], ["day"]) for a in args
            )
            self._day_numbers(args)
            a, b = self._pair(args[0], args[1], scope, quiet)
            _need(
                a.sql != b.sql, "a comparison has two different sides: this one compares a value with itself"
            )
            self._comparable(a, b, op in ("eq", "ne"))
            if (op in ("eq", "le", "lt") and b.sql == "0") or (op == "lt" and b.sql == "1"):
                self.features.ops.add("zero")
            return Term(f"({a.sql} {_CMP[op]} {b.sql})", BOOL, f"{a.text} {_CMP_TEXT[op]} {b.text}")
        if op == "in":
            _need(len(args) == 2 and isinstance(args[1], list) and 0 < len(args[1]) <= 12, "in takes a list")
            x = self.expr(args[0], scope)
            weekday = isinstance(args[0], list) and args[0][:1] == ["weekday"]
            quiet = weekday or (isinstance(args[0], list) and args[0][:1] in (["month"], ["year"], ["day"]))
            self._day_numbers([args[0], *args[1]])
            values = [self.expr(v, scope, x.kind, quiet) for v in args[1]]
            for v in values:
                self._comparable(x, v, True)
            if weekday:
                _need(all(type(v) is int and 1 <= v <= 7 for v in args[1]), "weekdays are numbers 1 to 7")
                names = ", ".join(_WEEKDAYS[v] for v in args[1])
                return Term(
                    f"({x.sql} IN ({', '.join(v.sql for v in values)}))", BOOL, f"{x.text} is one of {names}"
                )
            return Term(
                f"({x.sql} IN ({', '.join(v.sql for v in values)}))",
                BOOL,
                f"{x.text} is one of {', '.join(v.text for v in values)}",
            )
        if op == "between":
            _need(len(args) == 3, "between takes a value and two ends")
            self._day_numbers(args)
            x = self.expr(args[0], scope)
            low, high = self.expr(args[1], scope, x.kind), self.expr(args[2], scope, x.kind)
            self._comparable(x, low, False)
            self._comparable(x, high, False)
            return Term(
                f"({x.sql} >= {low.sql} AND {x.sql} <= {high.sql})",
                BOOL,
                f"{x.text} is from {low.text} to {high.text}, both ends included",
            )
        if op == "null":
            _need(len(args) == 1, "null takes one")
            x = self.expr(args[0], scope)
            return Term(f"({x.sql} IS NULL)", BOOL, f"{x.text} is undefined")
        if op == "exists":
            _need(
                len(args) in (2, 3) and isinstance(args[0], str) and args[0] in self.tables,
                "exists names a step",
            )
            other = self.tables[args[0]]
            self.reads[args[0]] = self.reads.get(args[0], 0) + 1
            cols = args[1]
            _need(
                isinstance(cols, list) and bool(cols) and all(isinstance(c, str) for c in cols),
                "exists columns",
            )
            tests = []
            for c in cols:
                _need(c in scope.columns and c in other.columns, f"no column {c} on both sides")
                _need(scope.columns[c].kind == other.columns[c].kind, f"column {c} differs in type")
                tests.append(f"e.{other.columns[c].sql} = {scope.alias}.{scope.columns[c].sql}")
            said = f"step {args[0]} has a row with the same {', '.join(cols)}"
            if len(args) == 3:
                test, text = self._within(args[2], scope, other)
                tests.append(test)
                said += text
            return Term(f"EXISTS (SELECT 1 FROM {other.sql} AS e WHERE {' AND '.join(tests)})", BOOL, said)
        return self._expr(node, scope, None, False)

    def _within(self, spec: object, scope: _Scope, other: _Table) -> tuple[str, str]:
        """The test and the wording of a day window of `exists`: [day, low, high] keeps the rows of
        the other step whose day lies from low to high days after this row's day, both included;
        a negative number counts days before."""
        _need(
            isinstance(spec, list)
            and len(spec) == 3
            and isinstance(spec[0], str)
            and type(spec[1]) is int
            and type(spec[2]) is int
            and -1000 <= spec[1] <= spec[2] <= 1000,
            "a day window of exists is [day, low, high]: the other row's day lies from low to high days "
            "after this row's day, both included, low at most high; a negative number counts days before",
        )
        assert isinstance(spec, list)
        day, low, high = spec
        _need(day in scope.columns and day in other.columns, f"no column {day} on both sides")
        _need(scope.columns[day].kind == other.columns[day].kind == DATE, f"{day} is no day on both sides")
        self.features.numbers += [abs(low), abs(high)]
        self.features.ops.add("within")
        mine = f"{scope.alias}.{scope.columns[day].sql}"
        theirs = f"e.{other.columns[day].sql}"
        test = (
            f"{theirs} >= DATE_ADD('day', {low if low >= 0 else f'(0 - {-low})'}, {mine}) AND "
            f"{theirs} <= DATE_ADD('day', {high if high >= 0 else f'(0 - {-high})'}, {mine})"
        )

        def said(n: int) -> str:
            if n == 0:
                return "the same day as"
            return f"{abs(n)} day{'s' if abs(n) > 1 else ''} {'after' if n > 0 else 'before'}"

        return test, f" whose {day} is from {said(low)} to {said(high)} this row's {day}, both included"

    def _day_numbers(self, args: list) -> None:
        """A day number says something only against another day number."""
        if any(isinstance(a, list) and a[:1] == ["daynum"] for a in args):
            _need(
                not any(type(a) is int for a in args),
                'a day number is compared only with another day number; the day of the month is ["day", d]',
            )

    def _comparable(self, a: Term, b: Term, equality: bool) -> None:
        if _numeric(a.kind) and _numeric(b.kind):
            return
        _need(a.kind == b.kind, "two different types are compared")
        _need(equality or a.kind == DATE, "this type has no order")


def _strings(node: object) -> set[str]:
    """Every text inside a part of a plan."""
    if isinstance(node, str):
        return {node}
    if isinstance(node, dict):
        node = list(node.values())
    if isinstance(node, list):
        return set().union(*(_strings(x) for x in node)) if node else set()
    return set()


def _ordered(order: object) -> list[str]:
    """The column names of an order."""
    if not isinstance(order, list):
        return []
    return [item[0] for item in order if isinstance(item, list) and item and isinstance(item[0], str)]


def _counting(node: object) -> bool:
    """Whether a calculated value is a count of the records of a place, region or parent."""
    return (
        isinstance(node, list)
        and len(node) == 2
        and node[0] in (ROWS, PARENTS)
        and isinstance(node[1], list)
        and node[1][:1] in (["count"], ["distinct"])
    )


def _not_at_zero(node: object) -> list[str]:
    """The columns a filter keeps only where they are not 0: a comparison of a column with a
    written number that 0 fails, alone or as one condition of an "and"."""
    if not isinstance(node, list) or not node:
        return []
    if node[0] == "and":
        return [c for part in node[1:] for c in _not_at_zero(part)]
    if len(node) != 3 or node[0] not in _CMP:
        return []
    op, a, b = node
    if isinstance(b, str) and type(a) is int:
        op, a, b = {"lt": "gt", "le": "ge", "gt": "lt", "ge": "le"}.get(op, op), b, a
    if not isinstance(op, str) or op not in _CMP or not isinstance(a, str) or type(b) is not int:
        return []
    holds_at_zero = {
        "eq": 0 == b,
        "ne": 0 != b,
        "lt": 0 < b,
        "le": 0 <= b,
        "gt": 0 > b,
        "ge": 0 >= b,
    }[op]
    return [] if holds_at_zero else [a]


def _side(node: object) -> tuple[str, str] | None:
    """("before", c) for the value of c on the row before in the ascending order of c, ("after",
    c) on the row after it; None for any other window."""
    if (
        not isinstance(node, dict)
        or node.get("fn") not in ("lag", "lead")
        or not isinstance(node.get("of"), str)
    ):
        return None
    order = node.get("order")
    lead = order[0] if isinstance(order, list) and order else None
    if not (isinstance(lead, list) and len(lead) == 2 and lead[0] == node["of"]):
        return None
    earlier = (node["fn"] == "lag") == (lead[1] == "asc")
    return ("before" if earlier else "after", node["of"])


def _parts(day: str) -> tuple[str, str, str]:
    """The year, month and day of the month of a day, as whole numbers."""
    return tuple(  # type: ignore[return-value]
        f"CAST(SUBSTR(CAST({day} AS VARCHAR), {start}, {length}) AS BIGINT)"
        for start, length in ((1, 4), (6, 2), (9, 2))
    )


def _shifted(d: Term, n: Term, unit: str, rule: str) -> Term:
    """The day n years or months after a day, with the rule for a day of the month that the month
    reached lacks: its last day, or the first day of the next month."""
    months = f"({n.sql}) * 12" if unit == "years" else f"({n.sql})"
    _, _, day = _parts(d.sql)
    first = f"DATE_ADD('month', {months}, DATE_ADD('day', 1 - {day}, {d.sql}))"
    y, m, _ = _parts(first)
    reach = _month_length(y, m) if rule == "clamped" else f"({_month_length(y, m)} + 1)"
    count = n.text if n.value is None else str(abs(n.value))
    side = "before" if n.value is not None and n.value < 0 else "after"
    lacks = "the last day of that month" if rule == "clamped" else "the first day of the next month"
    return Term(
        f"DATE_ADD('day', LEAST({day}, {reach}) - 1, {first})",
        DATE,
        f"the day {count} {unit if count != '1' else unit[:-1]} {side} {d.text} (where that month lacks "
        f"the day of the month of "
        f"{d.text}: {lacks})",
    )


def _month_length(year: str, month: str) -> str:
    """The number of days of a month of a year."""
    leap = f"(({year} % 4 = 0 AND {year} % 100 <> 0) OR {year} % 400 = 0)"
    return (
        f"(CASE WHEN {month} = 2 THEN CASE WHEN {leap} THEN 29 ELSE 28 END "
        f"WHEN {month} IN (4, 6, 9, 11) THEN 30 ELSE 31 END)"
    )


def _first_positions(node: object) -> list[str]:
    """The columns a filter keeps at 1: a test that a column is 1, or at most 1, alone or as one
    condition of an "and"."""
    if not isinstance(node, list) or not node:
        return []
    if node[0] == "and":
        return [c for part in node[1:] for c in _first_positions(part)]
    if len(node) == 3 and node[0] in ("eq", "le") and isinstance(node[1], str) and node[2] == 1:
        return [node[1]]
    return []


def _records(node: object) -> bool:
    """Whether an expression aggregates the records of a place, region or parent record."""
    if isinstance(node, dict):
        return any(_records(v) for v in node.values())
    if not isinstance(node, list) or not node:
        return False
    return node[0] in (ROWS, PARENTS) or any(_records(x) for x in node)


def _conditioned(node: object) -> bool:
    """Whether an aggregate takes only some records of a group: a condition of its own, or an
    "if" inside its value."""
    if not isinstance(node, list) or not node:
        return False
    size = {"count": 2, "first": 4, "last": 4}.get(node[0], 3)
    return len(node) >= size or "if" in _heads(node[1:])


def _heads(node: object) -> set[str]:
    if not isinstance(node, list) or not node:
        return set()
    found = {node[0]} if isinstance(node[0], str) else set()
    return found.union(*(_heads(x) for x in node))


def _split(per: tuple[str, str] | None) -> list[tuple[str, str]]:
    """The (kind, shape) of each kind of group a value per group is taken over. A value over
    several kinds at once writes their shapes and kinds joined by "+"."""
    if per is None:
        return []
    shapes, kinds = per[0].split("+"), per[1].split("+")
    if len(shapes) != len(kinds):
        shapes = shapes[:1] * len(kinds)
    return list(zip(kinds, shapes, strict=True))


def _pack(pairs: list[tuple[str, str]]) -> tuple[str, str] | None:
    """The value per group of `_split`, or None where no kind depends on which groups take part."""
    if not pairs or all(shape == "all" for _, shape in pairs):
        return None
    if len(pairs) == 1:
        return (pairs[0][1], pairs[0][0])
    return ("+".join(shape for _, shape in pairs), "+".join(kind for kind, _ in pairs))


def _shape(bases: list[str], conditioned: bool, kinds: tuple[str, ...]) -> tuple[str, str] | None:
    """The groups an aggregate over groups of `kinds`, each held as in `bases`, is per. A condition
    inside the aggregate gives every group a value, also one with no matching record."""
    shapes = []
    for base in bases:
        if base == "all":
            shapes.append("every" if conditioned else "all")
        elif base == "matched" and conditioned:
            shapes.append("mixed")
        else:
            shapes.append(base)
    return _pack(list(zip(kinds, shapes, strict=True)))


def _joined(found: list[list[tuple[str, str]]]) -> tuple[str, str] | None:
    """One value read from values per group: the groups of each kind where all agree, mixed
    otherwise."""
    merged: dict[str, set[str]] = {}
    for pairs in found:
        for kind, shape in pairs:
            merged.setdefault(kind, set()).add(shape)
    return _pack([(kind, shapes.pop() if len(shapes) == 1 else "mixed") for kind, shapes in merged.items()])


def _flat_source(answer: object) -> str | None:
    """The one source or step an answer reads through counts, sums and averages only, with
    nothing but arithmetic around them; None for any other answer."""
    found: set[str] = set()

    def walk(node: object) -> bool:
        if type(node) is int:
            return True
        if not isinstance(node, list) or not node or not isinstance(node[0], str):
            return False
        op, args = node[0], node[1:]
        if op == "from":
            agg = args[1] if len(args) == 2 else None
            if (
                not isinstance(args[0], str)
                or not isinstance(agg, list)
                or agg[:1] not in ([name] for name in _FLAT_AGGS)
            ):
                return False
            found.add(args[0])
            return True
        if op not in _FLAT_OPS:
            return False
        if op in ("div", "percent", "round"):
            if not args or args[-1] not in _FLAT_MODES:
                return False
            args = args[:-1]
        return all(walk(a) for a in args)

    return next(iter(found)) if walk(answer) and len(found) == 1 else None


def _signed(answer: object) -> bool:
    """Whether an answer is a bare subtraction: one whose sign shows in the figure."""
    node = answer
    while isinstance(node, list) and node[:1] in (["coalesce"], ["round"]) and len(node) > 1:
        node = node[1]
    return isinstance(node, list) and node[:1] == ["sub"]
