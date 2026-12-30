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

from collections.abc import Callable
from dataclasses import replace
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

# Where a column of a step comes from, for the read policy: (table, column) for an unchanged column
# of a table of the release, None for any other value (a written list, a period, a computed value).
Origin = tuple[str, str] | None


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
        self.origins: dict[str, dict[str, Origin]] = {}
        self.steps = {step.name: step for step in plan.steps}

    def statement(self) -> str:
        if self.d.policy and not any(_reads_table(step.source) for step in self.plan.steps):
            raise PolicyRefused(
                "a plan without a table", "a statement that reads no table of the release is no read of it"
            )
        for step in self.plan.steps:
            sql, cols = self.source(step.source, step.name)
            self.origin = self.source_origins(step.source)
            current = f"s_{step.name}__0"
            self.ctes.append((current, sql))
            self.here = (step, cols)
            for at, op in enumerate(step.ops, 1):
                self.at = at
                current = self.op(op, current, cols, f"s_{step.name}__{at}")
                self.carry(op)
                cols = op.out
            self.origins[step.name] = self.origin
            self.ctes.append((f"s_{step.name}", f"SELECT {_list(cols)} FROM {current} AS t"))
        name, column = self.plan.answer
        body = ", ".join(f"{n} AS ({sql})" for n, sql in self.ctes)
        head = "WITH RECURSIVE" if self.recursive else "WITH"
        # The answer step holds at most one row (the plan does not check otherwise), so the sum of
        # its column is its value; with no row, or an undefined value, the sum is undefined and the
        # answer is the plan's empty value. One aggregate is the whole final statement.
        last = f"SELECT COALESCE(SUM(t.c_{column}), {self.plan.empty}) AS answer FROM s_{name} AS t"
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
        written = self.written_rows(src)
        if written is not None:
            if not written:
                return "SELECT " + ", ".join(f"NULL AS c_{n}" for n, _ in src.out) + " WHERE 1 = 0", src.out
            rows = (", ".join(f"{e} AS c_{n}" for e, n in row) for row in written)
            return " UNION ALL ".join(f"SELECT {row}" for row in rows), src.out
        if self.d.policy:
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
        if self.d.policy:
            raise PolicyRefused(
                "src:periods.bound", "a list of periods whose bound is read from a step is no written list"
            )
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
            # No pair along the approved relationship: the join is written by its meaning, as a
            # lookup into the other step or a test that a matching row exists there.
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
        """A join of a step to a grouping of the same rows, written as the values of each row's
        group, or None where the join is not of that kind.

        The kind: this step reads the same source as the other step and has so far only kept rows
        and added values; the other step, read back through the steps it reads one after the other
        up to that source, keeps rows and adds values, groups by columns K of that source, then
        keeps groups, adds values and keeps the first groups of one order; the join is on K, each
        column to itself, with no further condition. Then the group a row joins is the group of its
        own values of K among the source's rows that the other step keeps, and the row has a match
        exactly where that group has a row and is kept after grouping. Each aggregate of the group
        is the same aggregate over the window of the row's values of K, counting only the rows the
        other step keeps; the first groups of an order that ends with K are those whose dense rank
        among the kept groups, in that order, is within the count; a row whose K holds an undefined
        value joins no group, as an equality fails on it."""
        step, base = self.here
        mine = step.ops[: self.at - 1]
        if op.cond is not None or any(o.kind not in ("filter", "derive") for o in mine):
            return None
        chain = [self.steps[op.step]]
        while chain[-1].source != step.source and chain[-1].source.kind == "step":
            chain.append(self.steps[chain[-1].source.name])
        if chain[-1].source != step.source:
            return None
        ops = [o for s in reversed(chain) for o in s.ops]
        at = next((i for i, o in enumerate(ops) if o.kind == "group"), None)
        if at is None or not ops[at].columns:
            return None
        before, group, after = ops[:at], ops[at], ops[at + 1 :]
        if any(o.kind not in ("filter", "derive") for o in before):
            return None
        if any(o.kind not in ("filter", "derive", "order") for o in after):
            return None
        if sum(o.kind == "order" for o in after) > 1:
            return None
        keys = group.columns
        if any(o.kind == "order" and not set(keys) <= {c for c, _ in o.order} for o in after):
            return None
        base_names = {n for n, _ in base}
        changed = {n for o in (*mine, *before) if o.kind == "derive" for n, _ in o.items}
        # A key the two steps both derive, by the same expression of unchanged source columns.
        derived_mine = {n: e for o in mine if o.kind == "derive" for n, e in o.items}
        derived_theirs = {n: e for o in before if o.kind == "derive" for n, e in o.items}
        shared = {
            k
            for k in keys
            if k in derived_mine
            and derived_mine[k] == derived_theirs.get(k)
            and set(_names(derived_mine[k])) <= base_names - changed
        }
        if not set(keys) <= (base_names - changed) | shared:
            return None
        # Every key matched to itself, and any further pair on a value of the group.
        on_keys = {(k, k) for k in keys}
        if not on_keys <= set(op.pairs) or any(t in keys for m, t in set(op.pairs) - on_keys):
            return None
        further = sorted(set(op.pairs) - on_keys)
        if any(a.fn not in ("count", "sum", "avg", "min", "max", "any", "all") for _, a in group.items):
            return None
        # The names the window adds must be new to this step and to the source.
        theirs = [n for o in before if o.kind == "derive" for n, _ in o.items if n not in shared]
        theirs += [n for n, _ in group.items] + [n for o in after if o.kind == "derive" for n, _ in o.items]
        taken = (
            base_names | {n for n, _ in cols} | {n for o in mine if o.kind == "derive" for n, _ in o.items}
        )
        if (
            len(set(theirs)) != len(theirs)
            or set(theirs) & taken
            or taken & {"zkept", "zmatch", "zrank", "zg"}
        ):
            return None
        partition = ", ".join(f"t.c_{k}" for k in keys)
        current = f"s_{step.name}__0"
        known = list(base)
        # The rows the other step keeps, as a flag over every row of the source.
        kept = "TRUE"
        for at_b, o in enumerate(before):
            part = f"{name}g{at_b}"
            if o.kind == "filter":
                assert o.cond is not None
                kept = f"(CASE WHEN {kept} AND {self.x(o.cond)} THEN TRUE ELSE FALSE END)"
                continue
            for n, e in o.items:
                self.ctes.append((part, f"SELECT {_list(known)}, {self.x(e)} AS c_{n} FROM {current} AS t"))
                known.append((n, e.kind))
                current = part
                part += "x"
        flag = f"{name}gk"
        self.ctes.append((flag, f"SELECT {_list(known)}, {kept} AS c_zkept FROM {current} AS t"))
        known.append(("zkept", "bool"))
        current = flag
        over = f"OVER (PARTITION BY {partition})"
        windows = [f"COUNT(CASE WHEN t.c_zkept THEN 1 END) {over} AS c_zmatch"]
        for n, a in group.items:
            test = "t.c_zkept" + (f" AND {self.x(a.cond)}" if a.cond is not None else "")
            if a.fn in ("count", "any", "all"):
                hits = f"COUNT(CASE WHEN {test} THEN 1 END) {over}"
                value = {
                    "count": hits,
                    "any": f"({hits} > 0)",
                    "all": f"({hits} = COUNT(CASE WHEN t.c_zkept THEN 1 END) {over})",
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
            windows.append(f"{value} AS c_{n}")
        part = f"{name}gw"
        self.ctes.append((part, f"SELECT {_list(known)}, {', '.join(windows)} FROM {current} AS t"))
        known += [("zmatch", "int"), *((n, a.kind) for n, a in group.items)]
        current = part
        # The group of the row exists where it has a kept row and a defined value of every K, and
        # is kept after grouping where every later filter of the other step holds on it.
        match = " AND ".join(["t.c_zmatch > 0", *(f"t.c_{k} IS NOT NULL" for k in keys)])
        tests = [f"t.c_{m} = t.c_{t}" for m, t in further]
        for at_a, o in enumerate(after):
            if o.kind == "filter":
                assert o.cond is not None
                match += f" AND {self.x(o.cond)}"
                continue
            if o.kind == "order":
                # The kept groups first, then the others; the order ends with K, so its dense rank is
                # the rank of the row's group among the kept groups.
                part = f"{name}go"
                first = f"CASE WHEN {match} THEN 0 ELSE 1 END"
                rank = f"DENSE_RANK() OVER (ORDER BY {first}, {self.order(o.order)}) AS c_zrank"
                self.ctes.append((part, f"SELECT {_list(known)}, {rank} FROM {current} AS t"))
                known.append(("zrank", "int"))
                current = part
                match = f"{match} AND t.c_zrank > {o.skip} AND t.c_zrank <= {o.skip + o.take}"
                continue
            part = f"{name}ga{at_a}"
            for n, e in o.items:
                self.ctes.append((part, f"SELECT {_list(known)}, {self.x(e)} AS c_{n} FROM {current} AS t"))
                known.append((n, e.kind))
                current = part
                part += "x"
        part = f"{name}gm"
        self.ctes.append(
            (
                part,
                f"SELECT {_list(known)}, (CASE WHEN {match} THEN TRUE ELSE FALSE END) AS c_zg "
                f"FROM {current} AS t",
            )
        )
        extra = [c for c in known if c[0] not in base_names] + [("zg", "bool")]
        current = part
        # This step's own operations so far, again, over the rows with the values of their groups.
        # A key both steps derive is already there, with the same value, and is not derived again.
        here = list(base)
        for at_m, o in enumerate(mine, 1):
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
        # The row matches where its group exists and every further pair holds on it.
        hit = (
            "t.c_zg"
            if not tests
            else f"(CASE WHEN t.c_zg AND {' AND '.join(tests)} THEN TRUE ELSE FALSE END)"
        )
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


def _list(cols: tuple | list) -> str:
    return ", ".join(f"t.c_{n}" for n, _ in cols) or "1 AS c_one"


def _names(x: X) -> list[str]:
    """The columns an expression reads."""
    if x.op == "col":
        return [x.args[0]]
    return [n for a in x.args if isinstance(a, X) for n in _names(a)]
