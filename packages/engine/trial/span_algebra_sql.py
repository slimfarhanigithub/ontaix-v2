"""The compilers of the plan algebra into query languages: one per dialect, each a pure function of
the checked plan and the release, with no model and no data.

A statement is one chain of common table expressions: the sources of the release, then one per
operation of every step, and a last line that reads the answer or the default. Every column of a
step is named `c_<name>` in the statement. The two dialects differ only where their functions
differ: days, parts of days, casts, the smaller and the larger of two values, the remainder, text,
and the list of periods between two days of a step.

A dialect may also carry a read policy: the rule of its target that a join, or a comparison of
two columns, ties two columns of the release's tables only along an approved relationship. Every
join is written in the plain form that states its meaning under that rule: a join along the
approved relationship as a join; a left join to a step unique on its columns as one lookup per
column it adds, and an inner join as the same with a test that the row exists; a join to a step of
one row on no columns as one value per column; a cross of written lists and periods as the written
list of their pairs. Where no such form exists the policy refuses the plan by capability
(`PolicyRefused`), and the dialect without the policy writes the join.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date

from ontaix_engine.analytics.related import RelatedRelease
from trial.span_algebra import (
    DATE,
    MAX_PERIODS,
    Agg,
    Checked,
    Op,
    Source,
    Step,
    Win,
    X,
    period_columns,
    periods,
)
from trial.span_draft_catalog import PARENTS, ROWS, Catalog

# The most periods a written list of periods holds under the read policy; a longer list is a
# sequence of days.
WRITTEN_PERIODS = 366
# The most values of a written list a cross is written once for.
WRITTEN_VALUES = 64

# Where a column of a step comes from, for the read policy: (table, column) for an unchanged column
# of a table of the release, None for any other value (a written list, a period, a computed value).
Origin = tuple[str, str] | None


@dataclass
class _Member:
    """The rows of a source being given the flags and values of joins: the last statement, its
    columns, the names in use, and the source's own columns."""

    current: str
    known: list
    taken: set
    base: set
    # The values this step derives as well, by the same expression of unchanged source columns.
    mine: dict
    shared: set


class PolicyRefused(ValueError):
    """A plan the read policy of a target admits in no form: `capability` names what it uses."""

    def __init__(self, capability: str, why: str):
        super().__init__(f"the target cannot evaluate {capability}: {why}")
        self.capability = capability


class Dialect:
    """What a query language writes for each function of the algebra that has no one form."""

    name = ""
    double = ""
    bigint = ""
    recursive = False
    # Whether the target reads under the policy that ties columns of two tables only along an
    # approved relationship.
    policy = False

    def table(self, qualified: str) -> str:
        raise NotImplementedError

    def day(self, d: date) -> str:
        raise NotImplementedError

    def add_days(self, d: str, n: str) -> str:
        raise NotImplementedError

    def days_between(self, a: str, b: str) -> str:
        raise NotImplementedError

    def weekday(self, d: str) -> str:
        raise NotImplementedError

    def part(self, d: str, part: str) -> str:
        """year, month or day_of_month of a day, as a whole number."""
        raise NotImplementedError

    def month_start(self, d: str) -> str:
        raise NotImplementedError

    def add_months_to_first(self, first: str, n: str) -> str:
        """The first day of a month some months after the first day of a month."""
        raise NotImplementedError

    def iso(self, d: str, part: str) -> str:
        raise NotImplementedError

    def least(self, a: str, b: str) -> str:
        raise NotImplementedError

    def greatest(self, a: str, b: str) -> str:
        raise NotImplementedError

    def mod(self, a: str, b: str) -> str:
        raise NotImplementedError

    def contains(self, t: str, s: str) -> str:
        raise NotImplementedError

    def trim(self, t: str) -> str:
        raise NotImplementedError

    def series(
        self, name: str, start: str, stop: str, advance: Callable[[str], str]
    ) -> list[tuple[str, str]]:
        """Common table expressions whose last, `name`, holds the column c_period: `advance` of 0,
        1, 2 and on, up to 9999, while it is at most `stop`; none where either is undefined.
        `advance` writes the period n periods after `start` from the text of n."""
        raise NotImplementedError


class Trino(Dialect):
    name = "trino"
    double = "DOUBLE"
    bigint = "BIGINT"
    policy = True

    def table(self, qualified: str) -> str:
        return qualified

    def day(self, d: date) -> str:
        return f"CAST('{d.isoformat()}' AS DATE)"

    def add_days(self, d: str, n: str) -> str:
        return f"DATE_ADD('day', {n}, {d})"

    def days_between(self, a: str, b: str) -> str:
        return f"DATE_DIFF('day', {a}, {b})"

    def weekday(self, d: str) -> str:
        return f"DAY_OF_WEEK({d})"

    def part(self, d: str, part: str) -> str:
        start, length = {"year": (1, 4), "month": (6, 2), "day_of_month": (9, 2)}[part]
        return f"CAST(SUBSTR(CAST({d} AS VARCHAR), {start}, {length}) AS BIGINT)"

    def month_start(self, d: str) -> str:
        return f"DATE_ADD('day', 1 - {self.part(d, 'day_of_month')}, {d})"

    def add_months_to_first(self, first: str, n: str) -> str:
        return f"DATE_ADD('month', {n}, {first})"

    def iso(self, d: str, part: str) -> str:
        thursday = self.add_days(d, f"4 - {self.weekday(d)}")
        if part == "iso_year":
            return self.part(thursday, "year")
        first = self.month_start(thursday)
        january = f"DATE_ADD('month', 1 - {self.part(thursday, 'month')}, {first})"
        return f"({self.days_between(january, thursday)} / 7 + 1)"

    def least(self, a: str, b: str) -> str:
        return f"LEAST({a}, {b})"

    def greatest(self, a: str, b: str) -> str:
        return f"GREATEST({a}, {b})"

    def mod(self, a: str, b: str) -> str:
        return f"MOD({a}, NULLIF({b}, 0))"

    def contains(self, t: str, s: str) -> str:
        return f"(STRPOS({t}, {s}) > 0)"

    def trim(self, t: str) -> str:
        return f"TRIM(BOTH ' ' FROM {t})"


class Sqlite(Dialect):
    name = "sqlite"
    double = "REAL"
    bigint = "INTEGER"
    recursive = True

    def table(self, qualified: str) -> str:
        return qualified.split(".")[-1]

    def day(self, d: date) -> str:
        return f"'{d.isoformat()}'"

    def add_days(self, d: str, n: str) -> str:
        return f"DATE({d}, ({n}) || ' days')"

    def days_between(self, a: str, b: str) -> str:
        return f"CAST(JULIANDAY({b}) - JULIANDAY({a}) AS INTEGER)"

    def weekday(self, d: str) -> str:
        return f"((CAST(STRFTIME('%w', {d}) AS INTEGER) + 6) % 7 + 1)"

    def part(self, d: str, part: str) -> str:
        code = {"year": "%Y", "month": "%m", "day_of_month": "%d"}[part]
        return f"CAST(STRFTIME('{code}', {d}) AS INTEGER)"

    def month_start(self, d: str) -> str:
        return f"DATE({d}, 'start of month')"

    def add_months_to_first(self, first: str, n: str) -> str:
        return f"DATE({first}, ({n}) || ' months')"

    def iso(self, d: str, part: str) -> str:
        return f"CAST(STRFTIME('{'%G' if part == 'iso_year' else '%V'}', {d}) AS INTEGER)"

    def least(self, a: str, b: str) -> str:
        return f"MIN({a}, {b})"

    def greatest(self, a: str, b: str) -> str:
        return f"MAX({a}, {b})"

    def mod(self, a: str, b: str) -> str:
        return f"({a} % NULLIF({b}, 0))"

    def contains(self, t: str, s: str) -> str:
        return f"(INSTR({t}, {s}) > 0)"

    def trim(self, t: str) -> str:
        return f"TRIM({t}, ' ')"

    def series(
        self, name: str, start: str, stop: str, advance: Callable[[str], str]
    ) -> list[tuple[str, str]]:
        first = f"SELECT {advance('0')} AS c_period, 0 AS k WHERE {advance('0')} <= {stop}"
        # More than MAX_PERIODS periods is an error, as in the plan's meaning: JSON('') fails.
        following = advance("(r.k + 1)")
        more = (
            f"SELECT {following}, r.k + 1 FROM {name}__n AS r WHERE CASE WHEN {following} <= {stop} "
            f"THEN (CASE WHEN r.k + 1 >= {MAX_PERIODS} THEN JSON('') ELSE 1 END) ELSE 0 END"
        )
        return [(f"{name}__n", f"{first} UNION ALL {more}"), (name, f"SELECT r.c_period FROM {name}__n AS r")]


TRINO = Trino()
SQLITE = Sqlite()


def compile_sql(plan: Checked, cat: Catalog, dialect: Dialect) -> str:
    """The statement of a checked plan in one dialect."""
    return _Compiler(plan, cat, dialect).statement()


def compile_strict(plan: Checked, cat: Catalog, dialect: Dialect) -> str:
    """The statement with every "if" undefined where its condition is undefined: where it gives
    another figure than `compile_sql`, an undefined comparison decided the answer."""
    return _Compiler(plan, cat, dialect, strict=True).statement()


@dataclass(frozen=True)
class Rewritten:
    """The statement of a plan in the forms that rewrite a cross of steps of the data, and its
    strict companion (`compile_strict`)."""

    sql: str
    strict: str


