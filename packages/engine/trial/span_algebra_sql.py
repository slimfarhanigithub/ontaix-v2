"""The compilers of the plan algebra into query languages: one per dialect, each a pure function of
the checked plan and the release, with no model and no data.

A statement is one chain of common table expressions: the sources of the release, then one per
operation of every step, and a last line that reads the answer or the default. Every column of a
step is named `c_<name>` in the statement. The two dialects differ only where their functions
differ: days, parts of days, casts, the smaller and the larger of two values, the remainder, text,
and the list of periods between two days of a step.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date

from ontaix_engine.analytics.related import RelatedRelease
from trial.span_algebra import (
    DATE,
    Agg,
    Checked,
    Op,
    Source,
    Win,
    X,
    period_columns,
    periods,
)
from trial.span_draft_catalog import PARENTS, ROWS, Catalog


class Dialect:
    """What a query language writes for each function of the algebra that has no one form."""

    name = ""
    double = ""
    bigint = ""
    recursive = False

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

    def series(
        self, name: str, start: str, stop: str, advance: Callable[[str], str]
    ) -> list[tuple[str, str]]:
        digits = " UNION ALL ".join(f"SELECT {n} AS n" for n in range(10))
        numbers = (
            f"SELECT d1.n * 1000 + d2.n * 100 + d3.n * 10 + d4.n AS n FROM {name}__d AS d1 "
            f"CROSS JOIN {name}__d AS d2 CROSS JOIN {name}__d AS d3 CROSS JOIN {name}__d AS d4"
        )
        stepped = f"SELECT {advance('k.n')} AS c_period FROM {name}__k AS k"
        return [
            (f"{name}__d", digits),
            (f"{name}__k", numbers),
            (name, f"SELECT q.c_period FROM ({stepped}) AS q WHERE q.c_period <= {stop}"),
        ]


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
        more = (
            f"SELECT {advance('(r.k + 1)')}, r.k + 1 FROM {name}__n AS r "
            f"WHERE r.k < 9999 AND {advance('(r.k + 1)')} <= {stop}"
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


def _quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class _Compiler:
    def __init__(self, plan: Checked, cat: Catalog, dialect: Dialect, strict: bool = False):
        self.strict = strict
        self.plan = plan
        self.cat = cat
        self.d = dialect
        self.ctes: list[tuple[str, str]] = []
        self.recursive = False

    def statement(self) -> str:
        for step in self.plan.steps:
            sql, cols = self.source(step.source, step.name)
            current = f"s_{step.name}__0"
            self.ctes.append((current, sql))
            for at, op in enumerate(step.ops, 1):
                current = self.op(op, current, cols, f"s_{step.name}__{at}")
                cols = op.out
            self.ctes.append((f"s_{step.name}", f"SELECT {_list(cols)} FROM {current} AS t"))
        name, column = self.plan.answer
        body = ", ".join(f"{n} AS ({sql})" for n, sql in self.ctes)
        head = "WITH RECURSIVE" if self.recursive else "WITH"
        last = f"SELECT COALESCE((SELECT t.c_{column} FROM s_{name} AS t), {self.plan.empty}) AS answer"
        return f"{head} {body} {last}"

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
        parts = []
        select = []
        for at, (member, suffix) in enumerate(src.members):
            sql, cols = self.source(member, f"{step}__m{at}")
            alias = f"m{at}"
            parts.append(f"({sql}) AS {alias}")
            select += [f"{alias}.c_{n} AS c_{n}{suffix}" for n, _ in cols]
        return f"SELECT {', '.join(select)} FROM {parts[0]} CROSS JOIN {parts[1]}", src.out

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
            rows = [self.period_row(unit, self.d.day(day)) for day in days]
            return " UNION ALL ".join(f"SELECT {row}" for row in rows)
        low, high = self.bound(src.low), self.bound(src.high)
        start, stop = self.start(low, unit), self.start(high, unit)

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
        cols = [f"{day} AS c_period"]
        for name, _ in period_columns(unit)[1:]:
            cols.append(f"{self.fn_part(name, day)} AS c_{name}")
        return ", ".join(cols)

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
            self.ctes.append((name, f"SELECT DISTINCT {_list(op.out)} FROM {current} AS t"))
            return name
        assert op.kind == "set"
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


def _list(cols: tuple | list) -> str:
    return ", ".join(f"t.c_{n}" for n, _ in cols) or "1 AS c_one"