def compile_rewritten(plan: Checked, cat: Catalog, dialect: Dialect) -> Rewritten:
    """The statement of a plan with the forms that write a cross of steps of the data without a
    join of their rows: a step that only keeps rows of a cross read as part of the one step that
    reads it; a cross grouped on no column as the aggregates of each row of one member; a cross of
    a step with itself on equal columns, grouped on the place column of each side, as counts per
    value of those columns; and the operations on each row of a cross with a written list written
    once for each written value. The same meaning as `compile_sql`."""
    return Rewritten(
        _Compiler(plan, cat, dialect, rewrite=True).statement(),
        _Compiler(plan, cat, dialect, strict=True, rewrite=True).statement(),
    )


def _quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class _Compiler:
    def __init__(
        self, plan: Checked, cat: Catalog, dialect: Dialect, strict: bool = False, rewrite: bool = False
    ):
        self.strict = strict
        self.rewrite = rewrite and dialect.policy
        # The relations written as a union of one branch per written value, by name: their branches.
        self.branches: dict[str, list[str]] = {}
        self.pending: list[str] | None = None
        self.plan = plan
        self.cat = cat
        self.d = dialect
        self.ctes: list[tuple[str, str]] = []
        self.recursive = False
        self.origins: dict[str, dict[str, Origin]] = {}
        self.count = 0
        self.steps = {step.name: step for step in plan.steps}

    def statement(self) -> str:
        if self.d.policy and not any(_reads_table(step.source) for step in self.plan.steps):
            raise PolicyRefused(
                "a plan without a table", "a statement that reads no table of the release is no read of it"
            )
        for step in self.merged() if self.rewrite else self.plan.steps:
            self.origin = self.source_origins(step.source)
            first = 1
            crossed = None
            if step.source.kind == "cross" and self.d.policy and self.written_rows(step.source) is None:
                crossed = self.cross_of_steps(step)
            if crossed is not None:
                current, cols, first = crossed
                sql = None
            else:
                self.pending = None
                sql, cols = self.source(step.source, step.name)
                current = f"s_{step.name}__0"
                self.ctes.append((current, sql))
                if self.pending is not None and sql == " UNION ALL ".join(self.pending):
                    self.branches[current] = self.pending
                self.pending = None
            self.here = (step, cols)
            for at, op in enumerate(step.ops, 1):
                if at < first:
                    self.carry(op)
                    cols = op.out
                    continue
                self.at = at
                current = self.op(op, current, cols, f"s_{step.name}__{at}")
                self.carry(op)
                cols = op.out
            self.origins[step.name] = self.origin
            self.ctes.append((f"s_{step.name}", f"SELECT {_list(cols)} FROM {current} AS t"))
        name, column = self.plan.answer
        if self.branches:
            self.distribute()
        body = ", ".join(f"{n} AS ({sql})" for n, sql in self.ctes)
        head = "WITH RECURSIVE" if self.recursive else "WITH"
        # The answer step holds at most one row (the plan does not check otherwise), so the sum of
        # its column is its value; with no row, or an undefined value, the sum is undefined and the
        # answer is the plan's empty value. One aggregate is the whole final statement.
        last = f"SELECT COALESCE(SUM(t.c_{column}), {self.plan.empty}) AS answer FROM s_{name} AS t"
        return f"{head} {body} {last}"

    def merged(self) -> list:
        """The steps, with a step that only keeps rows of a cross read as part of the one step
        that reads it as its source: the same rows under the same names."""
        readers: dict[str, list[str]] = {}
        for step in self.plan.steps:
            src = step.source
            names = [src.name] if src.kind == "step" else []
            names += [b[0] for b in (src.low, src.high) if isinstance(b, tuple)]
            names += [m.name for m, _ in src.members if m.kind == "step"]
            names += [o.step for o in step.ops if o.step]
            for n in names:
                readers.setdefault(n, []).append(step.name)
        merged: dict[str, Step] = {}
        gone: set[str] = set()
        for step in self.plan.steps:
            if step.source.kind != "step":
                continue
            inner = self.steps[step.source.name]
            if (
                inner.source.kind == "cross"
                and inner.ops
                and all(o.kind == "filter" for o in inner.ops)
                and readers.get(inner.name) == [step.name]
                and inner.name != self.plan.answer[0]
                and inner.name not in merged
            ):
                merged[step.name] = replace(step, source=inner.source, ops=(*inner.ops, *step.ops))
                gone.add(inner.name)
        return [merged.get(s.name, s) for s in self.plan.steps if s.name not in gone]

    def distribute(self) -> None:
        """Writes each statement over a relation written as a union of one branch per written
        value once for each branch, where it takes each of its rows on its own: a selection from
        that relation alone, with no grouping, window, order or aggregate of its rows."""
        for at, (name, sql) in enumerate(self.ctes):
            for relation, branches in list(self.branches.items()):
                source = f"FROM {relation} AS t"
                if sql.count(source) != 1 or sql.count(relation) != 1:
                    continue
                if any(word in sql for word in _NOT_ROWWISE):
                    continue
                parts = [sql.replace(source, f"FROM ({b}) AS t", 1) for b in branches]
                self.ctes[at] = (name, " UNION ALL ".join(parts))
                self.branches[name] = parts
                break

    # --- sources ------------------------------------------------------------------------------
    def source(self, src: Source, step: str) -> tuple[str, tuple]:
        if src.kind == "step":
            return f"SELECT {_list(src.out)} FROM s_{src.name} AS t", src.out
        if src.kind == "table":
            return self.table(src.name), src.out
        if src.kind == "list":
            column = src.out[0][0]
            values = {
                "places": self.cat.places,
                "regions": self.cat.regions,
                "states": tuple(code for _, code in self.cat.states),
            }[src.name]
            return " UNION ALL ".join(f"SELECT {_quote(v)} AS c_{column}" for v in values), src.out
        if src.kind == "periods":
            return self.periods(src, step), src.out
        assert src.kind == "cross"
        written = self.written_rows(src)
        if written is not None and len(written) <= WRITTEN_PERIODS:
            if not written:
                return "SELECT " + ", ".join(f"NULL AS c_{n}" for n, _ in src.out) + " WHERE 1 = 0", src.out
            rows = (", ".join(f"{e} AS c_{n}" for e, n in row) for row in written)
            return " UNION ALL ".join(f"SELECT {row}" for row in rows), src.out
        if self.d.policy:
            expanded = self.expanded(src)
            if expanded is not None:
                return expanded, src.out
            raise PolicyRefused(
                "src:cross", "a cross with a step of the data is a join that ties no approved relationship"
            )
        parts = []
        select = []
        for at, (member, suffix) in enumerate(src.members):
            sql, cols = self.source(member, f"{step}__m{at}")
            alias = f"m{at}"
            parts.append(f"({sql}) AS {alias}")
            select += [f"{alias}.c_{n} AS c_{n}{suffix}" for n, _ in cols]
        return f"SELECT {', '.join(select)} FROM {parts[0]} CROSS JOIN {parts[1]}", src.out

    def expanded(self, src: Source) -> str | None:
        """A cross whose one member holds one row per written row (a list, a cross of lists, periods
        between two written days, or a step read from one that keeps rows, adds values and adds
        values looked up), written as the other member's rows once for each written row: its
        written values, the member's other columns looked up on all of them, and the rows kept only
        where the member holds that row."""
        for one, other in ((1, 0), (0, 1)):
            member, suffix = src.members[one]
            values = self.written_values(member)
            if values is None or not values[1] or len(values[1]) > WRITTEN_VALUES:
                continue
            columns, written, step = values
            rest, rest_suffix = src.members[other]
            sql, cols = self.source(rest, "x")
            mine = ", ".join(f"m.c_{n} AS c_{n}{rest_suffix}" for n, _ in cols)
            branches = []
            for v in written:
                if step is None:
                    theirs = [f"{e} AS c_{n}{suffix}" for e, n in v]
                    keep = ""
                else:
                    value = {n: e for e, n in v}
                    holder = f"FROM s_{step} AS j WHERE " + " AND ".join(
                        f"j.c_{n} = {value[n]}" for n in columns
                    )
                    theirs = [
                        f"{value[n]} AS c_{n}{suffix}"
                        if n in columns
                        else f"(SELECT j.c_{n} {holder}) AS c_{n}{suffix}"
                        for n, _ in self.steps[step].out
                    ]
                    keep = f" WHERE EXISTS (SELECT 1 {holder})"
                both = [mine, *theirs] if other == 0 else [*theirs, mine]
                branches.append(f"SELECT {', '.join(both)} FROM ({sql}) AS m{keep}")
            if self.rewrite:
                self.pending = branches
            return " UNION ALL ".join(branches)
        return None

    def written_values(self, member: Source) -> tuple[tuple[str, ...], list, str | None] | None:
        """The written rows of a member, with the columns they write and, for a step, the step: a
        written source, or a step read from one through steps that keep rows, add values and add
        values looked up, which holds each written row at most once and never changes its values."""
        if member.kind != "step":
            rows = self.written_rows(member)
            if rows is None:
                return None
            return tuple(n for _, n in rows[0]) if rows else (), rows, None
        chain = self.ancestors(member)
        root = chain[-1]
        written = self.written_rows(root)
        if not written:
            return None
        columns = tuple(n for _, n in written[0])
        ops = self.ops_from(member, root)
        if ops is None or any(
            o.kind not in ("filter", "derive") and not (o.kind == "join" and o.join == "left") for o in ops
        ):
            return None
        if any(o.kind == "derive" and set(columns) & set(dict(o.items)) for o in ops):
            return None
        if not set(columns) <= {n for n, _ in self.steps[member.name].out}:
            return None
        return columns, written, member.name

    def cross_of_steps(self, step) -> tuple[str, tuple, int] | None:
        """A cross with a step of the data that the step keeps by a test and groups on a key of the
        other member, written as one row per row of that member that has a match: the rows of the
        cross are its row with every row of the data that passes the test, so each aggregate of the
        group is the same aggregate over those rows of the data, and the group exists where one
        passes. Returns the statement of the grouped rows, their columns and the first operation
        after the grouping; None where the step is not of that kind."""
        src = step.source
        filters = []
        at = 0
        while at < len(step.ops) and step.ops[at].kind == "filter":
            filters.append(step.ops[at].cond)
            at += 1
        if not filters or at == len(step.ops) or step.ops[at].kind != "group":
            return None
        group = step.ops[at]
        if any(a.fn in ("first", "last") for _, a in group.items):
            return None
        members = []
        for member, suffix in src.members:
            sql, cols = self.source(member, f"{step.name}__x")
            keys = self.steps[member.name].keys if member.kind == "step" else member.keys
            members.append((member, suffix, sql, cols, keys))
        for outer, inner in ((0, 1), (1, 0)):
            _, sa, sql_a, cols_a, keys_a = members[outer]
            _, sb, sql_b, cols_b, _ = members[inner]
            a_names = {f"{n}{sa}" for n, _ in cols_a}
            b_names = {f"{n}{sb}" for n, _ in cols_b}
            if not set(group.columns) <= a_names:
                continue
            if not any(k and {f"{c}{sa}" for c in k} <= set(group.columns) for k in keys_a):
                continue
            a_rel, b_rel = f"s_{step.name}__xa", f"s_{step.name}__xb"
            a_cols = ", ".join(f"m.c_{n} AS c_{n}{sa}" for n, _ in cols_a)
            b_cols = ", ".join(f"m.c_{n} AS c_{n}{sb}" for n, _ in cols_b)
            self.ctes.append((a_rel, f"SELECT {a_cols} FROM ({sql_a}) AS m"))
            self.ctes.append((b_rel, f"SELECT {b_cols} FROM ({sql_b}) AS m"))

            def inner_of(text: str, b_names: set[str] = b_names) -> str:
                for n in sorted(b_names, key=len, reverse=True):
                    text = re.sub(rf"\bt\.c_{re.escape(n)}\b", f"j.c_{n}", text)
                return text

            test = inner_of(" AND ".join(f"({self.x(c)})" for c in filters))
            select = [f"t.c_{c} AS c_{c}" for c in group.columns]
            for n, a in group.items:
                select.append(f"(SELECT {inner_of(self.agg(a, 0))} FROM {b_rel} AS j WHERE {test}) AS c_{n}")
            name = f"s_{step.name}__{at + 1}"
            exists = f"EXISTS (SELECT 1 FROM {b_rel} AS j WHERE {test})"
            sql = f"SELECT {', '.join(select)} FROM {a_rel} AS t WHERE {exists}"
            self.ctes.append((name, sql))
            return name, group.out, at + 2
        if not self.rewrite:
            return None
        paired = self.paired(step, filters, group, members)
        if paired is not None:
            return paired, group.out, at + 2
        return self.whole(step, filters, group, members, at)

    def whole(self, step, filters: list, group: Op, members: list, at: int) -> tuple[str, tuple, int] | None:
        """A cross grouped on no column whose aggregates each sum up over parts: a count, a sum, a
        smallest or largest value. For each row of one member, each aggregate over the rows of
        the other member that pass the test with it; the group's value is the count or sum of
        those, or their smallest or largest."""
        if group.columns or any(a.fn not in _PARTS or a.order for _, a in group.items):
            return None
        (_, sa, sql_a, cols_a, _), (_, sb, sql_b, cols_b, _) = members
        b_names = {f"{n}{sb}" for n, _ in cols_b}
        a_rel, b_rel = f"s_{step.name}__xa", f"s_{step.name}__xb"
        self.ctes.append(
            (
                a_rel,
                "SELECT " + ", ".join(f"m.c_{n} AS c_{n}{sa}" for n, _ in cols_a) + f" FROM ({sql_a}) AS m",
            )
        )
        self.ctes.append(
            (
                b_rel,
                "SELECT " + ", ".join(f"m.c_{n} AS c_{n}{sb}" for n, _ in cols_b) + f" FROM ({sql_b}) AS m",
            )
        )

        def inner_of(text: str) -> str:
            for n in sorted(b_names, key=len, reverse=True):
                text = re.sub(rf"\bt\.c_{re.escape(n)}\b", f"j.c_{n}", text)
            return text

        test = inner_of(" AND ".join(f"({self.x(c)})" for c in filters))
        parts = [
            f"(SELECT {inner_of(self.agg(a, 0))} FROM {b_rel} AS j WHERE {test}) AS c_{n}"
            for n, a in group.items
        ]
        each = f"s_{step.name}__xp"
        self.ctes.append((each, f"SELECT {', '.join(parts)} FROM {a_rel} AS t"))
        whole = [f"{_PARTS[a.fn].format(f't.c_{n}')} AS c_{n}" for n, a in group.items]
        name = f"s_{step.name}__{at + 1}"
        self.ctes.append((name, f"SELECT {', '.join(whole)} FROM {each} AS t"))
        return name, group.out, at + 2

    def paired(self, step, filters: list, group: Op, members: list) -> str | None:
        """A cross of a step with itself kept by equal columns K on both sides, conditions on one
        side, and comparisons of the place columns of the two sides, grouped on those place
        columns with a count: each pair of rows with the same K is counted once, so the count for
        each written pair of places is the sum over K of the rows of one side at the one place
        times the rows of the other side at the other; a group exists where that count is above 0.
        Every row of a table is at a permitted place, so the written places are every value."""
        (ma, sa, _, cols_a, _), (mb, sb, _, cols_b, _) = members
        if ma.kind != "step" or mb.kind != "step" or ma.name != mb.name or sa == sb:
            return None
        if len(group.items) != 1 or any(
            a.fn != "count" or a.arg is not None or a.cond is not None for _, a in group.items
        ):
            return None
        area = self.cat.role("area").name
        names = {n for n, _ in cols_a}
        root = self.ancestors(ma)[-1]
        chain = self.ops_from(ma, root)
        if root.kind != "table" or root.name != ROWS or area not in names or chain is None:
            return None
        if any(o.kind == "derive" and area in dict(o.items) for o in chain):
            return None
        sides = {f"{n}{sa}": ("a", n) for n in names} | {f"{n}{sb}": ("b", n) for n in names}
        placed = {f"{area}{sa}": "a", f"{area}{sb}": "b"}
        if not set(group.columns) <= set(placed):
            return None
        keys: list[str] = []
        one: dict[str, list[X]] = {"a": [], "b": []}
        written: list[X] = []
        for part in (c for f in filters for c in _conjuncts(f)):
            used = _names(part)
            if any(u not in sides for u in used):
                return None
            which = {sides[u][0] for u in used}
            if part.op == "eq" and all(isinstance(x, X) and x.op == "col" for x in part.args):
                ends = {sides[x.args[0]] for x in part.args}
                column = sides[part.args[0].args[0]][1]
                if ends == {("a", column), ("b", column)} and column != area:
                    keys.append(column)
                    continue
            if set(used) <= set(group.columns):
                written.append(part)
                continue
            if len(which) == 1 and not set(used) & set(placed):
                one[which.pop()].append(part)
                continue
            return None
        if not keys:
            return None
        places = (
            self.cat.release.detail.permitted_areas
            if isinstance(self.cat.release, RelatedRelease)
            else self.cat.release.permitted_areas
        )
        grouped = [c for c in group.columns]
        combos: list[dict[str, str]] = [{}]
        for c in grouped:
            combos = [dict(v, **{c: p}) for v in combos for p in places]
        if not combos or len(combos) > WRITTEN_VALUES:
            return None
        ((count_name, _),) = group.items
        branches = []
        for values in combos:

            def own(part: X, side: str) -> str:
                text = self.x(part)
                for n in sorted(names, key=len, reverse=True):
                    text = re.sub(rf"\bt\.c_{re.escape(n + (sa if side == 'a' else sb))}\b", f"t.c_{n}", text)
                return text

            tests = {side: [own(c, side) for c in one[side]] for side in ("a", "b")}
            for c, v in values.items():
                tests[placed[c]].append(f"t.c_{area} = {_quote(v)}")
            counts = [
                f"COUNT(CASE WHEN {' AND '.join(tests[side]) or '1 = 1'} THEN 1 END) AS c_{side}"
                for side in ("a", "b")
            ]
            present = " AND ".join(f"t.c_{k} IS NOT NULL" for k in dict.fromkeys(keys))
            per_key = (
                f"SELECT {', '.join(counts)} FROM s_{ma.name} AS t WHERE {present} "
                f"GROUP BY {', '.join(f't.c_{k}' for k in dict.fromkeys(keys))}"
            )
            said = " AND ".join(["g.c_n > 0"] + [self.x(w) for w in written])
            for c, v in values.items():
                said = re.sub(rf"\bt\.c_{re.escape(c)}\b", _quote(v), said)
            cols = [f"{_quote(values[c])} AS c_{c}" for c in grouped] + [f"g.c_n AS c_{count_name}"]
            total = f"SELECT SUM(k.c_a * k.c_b) AS c_n FROM ({per_key}) AS k"
            branches.append(f"SELECT {', '.join(cols)} FROM ({total}) AS g WHERE {said}")
        name = f"s_{step.name}__pairs"
        self.ctes.append((name, " UNION ALL ".join(branches)))
        return name

    def table(self, name: str) -> str:
        cat = self.cat
        r = cat.release
        event = r.detail if isinstance(r, RelatedRelease) else r
        i, k, d, status, units, cents, note, area, flag = event.fields
        texts = [f for f in self.plan.text_fields if f == note]
        places = ", ".join(_quote(p) for p in event.permitted_areas)
        detail = [i, k, d, status, units, cents, area, flag, *texts]
        if not isinstance(r, RelatedRelease):
            cols = ", ".join(f"{c} AS c_{c}" for c in detail)
            return f"SELECT {cols} FROM {self.d.table(event.table)} WHERE {area} IN ({places})"
        pk, opened, budget, region = r.parent_fields
        zones = ", ".join(_quote(z) for z in r.permitted_zones)
        parent = self.d.table(r.parent_table)
        if name == PARENTS:
            entity = cat.role("entity").name
            return (
                f"SELECT {pk} AS c_{entity}, {opened} AS c_{opened}, {budget} AS c_{budget}, "
                f"{region} AS c_{region} "
                f"FROM {parent} WHERE {region} IN ({zones})"
            )
        assert name == ROWS
        cols = ", ".join(
            [*(f"x.{c} AS c_{c}" for c in detail), *(f"p.{c} AS c_{c}" for c in (opened, budget, region))]
        )
        return (
            f"SELECT {cols} FROM {self.d.table(event.table)} AS x JOIN {parent} AS p ON x.{k} = p.{pk} "
            f"WHERE x.{area} IN ({places}) AND p.{region} IN ({zones})"
        )

    def periods(self, src: Source, step: str) -> str:
        unit = src.name
        if isinstance(src.low, date) and isinstance(src.high, date):
            days = periods(unit, src.low, src.high)
            if not days:
                return (
                    "SELECT " + ", ".join(f"NULL AS c_{n}" for n, _ in period_columns(unit)) + " WHERE 1 = 0"
                )
            if len(days) <= WRITTEN_PERIODS:
                rows = [self.period_row(unit, self.d.day(day)) for day in days]
                return " UNION ALL ".join(f"SELECT {row}" for row in rows)
            # A longer list is generated from its first and last period.
            start, stop = self.d.day(days[0]), self.d.day(days[-1])
        else:
            low, high = self.bound(src.low), self.bound(src.high)
            start, stop = self.start(low, unit), self.start(high, unit)
        if self.d.policy:
            return self.sequence(unit, start, stop)

        def advance(n: str) -> str:
            if unit == "day":
                return self.d.add_days(start, n)
            if unit == "week":
                return self.d.add_days(start, f"7 * {n}")
            times = {"month": "", "quarter": "3 * ", "year": "12 * "}[unit]
            return self.d.add_months_to_first(start, f"{times}{n}")

        name = f"s_{step}__p"
        self.ctes += self.d.series(name, start, stop, advance)
        self.recursive = self.recursive or self.d.recursive
        return f"SELECT {self.period_row(unit, 'z.c_period')} FROM {name} AS z"

    def sequence(self, unit: str, start: str, stop: str) -> str:
        """The periods from the one that starts on `start` to the one that starts on `stop`, both
        included, as a sequence of days; none where either is undefined or `stop` comes first.
        More than MAX_PERIODS of them is an error, as in the plan's meaning: Trino raises for a
        sequence that long."""
        step = {
            "day": "INTERVAL '1' DAY",
            "week": "INTERVAL '7' DAY",
            "month": "INTERVAL '1' MONTH",
            "quarter": "INTERVAL '3' MONTH",
            "year": "INTERVAL '1' YEAR",
        }[unit]
        # Never backwards: from `start` to `start` at least, the days after `stop` left out after.
        end = self.d.greatest(start, stop)
        days = f"UNNEST(SEQUENCE({start}, {end}, {step})) AS z(c_period)"
        return f"SELECT {self.period_row(unit, 'z.c_period')} FROM {days} WHERE z.c_period <= {stop}"

    def bound(self, bound: object) -> str:
        if isinstance(bound, date):
            return self.d.day(bound)
        assert isinstance(bound, tuple)
        return f"(SELECT v.c_{bound[1]} FROM s_{bound[0]} AS v)"

    def start(self, d: str, unit: str) -> str:
        if unit == "day":
            return d
        if unit == "week":
            return self.d.add_days(d, f"1 - {self.d.weekday(d)}")
        first = self.d.month_start(d)
        if unit == "month":
            return first
        month = self.d.part(d, "month")
        back = f"0 - (({month} - 1) % 3)" if unit == "quarter" else f"1 - {month}"
        return self.d.add_months_to_first(first, back)

    def period_row(self, unit: str, day: str) -> str:
        return ", ".join(f"{e} AS c_{n}" for e, n in self.period_cells(unit, day))

    def period_cells(self, unit: str, day: str) -> list[tuple[str, str]]:
        return [(day, "period"), *((self.fn_part(name, day), name) for name, _ in period_columns(unit)[1:])]

    # --- operations ---------------------------------------------------------------------------
    def op(self, op: Op, current: str, cols: tuple, name: str) -> str:
        listed = _list(cols)
        if op.kind == "filter":
            assert op.cond is not None
            self.ctes.append((name, f"SELECT {listed} FROM {current} AS t WHERE {self.x(op.cond)}"))
            return name
        if op.kind == "derive":
            known = list(cols)
            for at, (col, e) in enumerate(op.items):
                part = f"{name}d{at}"
                self.ctes.append((part, f"SELECT {_list(known)}, {self.x(e)} AS c_{col} FROM {current} AS t"))
                known.append((col, e.kind))
                current = part
            return current
        if op.kind == "group":
            return self.group(op, current, cols, name)
        if op.kind == "join":
            return self.join(op, current, cols, name)
        if op.kind == "order":
            number = f"ROW_NUMBER() OVER (ORDER BY {self.order(op.order)}) AS rn"
            inner = f"SELECT {listed}, {number} FROM {current} AS t"
            kept = f"t.rn > {op.skip} AND t.rn <= {op.skip + op.take}"
            self.ctes.append((name, f"SELECT {listed} FROM ({inner}) AS t WHERE {kept}"))
            return name
        if op.kind == "window":
            known = list(cols)
            for at, (col, w) in enumerate(op.items):
                part = f"{name}w{at}"
                self.ctes.append(
                    (part, f"SELECT {_list(known)}, {self.window(w)} AS c_{col} FROM {current} AS t")
                )
                known.append((col, w.kind))
                current = part
            return current
        if op.kind == "distinct":
            if self.d.policy:
                # One row per combination of the columns: a grouping on all of them.
                group = ", ".join(f"t.c_{n}" for n, _ in op.out)
                self.ctes.append((name, f"SELECT {_list(op.out)} FROM {current} AS t GROUP BY {group}"))
            else:
                self.ctes.append((name, f"SELECT DISTINCT {_list(op.out)} FROM {current} AS t"))
            return name
        assert op.kind == "set"
        if self.d.policy and op.join != "union":
            raise PolicyRefused(
                f"op:set.{op.join}",
                "the read policy reads the rows two steps share as a join of a table with itself",
            )
        word = {"union": "UNION", "intersect": "INTERSECT", "except": "EXCEPT"}[op.join]
        mine = f"SELECT {listed} FROM {current} AS t"
        theirs = f"SELECT {listed} FROM s_{op.step} AS t"
        self.ctes.append((name, f"{mine} {word} {theirs}"))
        return name

    def group(self, op: Op, current: str, cols: tuple, name: str) -> str:
        partition = [f"t.c_{c}" for c in op.columns]
        ranks = []
        select = [f"t.c_{c} AS c_{c}" for c in op.columns]
        for at, (col, a) in enumerate(op.items):
            if a.fn in ("first", "last"):
                test = f"CASE WHEN {self.x(a.cond)} THEN 1 ELSE 0 END" if a.cond is not None else "1"
                order = (
                    a.order
                    if a.fn == "first"
                    else tuple((c, "desc" if d == "asc" else "asc") for c, d in a.order)
                )
                over = ", ".join([*partition, test])
                ranks.append(
                    f"ROW_NUMBER() OVER (PARTITION BY {over} ORDER BY {self.order(order)}) AS rn_{at}"
                )
            select.append(f"{self.agg(a, at)} AS c_{col}")
        if ranks:
            ranked = f"{name}r"
            self.ctes.append((ranked, f"SELECT {_list(cols)}, {', '.join(ranks)} FROM {current} AS t"))
            current = ranked
        sql = f"SELECT {', '.join(select)} FROM {current} AS t"
        if op.columns:
            sql += " GROUP BY " + ", ".join(partition)
        self.ctes.append((name, sql))
        return name

    def agg(self, a: Agg, at: int) -> str:
        c = self.x(a.cond) if a.cond is not None else None
        if a.fn == "count":
            return "COUNT(*)" if c is None else f"COUNT(CASE WHEN {c} THEN 1 END)"
        if a.fn == "any":
            return f"(COUNT(CASE WHEN {c} THEN 1 END) > 0)"
        if a.fn == "all":
            return f"(COUNT(CASE WHEN {c} THEN 1 END) = COUNT(*))"
        assert a.arg is not None
        e = self.x(a.arg)
        if a.fn in ("first", "last"):
            hit = f"t.rn_{at} = 1" + (f" AND {c}" if c is not None else "")
            return f"MAX(CASE WHEN {hit} THEN {e} END)"
        inner = f"CASE WHEN {c} THEN {e} END" if c is not None else e
        if a.fn == "sum":
            return f"COALESCE(SUM({inner}), 0)"
        if a.fn == "avg":
            return f"AVG(CAST({inner} AS {self.d.double}))"
        if a.fn == "count_distinct":
            return f"COUNT(DISTINCT {inner})"
        return f"{a.fn.upper()}({inner})"

    def join(self, op: Op, current: str, cols: tuple, name: str) -> str:
        listed = _list(cols)
        tests = [f"t.c_{m} = j.c_{t}" for m, t in op.pairs]
        if op.cond is not None:
            tests.append(self.x(op.cond))
        on = " AND ".join(tests) or "1 = 1"
        other = f"s_{op.step}"
        theirs = self.origins[op.step]
        ties = [self.tie(self.origin.get(m), theirs.get(t)) for m, t in op.pairs]
        if "other" in ties:
            if self.d.policy:
                windowed = self.per_group(op, cols, name)
                if windowed is not None:
                    return windowed
            # Otherwise the join stays a join, or a test that a matching row exists: the read
            # policy admits it where the other step is grouped on the columns it is matched on.
        elif "approved" not in ties:
            # No pair along the approved relationship: the join is written by its meaning, over
            # the rows both steps read where they read the same rows (values derived from one
            # column of the release are that column to the read policy), else as a lookup into the
            # other step or a test that a matching row exists there.
            if self.d.policy and ties:
                windowed = self.per_group(op, cols, name)
                if windowed is not None:
                    return windowed
            return self.lookup(op, current, cols, name, on)
        if op.join in ("inner", "left"):
            word = "JOIN" if op.join == "inner" else "LEFT JOIN"
            added = ", ".join(f"j.c_{n} AS c_{n}" for n, _ in op.added)
            select = listed + (f", {added}" if added else "")
            self.ctes.append((name, f"SELECT {select} FROM {current} AS t {word} {other} AS j ON {on}"))
            return name
        exists = f"EXISTS (SELECT 1 FROM {other} AS j WHERE {on})"
        if op.join == "semi":
            sql = f"SELECT {listed} FROM {current} AS t WHERE {exists}"
        elif op.join == "anti":
            sql = f"SELECT {listed} FROM {current} AS t WHERE NOT {exists}"
        else:
            mark = f"CASE WHEN {exists} THEN TRUE ELSE FALSE END AS c_{op.mark}"
            sql = f"SELECT {listed}, {mark} FROM {current} AS t"
        self.ctes.append((name, sql))
        return name

    def per_group(self, op: Op, cols: tuple, name: str) -> str | None:
        """A join of a step to another step read from the same rows, written over those rows, or
        None where the join is not of that kind.

        The kind: both steps read, back through the steps they read one after the other, one same
        source; this step has since only kept rows, added values and kept the first rows of an
        order; the join has no further condition. The other step is then one of two kinds over
        that source, each written as a flag on every row of it, with the other step's values:

            a grouping by columns K of the source, the join on K and maybe on values of the group:
            the source's rows the other step keeps before grouping (by filters and by joins of the
            same kind) form the groups; each aggregate of a group is the same aggregate over the
            window of the row's values of K, counting only those rows; the group exists where it
            has such a row and a defined K, is kept after grouping where its later filters hold,
            and is among the first groups of an order (that ends with K) by its dense rank among
            the kept groups; a further pair is an equality on the row;

            a choice of rows of the source, the join on a key of the source and maybe on values of
            the rows: the row is chosen where the other step keeps it (by filters and by joins of
            the same kind) and is among the first rows of its order, by its position among the
            kept rows; a further pair is an equality on the row.

        This step's own operations from the source are then applied again over the rows with those
        flags and values. A row whose join columns hold an undefined value matches nothing, as an
        equality fails on it."""
        step, _ = self.here
        mine = step.ops[: self.at - 1]
        bases = self.ancestors(step.source)
        theirs = self.ancestors(self.steps[op.step].source, op.step)
        base = next((b for b in theirs if b in bases), None)
        if base is None or base.kind == "cross":
            return None
        before_mine = self.ops_from(step.source, base)
        if before_mine is None:
            return None
        mine_all = [*before_mine, *mine]
        if any(o.kind not in ("filter", "derive", "order") for o in mine_all):
            return None
        mark = len(self.ctes)
        sql_base, base_cols = self.base_relation(base, name)
        base_names = {n for n, _ in base_cols}
        derived_mine = {n: e for o in mine_all if o.kind == "derive" for n, e in o.items}
        taken = base_names | {n for n, _ in cols} | set(derived_mine) | {n for n, _ in self.here[1]}
        changed = set(derived_mine)
        reusable = {k: e for k, e in derived_mine.items() if set(_names(e)) <= base_names - changed}
        state = _Member(sql_base, list(base_cols), set(taken), base_names, reusable, set())
        found = self.member(op.step, op.pairs, base, state, name, derived_mine, top=True, cond=op.cond)
        if found is None:
            del self.ctes[mark:]
            return None
        hit, _ = found
        shared = state.shared
        extra = [c for c in state.known if c[0] not in base_names]
        current = state.current
        # This step's own operations from the source, again, over the rows with the flags and the
        # values; a key both steps derive is there already, with the same value.
        here = list(base_cols)
        for at_m, o in enumerate(mine_all, 1):
            if o.kind == "derive" and shared:
                kept_items = tuple((n, e) for n, e in o.items if n not in shared)
                if not kept_items:
                    here = list(o.out)
                    continue
                o = replace(o, items=kept_items)
            names = {n for n, _ in here}
            current = self.op(
                o, current, (*here, *(c for c in extra if c[0] not in names)), f"{name}gr{at_m}"
            )
            here = list(o.out)
        listed = _list(cols)
        if op.join in ("left", "inner"):
            added = "".join(f", CASE WHEN {hit} THEN t.c_{n} END AS c_{n}" for n, _ in op.added)
            sql = f"SELECT {listed}{added} FROM {current} AS t"
            if op.join == "inner":
                sql += f" WHERE {hit}"
        elif op.join == "semi":
            sql = f"SELECT {listed} FROM {current} AS t WHERE {hit}"
        elif op.join == "anti":
            sql = f"SELECT {listed} FROM {current} AS t WHERE NOT {hit}"
        else:
            sql = f"SELECT {listed}, {hit} AS c_{op.mark} FROM {current} AS t"
        self.ctes.append((name, sql))
        return name

    def ancestors(self, src: Source, start: str = "") -> list[Source]:
        """The sources a step reads, back through the steps it reads one after the other: with
        `start`, from that step's own source; the step itself first where it is named."""
        out = [Source("step", start)] if start else []
        while True:
            out.append(src)
            if src.kind != "step":
                return out
            src = self.steps[src.name].source

    def ops_from(self, src: Source, base: Source) -> list[Op] | None:
        """The operations from `base` to the end of the step `src` reads, or None."""
        ops: list[Op] = []
        while src != base and not (src.kind == base.kind == "step" and src.name == base.name):
            if src.kind != "step":
                return None
            step = self.steps[src.name]
            ops = [*step.ops, *ops]
            src = step.source
        return ops

    def base_relation(self, base: Source, name: str) -> tuple[str, tuple]:
        if base.kind == "step":
            return f"s_{base.name}", self.steps[base.name].out
        sql, cols = self.source(base, f"{name}b")
        self.ctes.append((f"{name}b", sql))
        return f"{name}b", cols

    def member(
        self,
        step_name: str,
        pairs: tuple,
        base: Source,
        st: _Member,
        name: str,
        derived_mine: dict,
        top: bool,
        cond: X | None = None,
    ) -> tuple[str, set[str]] | None:
        """Adds to `st` the flag of each source row's match in `step_name` on `pairs`, and the
        values the step adds; returns the test of the match and the keys shared with this step."""
        ops = self.ops_from(Source("step", step_name), base)
        if ops is None:
            return None
        # Distinct rows are one row per combination of their columns: a grouping with no value.
        ops = [replace(o, kind="group", items=()) if o.kind == "distinct" else o for o in ops]
        at = next((i for i, o in enumerate(ops) if o.kind == "group"), None)
        n = self.fresh()
        before = ops if at is None else ops[:at]
        kept = self.keep(before, base, st, f"{name}m{n}")
        if kept is None:
            return None
        if cond is not None:
            if at is not None or any(o.kind == "order" for o in ops):
                return None
            return self.span(ops, pairs, cond, kept, base, st, f"{name}m{n}", n, derived_mine)
        if at is None:
            return self.chosen(ops, pairs, kept, base, st, f"{name}m{n}", n, derived_mine)
        group, after = ops[at], ops[at + 1 :]
        if not group.columns or any(o.kind not in ("filter", "derive", "order") for o in after):
            return None
        if sum(o.kind == "order" for o in after) > 1:
            return None
        keys = group.columns
        if any(o.kind == "order" and not set(keys) <= {c for c, _ in o.order} for o in after):
            return None
        if any(a.fn not in ("count", "sum", "avg", "min", "max", "any", "all") for _, a in group.items):
            return None
        derived_theirs = {k: e for o in before if o.kind == "derive" for k, e in o.items}
        changed = set(derived_mine) | set(derived_theirs)
        unchanged = {k for k in keys if k in st.base and k not in changed}
        if set(keys) - unchanged - st.shared:
            return None
        on_keys = {(k, k) for k in keys}
        if not on_keys <= set(pairs) or any(t in keys for _, t in set(pairs) - on_keys):
            return None
        further = sorted(set(pairs) - on_keys)
        names = [k for k, _ in group.items] + [k for o in after if o.kind == "derive" for k, _ in o.items]
        if not self.fresh_names(names, st):
            return None
        partition = ", ".join(f"t.c_{k}" for k in keys)
        over = f"OVER (PARTITION BY {partition})"
        windows = [f"COUNT(CASE WHEN {kept} THEN 1 END) {over} AS c_zmatch{n}"]
        for k, a in group.items:
            test = kept + (f" AND {self.x(a.cond)}" if a.cond is not None else "")
            if a.fn in ("count", "any", "all"):
                hits = f"COUNT(CASE WHEN {test} THEN 1 END) {over}"
                value = {
                    "count": hits,
                    "any": f"({hits} > 0)",
                    "all": f"({hits} = COUNT(CASE WHEN {kept} THEN 1 END) {over})",
                }[a.fn]
            else:
                assert a.arg is not None
                inner = f"CASE WHEN {test} THEN {self.x(a.arg)} END"
                if a.fn == "sum":
                    value = f"COALESCE(SUM({inner}) {over}, 0)"
                elif a.fn == "avg":
                    value = f"AVG(CAST({inner} AS {self.d.double})) {over}"
                else:
                    value = f"{a.fn.upper()}({inner}) {over}"
            windows.append(f"{value} AS c_{k}")
        self.add(st, f"{name}m{n}w", windows, [(f"zmatch{n}", "int"), *((k, a.kind) for k, a in group.items)])
        match = " AND ".join([f"t.c_zmatch{n} > 0", *(f"t.c_{k} IS NOT NULL" for k in keys)])
        match = self.after(after, match, st, f"{name}m{n}a", n)
        tests = [f"t.c_{m} = t.c_{t}" for m, t in further]
        hit = self.flag([match, *tests], st, f"{name}m{n}g", n)
        return hit, st.shared

    def chosen(
        self,
        ops: list[Op],
        pairs: tuple,
        kept: str,
        base: Source,
        st: _Member,
        name: str,
        n: int,
        derived_mine: dict,
    ) -> tuple[str, set[str]] | None:
        """The flag of a source row that a step without a grouping keeps, matched on a key of the
        source."""
        if sum(o.kind == "order" for o in ops) > 1:
            return None
        keys = self.steps[base.name].keys if base.kind == "step" else base.keys
        changed = {k for o in ops if o.kind == "derive" for k, _ in o.items} | set(derived_mine)
        mine = {m for m, t in pairs if m == t}
        key = next((k for k in keys if k and set(k) <= mine and not set(k) & changed), None)
        if key is None:
            return None
        further = sorted((m, t) for m, t in pairs if m != t or m not in key)
        if any(m == t and m not in st.base for m, t in further):
            return None
        at = next((i for i, o in enumerate(ops) if o.kind == "order"), None)
        match = kept
        if at is not None:
            o = ops[at]
            first = f"CASE WHEN {kept} THEN 0 ELSE 1 END"
            rank = f"ROW_NUMBER() OVER (ORDER BY {first}, {self.order(o.order)})"
            self.add(st, f"{name}o", [f"{rank} AS c_zrank{n}"], [(f"zrank{n}", "int")])
            match = f"{kept} AND t.c_zrank{n} > {o.skip} AND t.c_zrank{n} <= {o.skip + o.take}"
            rest = self.keep(ops[at + 1 :], base, st, f"{name}p")
            if rest is None:
                return None
            match = f"{match} AND {rest}"
        tests = [f"t.c_{m} = t.c_{t}" for m, t in further]
        return self.flag([match, *tests], st, f"{name}g", n), set()

    def span(
        self,
        ops: list[Op],
        pairs: tuple,
        cond: X,
        kept: str,
        base: Source,
        st: _Member,
        name: str,
        n: int,
        derived_mine: dict,
    ) -> tuple[str, set[str]] | None:
        """The flag of a source row that a step without a grouping keeps on the same columns K
        (each to itself) with a condition that bounds the other row's day from this row's day:
        among the rows of the same K, those the step keeps whose day lies within those bounds, as
        a frame of days over the window of K. Parts of the condition on the other row alone keep
        the other rows, parts on this row alone keep this row, and a test that the two rows differ
        on a column that names a row leaves this row out of the frame."""
        derived_theirs = {k: e for o in ops if o.kind == "derive" for k, e in o.items}
        changed = set(derived_mine) | set(derived_theirs)
        plain = st.base - changed
        # A derived value counts as a day only where it reads columns neither step changes.
        mine_days = {k: e for k, e in derived_mine.items() if set(_names(e)) <= plain}
        their_days = {k: e for k, e in derived_theirs.items() if set(_names(e)) <= plain}
        keys = [m for m, t in pairs]
        if any(m != t or m not in st.base or m in changed for m, t in pairs) or not keys:
            return None
        lower: int | None = None
        upper: int | None = None
        day = ""
        theirs_only: list[X] = []
        mine_only: list[X] = []
        apart: list[str] = []
        for part in _conjuncts(cond):
            sides = _sides(part)
            if sides == {"their"}:
                if not set(_names(_their_as_mine(part))) <= plain:
                    return None
                theirs_only.append(_their_as_mine(part))
                continue
            if sides == {"mine"}:
                if not set(_names(part)) <= plain:
                    return None
                mine_only.append(part)
                continue
            if part.op == "ne" and all(a.op in ("col", "their") for a in part.args):
                a, b = part.args
                if a.args[0] == b.args[0] and a.args[0] in st.base and a.args[0] not in changed:
                    apart.append(a.args[0])
                    continue
                return None
            found = _day_bounds(part, mine_days, their_days)
            if found is None:
                return None
            column, low, high = found
            if day and column != day or column not in st.base or column in changed:
                return None
            day = column
            lower = low if lower is None else (lower if low is None else max(lower, low))
            upper = high if upper is None else (upper if high is None else min(upper, high))
        if not day:
            return None
        if any(name_ not in self.row_keys(base) for name_ in apart):
            return None
        if theirs_only:
            tests_b = " AND ".join(f"({self.x(c)})" for c in theirs_only)
            kept = f"(CASE WHEN {kept} AND {tests_b} THEN TRUE ELSE FALSE END)"
        epoch = self.d.day(date(1970, 1, 1))
        self.add(
            st,
            f"{name}z",
            [f"{self.d.days_between(epoch, f't.c_{day}')} AS c_zday{n}"],
            [(f"zday{n}", "int")],
        )

        def edge(offset: int | None, unbounded: str) -> str:
            if offset is None:
                return unbounded
            if offset == 0:
                return "CURRENT ROW"
            return f"{-offset} PRECEDING" if offset < 0 else f"{offset} FOLLOWING"

        tests = [f"t.c_{k} IS NOT NULL" for k in keys] + [f"t.c_zday{n} IS NOT NULL"]
        if lower is not None and upper is not None and lower > upper:
            tests.append("FALSE")
        else:
            frame = (
                f"RANGE BETWEEN {edge(lower, 'UNBOUNDED PRECEDING')} AND {edge(upper, 'UNBOUNDED FOLLOWING')}"
            )
            over = f"OVER (PARTITION BY {', '.join(f't.c_{k}' for k in keys)} ORDER BY t.c_zday{n} {frame})"
            count = f"COUNT(CASE WHEN {kept} THEN 1 END) {over}"
            if apart and (lower is None or lower <= 0) and (upper is None or upper >= 0):
                # This row itself, where the other step keeps it, is no other row.
                count = f"({count} - CASE WHEN {kept} THEN 1 ELSE 0 END)"
            self.add(st, f"{name}c", [f"{count} AS c_zspan{n}"], [(f"zspan{n}", "int")])
            tests.append(f"t.c_zspan{n} > 0")
        hit = self.flag(tests, st, f"{name}g", n)
        if mine_only:
            tests_a = " AND ".join(f"({self.x(c)})" for c in mine_only)
            hit = f"(CASE WHEN {hit} AND {tests_a} THEN TRUE ELSE FALSE END)"
        return hit, set()

    def row_keys(self, base: Source) -> set[str]:
        """The column that names a row of the table `base` reads; none for any other source."""
        if base.kind != "table":
            return set()
        if base.name == PARENTS:
            return {self.cat.role("entity").name}
        r = self.cat.release
        event = r.detail if isinstance(r, RelatedRelease) else r
        return {event.fields[0]}

    def keep(self, ops: list[Op], base: Source, st: _Member, name: str) -> str | None:
        """The test that a source row is kept by filters, values and joins of the same kind
        (`ops`, up to a grouping or an order), with the values added to `st`; None where an
        operation is of another kind."""
        kept: list[str] = []
        for at, o in enumerate(ops):
            if o.kind in ("group", "order"):
                break
            if o.kind == "filter":
                assert o.cond is not None
                kept.append(f"({self.x(o.cond)})")
            elif o.kind == "derive":
                for k, e in o.items:
                    if st.mine.get(k) == e:
                        # The same value this step derives: one column for both.
                        if k not in st.shared:
                            st.shared.add(k)
                            self.add(st, f"{name}d{at}{k}", [f"{self.x(e)} AS c_{k}"], [(k, e.kind)])
                        continue
                    if not self.fresh_names([k], st):
                        return None
                    self.add(st, f"{name}d{at}{k}", [f"{self.x(e)} AS c_{k}"], [(k, e.kind)])
            elif o.kind == "join" and o.join in ("semi", "anti", "mark") and o.cond is None:
                inner = self.member(o.step, o.pairs, base, st, name, {}, top=False)
                if inner is None:
                    return None
                hit, _ = inner
                if o.join == "semi":
                    kept.append(hit)
                elif o.join == "anti":
                    kept.append(f"NOT {hit}")
                else:
                    if not self.fresh_names([o.mark], st):
                        return None
                    self.add(st, f"{name}k{at}", [f"{hit} AS c_{o.mark}"], [(o.mark, "bool")])
            else:
                return None
        if not kept:
            return "TRUE"
        return f"(CASE WHEN {' AND '.join(kept)} THEN TRUE ELSE FALSE END)"

    def after(self, after: list[Op], match: str, st: _Member, name: str, n: int) -> str:
        for at, o in enumerate(after):
            if o.kind == "filter":
                assert o.cond is not None
                match += f" AND {self.x(o.cond)}"
            elif o.kind == "order":
                first = f"CASE WHEN {match} THEN 0 ELSE 1 END"
                rank = f"DENSE_RANK() OVER (ORDER BY {first}, {self.order(o.order)})"
                self.add(st, f"{name}o", [f"{rank} AS c_zrank{n}"], [(f"zrank{n}", "int")])
                match = f"{match} AND t.c_zrank{n} > {o.skip} AND t.c_zrank{n} <= {o.skip + o.take}"
            else:
                for k, e in o.items:
                    self.add(st, f"{name}{at}{k}", [f"{self.x(e)} AS c_{k}"], [(k, e.kind)])
        return match

    def flag(self, tests: list[str], st: _Member, name: str, n: int) -> str:
        self.add(
            st,
            name,
            [f"(CASE WHEN {' AND '.join(tests)} THEN TRUE ELSE FALSE END) AS c_zg{n}"],
            [(f"zg{n}", "bool")],
        )
        return f"t.c_zg{n}"

    def add(self, st: _Member, name: str, values: list[str], cols: list[tuple[str, str]]) -> None:
        self.ctes.append((name, f"SELECT {_list(st.known)}, {', '.join(values)} FROM {st.current} AS t"))
        st.known += cols
        st.current = name

    def fresh_names(self, names: list[str], st: _Member) -> bool:
        if len(set(names)) != len(names) or set(names) & st.taken:
            return False
        st.taken |= set(names)
        return True

    def fresh(self) -> int:
        self.count += 1
        return self.count

    def lookup(self, op: Op, current: str, cols: tuple, name: str, on: str) -> str:
        """A join with no pair along an approved relationship. A left join to a step unique on its
        columns adds, per column, the value of the one matching row or nothing; an inner join keeps
        only the rows with a matching row as well."""
        listed = _list(cols)
        other = f"s_{op.step}"
        where = f" WHERE {on}" if on != "1 = 1" else ""
        exists = f"EXISTS (SELECT 1 FROM {other} AS j{where})"
        if op.join in ("inner", "left"):
            added = "".join(f", (SELECT j.c_{n} FROM {other} AS j{where}) AS c_{n}" for n, _ in op.added)
            sql = f"SELECT {listed}{added} FROM {current} AS t"
            if op.join == "inner":
                sql += f" WHERE {exists}"
        elif op.join == "semi":
            sql = f"SELECT {listed} FROM {current} AS t WHERE {exists}"
        elif op.join == "anti":
            sql = f"SELECT {listed} FROM {current} AS t WHERE NOT {exists}"
        else:
            mark = f"CASE WHEN {exists} THEN TRUE ELSE FALSE END AS c_{op.mark}"
            sql = f"SELECT {listed}, {mark} FROM {current} AS t"
        self.ctes.append((name, sql))
        return name

    def tie(self, mine: Origin, theirs: Origin) -> str:
        """What a pair of join columns ties: "approved" for the two ends of the approved
        relationship, "other" for two columns of the release's tables that none ties, "free" where
        a side is no column of a table."""
        if mine is None or theirs is None:
            return "free"
        return "approved" if {mine, theirs} in self.approved() else "other"

    def approved(self) -> list[set[tuple[str, str]]]:
        r = self.cat.release
        if not isinstance(r, RelatedRelease):
            return []
        key = r.detail.fields[1]
        return [{(r.detail.table, key), (r.parent_table, r.parent_fields[0])}]

    # --- where columns come from --------------------------------------------------------------
    def source_origins(self, src: Source) -> dict[str, Origin]:
        if src.kind == "step":
            return dict(self.origins[src.name])
        if src.kind == "table":
            r = self.cat.release
            event = r.detail if isinstance(r, RelatedRelease) else r
            own: dict[str, Origin] = {c: (event.table, c) for c in event.fields}
            if not isinstance(r, RelatedRelease):
                return own
            pk, opened, budget, region = r.parent_fields
            parent = {c: (r.parent_table, c) for c in (opened, budget, region)}
            if src.name == PARENTS:
                return {self.cat.role("entity").name: (r.parent_table, pk), **parent}
            return {**own, **parent}
        if src.kind == "cross":
            out: dict[str, Origin] = {}
            for member, suffix in src.members:
                for n, o in self.source_origins(member).items():
                    out[f"{n}{suffix}"] = o
            return out
        return {}

    def carry(self, op: Op) -> None:
        """The origins of the columns after an operation."""
        known = self.origin
        if op.kind == "derive":
            for n, e in op.items:
                known[n] = known.get(e.args[0]) if e.op == "col" else None
        elif op.kind == "group":
            self.origin = {c: known.get(c) for c in op.columns}
        elif op.kind == "join" and op.join in ("inner", "left"):
            theirs = self.origins[op.step]
            for n, _ in op.added:
                known[n] = theirs.get(n)
        elif op.kind == "window":
            for n, _ in op.items:
                known[n] = None
        elif op.kind == "join" and op.mark:
            known[op.mark] = None

    def written_rows(self, src: Source) -> list[list[tuple[str, str]]] | None:
        """The rows of a source as written values, each a list of (value, column), where every one
        of its members is written: a list, or periods between two written days."""
        if src.kind == "list":
            column = src.out[0][0]
            values = {
                "places": self.cat.places,
                "regions": self.cat.regions,
                "states": tuple(code for _, code in self.cat.states),
            }[src.name]
            return [[(_quote(v), column)] for v in values]
        if src.kind == "periods" and isinstance(src.low, date) and isinstance(src.high, date):
            days = periods(src.name, src.low, src.high)
            return [self.period_cells(src.name, self.d.day(day)) for day in days]
        if src.kind != "cross":
            return None
        (left, a), (right, b) = src.members
        first, second = self.written_rows(left), self.written_rows(right)
        if first is None or second is None:
            return None
        return [
            [(e, f"{n}{a}") for e, n in x] + [(e, f"{n}{b}") for e, n in y] for x in first for y in second
        ]

    def window(self, w: Win) -> str:
        over = []
        if w.per:
            over.append("PARTITION BY " + ", ".join(f"t.c_{c}" for c in w.per))
        if w.order:
            over.append("ORDER BY " + self.order(w.order))
        if w.fn in ("first", "last"):
            over.append("ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING")
        elif w.fn in ("sum", "count", "min", "max", "avg") and w.order:
            if w.frame is None:
                over.append("ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW")
            elif w.frame == "before":
                over.append("ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING")
            else:
                over.append(f"ROWS BETWEEN {int(w.frame) - 1} PRECEDING AND CURRENT ROW")  # type: ignore[call-overload]
        spec = " ".join(over)
        if w.fn in ("row_number", "rank", "dense_rank"):
            return f"{w.fn.upper()}() OVER ({spec})"
        if w.fn == "count":
            return f"COUNT(*) OVER ({spec})"
        assert w.of is not None
        of = self.x(w.of)
        if w.fn in ("lag", "lead"):
            return f"{w.fn.upper()}({of}, {w.offset}) OVER ({spec})"
        if w.fn in ("first", "last"):
            return f"{w.fn.upper()}_VALUE({of}) OVER ({spec})"
        if w.fn == "avg":
            return f"AVG(CAST({of} AS {self.d.double})) OVER ({spec})"
        return f"{w.fn.upper()}({of}) OVER ({spec})"

    def order(self, order: tuple[tuple[str, str], ...]) -> str:
        return ", ".join(f"t.c_{c} {d.upper()} NULLS LAST" for c, d in order)

    # --- expressions --------------------------------------------------------------------------
    def x(self, x: X | None) -> str:
        assert x is not None
        d = self.d
        op = x.op
        if op == "lit":
            v = x.args[0]
            if isinstance(v, bool):
                return "TRUE" if v else "FALSE"
            if isinstance(v, int):
                return str(v) if v >= 0 else f"({v})"
            if isinstance(v, date):
                return d.day(v)
            assert isinstance(v, str)
            return _quote(v)
        if op == "col":
            return f"t.c_{x.args[0]}"
        if op == "their":
            return f"j.c_{x.args[0]}"
        a = [self.x(arg) for arg in x.args]
        if op in ("and", "or"):
            return "(" + f" {op.upper()} ".join(a) + ")"
        if op == "not":
            return f"(NOT {a[0]})"
        if op in _CMP:
            return f"({a[0]} {_CMP[op]} {a[1]})"
        if op == "in":
            return f"({a[0]} IN ({', '.join(a[1:])}))"
        if op == "between":
            return f"({a[0]} >= {a[1]} AND {a[0]} <= {a[2]})"
        if op == "is_undefined":
            return f"({a[0]} IS NULL)"
        if op in ("add", "sub"):
            if x.kind == DATE:
                return d.add_days(a[0], a[1] if op == "add" else f"0 - {a[1]}")
            return f"({a[0]} {'+' if op == 'add' else '-'} {a[1]})"
        if op == "mul":
            return f"({a[0]} * {a[1]})"
        if op in ("div", "percent"):
            times = " * 100" if op == "percent" else ""
            return self.mode(f"(CAST({a[0]} AS {d.double}){times} / NULLIF({a[1]}, 0))", x.param[0])
        if op == "round":
            return self.mode(f"CAST({a[0]} AS {d.double})", x.param[0])
        if op == "abs":
            return f"ABS({a[0]})"
        if op == "mod":
            return d.mod(a[0], a[1])
        if op == "least":
            return d.least(a[0], a[1])
        if op == "greatest":
            return d.greatest(a[0], a[1])
        if op == "if":
            otherwise = f"WHEN NOT {a[0]} THEN {a[2]}" if self.strict else f"ELSE {a[2]}"
            return f"CASE WHEN {a[0]} THEN {a[1]} {otherwise} END"
        if op == "coalesce":
            return f"COALESCE({a[0]}, {a[1]})"
        if op == "days_between":
            return d.days_between(a[0], a[1])
        if op == "count_days":
            return self.count_days(a[0], a[1], x.param[0])
        if op == "months_between":
            return self.months_between(a[0], a[1], x.param[0])
        if op == "add_months":
            return self.add_months(a[0], a[1], x.param[0])
        if op in ("period_start", "period_end"):
            start = self.start(a[0], x.param[0])
            if op == "period_start":
                return start
            months = {"month": "1", "quarter": "3", "year": "12"}.get(x.param[0])
            nxt = d.add_days(start, "7") if months is None else d.add_months_to_first(start, months)
            return d.add_days(nxt, "0 - 1")
        if op in (
            "weekday",
            "year",
            "month",
            "day_of_month",
            "day_number",
            "quarter",
            "iso_week",
            "iso_year",
        ):
            return self.fn_part(op, a[0])
        if op == "length":
            return f"LENGTH({a[0]})"
        if op == "trim":
            return d.trim(a[0])
        if op == "contains":
            return d.contains(a[0], a[1])
        if op == "starts_with":
            return f"(SUBSTR({a[0]}, 1, LENGTH({a[1]})) = {a[1]})"
        if op == "ends_with":
            tail = f"SUBSTR({a[0]}, LENGTH({a[0]}) - LENGTH({a[1]}) + 1)"
            return f"(CASE WHEN LENGTH({a[1]}) > LENGTH({a[0]}) THEN FALSE ELSE {tail} = {a[1]} END)"
        raise AssertionError(op)

    def fn_part(self, op: str, day: str) -> str:
        d = self.d
        if op == "weekday":
            return d.weekday(day)
        if op in ("year", "month", "day_of_month"):
            return d.part(day, op)
        if op == "day_number":
            return d.days_between(d.day(date(2000, 1, 1)), day)
        if op == "quarter":
            return f"(({d.part(day, 'month')} + 2) / 3)"
        return d.iso(day, op)

    def mode(self, raw: str, mode: str) -> str:
        if mode == "exact":
            return raw
        inner = {
            "floor": f"FLOOR({raw})",
            "ceil": f"CEIL({raw})",
            "trunc": f"CASE WHEN {raw} >= 0 THEN FLOOR({raw}) ELSE CEIL({raw}) END",
            "nearest": f"ROUND({raw})",
        }[mode]
        return f"CAST({inner} AS {self.d.bigint})"

    def count_days(self, a: str, b: str, days: tuple[int, ...]) -> str:
        d = self.d
        first = f"({self.fn_part('day_number', a)} - 1)"
        last = self.fn_part("day_number", b)
        if len(days) == 7:
            count = f"({last} - {first})"
        else:
            terms = []
            for w in days:
                shift = (w + 1) % 7
                terms.append(
                    f"(FLOOR(CAST(({last} - {shift}) AS {d.double}) / 7) - "
                    f"FLOOR(CAST(({first} - {shift}) AS {d.double}) / 7))"
                )
            count = f"CAST(({' + '.join(terms)}) AS {d.bigint})"
        return d.greatest(count, "0")

    def months_between(self, a: str, b: str, rule: str) -> str:
        d = self.d
        y1, m1, d1 = (d.part(a, p) for p in ("year", "month", "day_of_month"))
        y2, m2, d2 = (d.part(b, p) for p in ("year", "month", "day_of_month"))
        span = f"(({y2} * 12 + {m2}) - ({y1} * 12 + {m1}))"
        if rule == "calendar":
            whole = span
        elif rule == "day":
            whole = f"({span} - CASE WHEN {d2} < {d1} THEN 1 ELSE 0 END)"
        else:
            whole = f"({span} - CASE WHEN {d.least(d1, self.month_length(y2, m2))} > {d2} THEN 1 ELSE 0 END)"
        return f"CASE WHEN {d.days_between(a, b)} < 0 THEN NULL ELSE {whole} END"

    def add_months(self, day: str, n: str, rule: str) -> str:
        d = self.d
        first = d.add_months_to_first(d.month_start(day), n)
        length = self.month_length(d.part(first, "year"), d.part(first, "month"))
        reach = length if rule == "end" else f"({length} + 1)"
        return d.add_days(first, f"{d.least(d.part(day, 'day_of_month'), reach)} - 1")

    def month_length(self, year: str, month: str) -> str:
        leap = f"(({year} % 4 = 0 AND {year} % 100 <> 0) OR {year} % 400 = 0)"
        return (
            f"(CASE WHEN {month} = 2 THEN CASE WHEN {leap} THEN 29 ELSE 28 END "
            f"WHEN {month} IN (4, 6, 9, 11) THEN 30 ELSE 31 END)"
        )


_CMP = {"eq": "=", "ne": "<>", "lt": "<", "le": "<=", "gt": ">", "ge": ">="}


def _reads_table(src: Source) -> bool:
    return src.kind == "table" or any(_reads_table(member) for member, _ in src.members)


# The aggregates of a grouping on no column that add up over parts, with how the parts combine.
_PARTS = {"count": "COALESCE(SUM({}), 0)", "sum": "COALESCE(SUM({}), 0)", "min": "MIN({})", "max": "MAX({})"}
# Words of a statement that reads its rows together rather than one at a time.
_NOT_ROWWISE = (
    " OVER (",
    "GROUP BY",
    "DISTINCT",
    "ORDER BY",
    "COUNT(",
    "SUM(",
    "MIN(",
    "MAX(",
    "AVG(",
    "UNION",
)


def _list(cols: tuple | list) -> str:
    return ", ".join(f"t.c_{n}" for n, _ in cols) or "1 AS c_one"


def _conjuncts(x: X) -> list[X]:
    if x.op == "and":
        return [c for a in x.args for c in _conjuncts(a)]
    return [x]


def _sides(x: X) -> set[str]:
    """Which rows an expression reads: "mine" for this step's row, "their" for the other's."""
    if x.op == "col":
        return {"mine"}
    if x.op == "their":
        return {"their"}
    return {side for a in x.args if isinstance(a, X) for side in _sides(a)}


def _their_as_mine(x: X) -> X:
    """The expression with the other row's columns read as columns of the row itself."""
    if x.op == "their":
        return X("col", x.args, x.kind)
    return replace(x, args=tuple(_their_as_mine(a) if isinstance(a, X) else a for a in x.args))


def _day(x: X, derived: dict, side: str, inner: bool = False) -> tuple[str, str, int] | None:
    """(side, column, days) for a day that is a column of one row plus a written number of days;
    `inner` reads a value the row's own step derived, whose columns are that row's."""
    if x.op in ("col", "their"):
        if not inner and (x.op == "their") != (side == "their"):
            return None
        name = x.args[0]
        own = None if inner else derived.get(name)
        if own is not None:
            return _day(own, derived, side, inner=True)
        return side, name, 0
    if (
        x.op in ("add", "sub")
        and x.kind == DATE
        and x.args[1].op == "lit"
        and isinstance(x.args[1].args[0], int)
    ):
        found = _day(x.args[0], derived, side, inner)
        if found is None:
            return None
        return found[0], found[1], found[2] + (x.args[1].args[0] if x.op == "add" else -x.args[1].args[0])
    return None


def _either(x: X, mine: dict, theirs: dict) -> tuple[str, str, int] | None:
    sides = _sides(x)
    if sides == {"mine"}:
        return _day(x, mine, "mine")
    if sides == {"their"}:
        return _day(x, theirs, "their")
    return None


_FLIP = {"lt": "gt", "le": "ge", "gt": "lt", "ge": "le", "eq": "eq"}


def _day_bounds(part: X, mine: dict, theirs: dict) -> tuple[str, int | None, int | None] | None:
    """(column, lowest, highest) of the other row's day less this row's day that a comparison of
    the two rows' days allows; None for any other comparison."""
    if part.op == "between":
        x, lo, hi = part.args
        first = _day_bounds(X("ge", (x, lo), part.kind), mine, theirs)
        second = _day_bounds(X("le", (x, hi), part.kind), mine, theirs)
        if first is None or second is None or first[0] != second[0]:
            return None
        lows = [b for b in (first[1], second[1]) if b is not None]
        highs = [b for b in (first[2], second[2]) if b is not None]
        return first[0], max(lows) if lows else None, min(highs) if highs else None
    if part.op not in _FLIP:
        return None
    a, b = part.args
    op = part.op
    # A number of days between the two rows' days, compared with a written number.
    for gap, other, flip in ((a, b, False), (b, a, True)):
        if gap.op == "days_between" and other.op == "lit" and isinstance(other.args[0], int):
            first, second = (_either(g, mine, theirs) for g in gap.args)
            if first is None or second is None or first[1] != second[1] or first[0] == second[0]:
                return None
            # days_between(p, q) is q less p; as the other row's day less this row's day:
            sign = 1 if second[0] == "their" else -1
            shift = (second[2] - first[2]) * sign
            k = other.args[0]
            cmp = _FLIP[op] if flip else op
            if sign < 0:
                cmp = _FLIP[cmp]
                k = -k
            return _bound(first[1], cmp, k - shift)
    left, right = _either(a, mine, theirs), _either(b, mine, theirs)
    if left is None or right is None or left[1] != right[1] or left[0] == right[0]:
        return None
    if left[0] == "mine":
        left, right, op = right, left, _FLIP[op]
    # their.D + left[2]  OP  mine.D + right[2]: their.D - mine.D OP right[2] - left[2].
    return _bound(left[1], op, right[2] - left[2])


def _bound(column: str, op: str, k: int) -> tuple[str, int | None, int | None]:
    return {
        "lt": (column, None, k - 1),
        "le": (column, None, k),
        "gt": (column, k + 1, None),
        "ge": (column, k, None),
        "eq": (column, k, k),
    }[op]


def _names(x: X) -> list[str]:
    """The columns an expression reads."""
    if x.op == "col":
        return [x.args[0]]
    return [n for a in x.args if isinstance(a, X) for n in _names(a)]
