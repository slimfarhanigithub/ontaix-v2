"""The row evaluator: the meaning of the plan algebra, written over lists of rows in Python.

Every operation and function of `span_algebra` is defined here and nowhere else; a compiler to a
query language is right where it gives the figure this evaluator gives, on every population. A row
is a mapping of column name to value: a whole number, a decimal, true or false, a day, a text, or
None for undefined.

Arithmetic: a sum, difference or product of whole numbers is a whole number, with a decimal it is
a decimal; a day plus or minus a whole number is that many days later or earlier. `div` and
`percent` divide in decimals and are undefined on a divisor of 0; a mode then gives a whole number:
floor, ceil, trunc (towards zero) or nearest (a half away from zero, from the decimal plus or
minus one half, cut towards zero). `mod` keeps the sign of the dividend and is undefined on 0.

Aggregates leave out undefined values and the rows whose condition is not true: `count` and `sum`
are 0 on nothing, the others undefined; `any` is false and `all` true on nothing. A window sum,
smallest, largest or average over no value is undefined, and a window count is 0.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import date, timedelta
from functools import cmp_to_key

from ontaix_engine.analytics.related import RelatedRelease
from trial.span_algebra import (
    DATE,
    Agg,
    AlgebraError,
    Checked,
    Op,
    Source,
    Win,
    X,
    next_period,
    period_start,
    periods,
)
from trial.span_draft_catalog import PARENTS, ROWS, Catalog

Row = dict[str, object]
_EPOCH = date(2000, 1, 1)


def evaluate(plan: Checked, cat: Catalog, data: dict[str, list[dict]]) -> int:
    """The answer of a checked plan over the stored rows of a release, as `span_staged_eval.tables`
    reads them."""
    return _Run(plan, cat, data).answer()


def evaluate_expression(x: X, row: Row) -> object:
    """The value of one checked expression on one row."""
    return _ev(x, row)


class _Run:
    def __init__(self, plan: Checked, cat: Catalog, data: dict[str, list[dict]]):
        self.plan = plan
        self.cat = cat
        self.data = data
        self.steps: dict[str, list[Row]] = {}

    def answer(self) -> int:
        for step in self.plan.steps:
            rows = self.source(step.source)
            for op in step.ops:
                rows = self.op(op, rows)
            self.steps[step.name] = rows
        name, column = self.plan.answer
        rows = self.steps[name]
        if len(rows) > 1:
            raise AlgebraError("the answer step holds more than one row")
        value = rows[0][column] if rows else None
        return self.plan.empty if value is None else int(value)  # type: ignore[call-overload]

    # --- sources ------------------------------------------------------------------------------
    def source(self, src: Source) -> list[Row]:
        if src.kind == "step":
            return self.steps[src.name]
        if src.kind == "table":
            return self.table(src.name)
        if src.kind == "list":
            column = src.out[0][0]
            values = {
                "places": self.cat.places,
                "regions": self.cat.regions,
                "states": tuple(code for _, code in self.cat.states),
            }[src.name]
            return [{column: v} for v in values]
        if src.kind == "periods":
            low, high = self.bound(src.low), self.bound(src.high)
            if low is None or high is None:
                return []
            return [_period_row(src.name, day) for day in periods(src.name, low, high)]
        assert src.kind == "cross"
        (left, a), (right, b) = src.members
        lefts, rights = self.source(left), self.source(right)
        return [
            {**{f"{k}{a}": v for k, v in x.items()}, **{f"{k}{b}": v for k, v in y.items()}}
            for x in lefts
            for y in rights
        ]

    def bound(self, bound: object) -> date | None:
        if isinstance(bound, date):
            return bound
        assert isinstance(bound, tuple)
        rows = self.steps[bound[0]]
        value = rows[0][bound[1]] if rows else None
        assert value is None or isinstance(value, date)
        return value

    def table(self, name: str) -> list[Row]:
        cat = self.cat
        r = cat.release
        event = r.detail if isinstance(r, RelatedRelease) else r
        i, k, d, status, units, cents, note, area, flag = event.fields
        texts = [f for f in self.plan.text_fields if f == note]
        parents: dict[int, dict] = {}
        if isinstance(r, RelatedRelease):
            pk, opened, budget, region = r.parent_fields
            for p in self.data["parent"]:
                if p[region] in r.permitted_zones:
                    parents[p[pk]] = {
                        opened: _day(p[opened]),
                        budget: p[budget],
                        region: p[region],
                    }
            if name == PARENTS:
                entity = cat.role("entity").name
                return [{entity: key, **own} for key, own in parents.items()]
        assert name == ROWS
        out = []
        for x in self.data["detail"]:
            if x[area] not in event.permitted_areas:
                continue
            row: Row = {
                i: x[i],
                k: x[k],
                d: _day(x[d]),
                status: x[status],
                units: x[units],
                cents: x[cents],
                area: x[area],
                flag: None if x[flag] is None else bool(x[flag]),
            }
            for t in texts:
                row[t] = x[t]
            if isinstance(r, RelatedRelease):
                own = parents.get(x[k])
                if own is None:
                    continue
                row.update(own)
            out.append(row)
        return out

    # --- operations ---------------------------------------------------------------------------
    def op(self, op: Op, rows: list[Row]) -> list[Row]:
        if op.kind == "filter":
            assert op.cond is not None
            return [x for x in rows if _ev(op.cond, x) is True]
        if op.kind == "derive":
            out = []
            for x in rows:
                y = dict(x)
                for name, e in op.items:
                    y[name] = _ev(e, y)
                out.append(y)
            return out
        if op.kind == "group":
            return self.group(op, rows)
        if op.kind == "join":
            return self.join(op, rows)
        if op.kind == "order":
            ordered = sorted(rows, key=cmp_to_key(_comparer(op.order)))
            return ordered[op.skip : op.skip + op.take]
        if op.kind == "window":
            return self.window(op, rows)
        if op.kind == "distinct":
            seen: dict[tuple, Row] = {}
            for x in rows:
                values = tuple(x[c] for c in op.columns)
                seen.setdefault(values, {c: x[c] for c in op.columns})
            return list(seen.values())
        assert op.kind == "set"
        names = [n for n, _ in op.out]
        mine = {tuple(x[n] for n in names) for x in rows}
        theirs = {tuple(x[n] for n in names) for x in self.steps[op.step]}
        found = {"union": mine | theirs, "intersect": mine & theirs, "except": mine - theirs}[op.join]
        return [dict(zip(names, values, strict=True)) for values in found]

    def group(self, op: Op, rows: list[Row]) -> list[Row]:
        groups: dict[tuple, list[Row]] = {}
        if not op.columns:
            groups[()] = rows
        for x in rows:
            if op.columns:
                groups.setdefault(tuple(x[c] for c in op.columns), []).append(x)
        out = []
        for values, members in groups.items():
            y: Row = dict(zip(op.columns, values, strict=True))
            for name, a in op.items:
                y[name] = _aggregate(a, members)
            out.append(y)
        return out

    def join(self, op: Op, rows: list[Row]) -> list[Row]:
        others = self.steps[op.step]
        index: dict[tuple, list[Row]] = {}
        for y in others:
            values = tuple(y[t] for _, t in op.pairs)
            if all(v is not None for v in values):
                index.setdefault(values, []).append(y)
        out = []
        for x in rows:
            values = tuple(x[m] for m, _ in op.pairs)
            found = index.get(values, []) if all(v is not None for v in values) else []
            if op.cond is not None:
                found = [y for y in found if _ev(op.cond, x, y) is True]
            if op.join == "semi":
                if found:
                    out.append(x)
            elif op.join == "anti":
                if not found:
                    out.append(x)
            elif op.join == "mark":
                out.append({**x, op.mark: bool(found)})
            else:
                if len(found) > 1:
                    raise AlgebraError("a join matched more than one row")
                if found:
                    out.append({**x, **{n: found[0][n] for n, _ in op.added}})
                elif op.join == "left":
                    out.append({**x, **{n: None for n, _ in op.added}})
        return out

    def window(self, op: Op, rows: list[Row]) -> list[Row]:
        out = [dict(x) for x in rows]
        for name, w in op.items:
            parts: dict[tuple, list[int]] = {}
            for at, x in enumerate(out):
                parts.setdefault(tuple(x[c] for c in w.per), []).append(at)
            for members in parts.values():
                if w.order:
                    compare = _comparer(w.order)
                    members.sort(key=cmp_to_key(lambda a, b, c=compare: c(out[a], out[b])))
                values = _window(w, [out[at] for at in members])
                for at, value in zip(members, values, strict=True):
                    out[at][name] = value
        return out


def _window(w: Win, rows: list[Row]) -> list[object]:
    n = len(rows)
    if w.fn == "row_number":
        return list(range(1, n + 1))
    if w.fn in ("rank", "dense_rank"):
        out: list[object] = []
        rank, dense = 0, 0
        for at, x in enumerate(rows):
            if at == 0 or _peer(w.order, rows[at - 1], x) is False:
                rank, dense = at + 1, dense + 1
            out.append(rank if w.fn == "rank" else dense)
        return out
    values = [None if w.of is None else _ev(w.of, x) for x in rows]
    if w.fn in ("lag", "lead"):
        step = -w.offset if w.fn == "lag" else w.offset
        return [values[at + step] if 0 <= at + step < n else None for at in range(n)]
    if w.fn == "first":
        return [values[0]] * n
    if w.fn == "last":
        return [values[-1]] * n
    out = []
    for at in range(n):
        if not w.order:
            frame = range(n)
        elif w.frame is None:
            frame = range(at + 1)
        elif w.frame == "before":
            frame = range(at)
        else:
            assert isinstance(w.frame, int)
            frame = range(max(0, at - w.frame + 1), at + 1)
        if w.fn == "count":
            out.append(len(frame))
            continue
        kept = [values[j] for j in frame if values[j] is not None]
        out.append(_fold(w.fn, kept))
    return out


def _fold(fn: str, kept: list) -> object:
    if not kept:
        return None
    if fn == "sum":
        return _sum(kept)
    if fn == "avg":
        if all(type(v) is int for v in kept):
            return sum(kept) / len(kept)
        return math.fsum(kept) / len(kept)
    return min(kept) if fn == "min" else max(kept)


def _sum(values: list) -> object:
    return sum(values) if all(type(v) is int for v in values) else math.fsum(values)


def _aggregate(a: Agg, rows: list[Row]) -> object:
    kept = rows if a.cond is None else [x for x in rows if _ev(a.cond, x) is True]
    if a.fn == "count":
        return len(kept)
    if a.fn == "any":
        return bool(kept)
    if a.fn == "all":
        return len(kept) == len(rows)
    if a.fn in ("first", "last"):
        order = (
            a.order if a.fn == "first" else tuple((c, "desc" if d == "asc" else "asc") for c, d in a.order)
        )
        if not kept:
            return None
        assert a.arg is not None
        best = sorted(kept, key=cmp_to_key(_comparer(order)))[0]
        return _ev(a.arg, best)
    assert a.arg is not None
    values = [v for v in (_ev(a.arg, x) for x in kept) if v is not None]
    if a.fn == "sum":
        return _sum(values) if values else 0
    if a.fn == "count_distinct":
        return len(set(values))
    return _fold(a.fn, values)


def _comparer(order: tuple[tuple[str, str], ...]) -> Callable[[Row, Row], int]:
    def compare(x: Row, y: Row) -> int:
        for column, direction in order:
            a, b = x[column], y[column]
            if a is None and b is None:
                continue
            if a is None:
                return 1
            if b is None:
                return -1
            if a == b:
                continue
            less = a < b  # type: ignore[operator]
            return (-1 if less else 1) if direction == "asc" else (1 if less else -1)
        return 0

    return compare


def _peer(order: tuple[tuple[str, str], ...], x: Row, y: Row) -> bool:
    return all(x[c] == y[c] for c, _ in order)


def _period_row(unit: str, day: date) -> Row:
    row: Row = {"period": day}
    if unit == "week":
        iso = day.isocalendar()
        row.update(iso_year=iso.year, iso_week=iso.week)
    elif unit == "month":
        row.update(year=day.year, month=day.month)
    elif unit == "quarter":
        row.update(year=day.year, quarter=(day.month - 1) // 3 + 1)
    elif unit == "year":
        row.update(year=day.year)
    return row


def _day(value: object) -> date | None:
    if value is None:
        return None
    assert isinstance(value, str)
    return date.fromisoformat(value)


# --- expressions ------------------------------------------------------------------------------
def _ev(x: X, row: Row, their: Row | None = None) -> object:
    op = x.op
    if op == "lit":
        return x.args[0]
    if op == "col":
        return row[x.args[0]]
    if op == "their":
        assert their is not None
        return their[x.args[0]]
    if op == "and":
        values = [_ev(a, row, their) for a in x.args]
        if any(v is False for v in values):
            return False
        return None if any(v is None for v in values) else True
    if op == "or":
        values = [_ev(a, row, their) for a in x.args]
        if any(v is True for v in values):
            return True
        return None if any(v is None for v in values) else False
    if op == "not":
        v = _ev(x.args[0], row, their)
        return None if v is None else not v
    if op == "if":
        c = _ev(x.args[0], row, their)
        return _ev(x.args[1] if c is True else x.args[2], row, their)
    if op == "is_undefined":
        return _ev(x.args[0], row, their) is None
    if op == "between":
        low = _ev(X("ge", (x.args[0], x.args[1]), x.kind), row, their)
        high = _ev(X("le", (x.args[0], x.args[2]), x.kind), row, their)
        return _ev(X("and", (X("lit", (low,)), X("lit", (high,))), x.kind), row, their)
    values = [_ev(a, row, their) for a in x.args]
    if op == "coalesce":
        return values[0] if values[0] is not None else values[1]
    if op == "in":
        if values[0] is None:
            return None
        return any(values[0] == v for v in values[1:])
    if any(v is None for v in values):
        return None
    return _FUNCTIONS[op](x, values)


def _cmp(fn: Callable[[object, object], bool]) -> Callable[[X, list], object]:
    return lambda x, v: fn(v[0], v[1])


def _add(x: X, v: list) -> object:
    a, b = v
    if x.kind == DATE:
        return a + timedelta(days=b if x.op == "add" else -b)
    return a + b if x.op == "add" else a - b


def _divided(x: X, v: list) -> object:
    a, b = v
    if b == 0:
        return None
    raw = float(a) * 100 / b if x.op == "percent" else float(a) / b
    return _mode(raw, x.param[0])


def _mode(raw: float, mode: str) -> object:
    if mode == "exact":
        return raw
    if mode == "floor":
        return math.floor(raw)
    if mode == "ceil":
        return math.ceil(raw)
    if mode == "trunc":
        return math.floor(raw) if raw >= 0 else math.ceil(raw)
    return int(raw + 0.5) if raw >= 0 else -int(-raw + 0.5)


def _mod(x: X, v: list) -> object:
    a, b = v
    if b == 0:
        return None
    r = abs(a) % abs(b)
    return r if a >= 0 else -r


def _count_days(x: X, v: list) -> object:
    a, b = v
    if b < a:
        return 0
    n = (b - a).days + 1
    days = set(x.param[0])
    full, rest = divmod(n, 7)
    count = full * len(days)
    start = a.isoweekday()
    for j in range(rest):
        if (start - 1 + j) % 7 + 1 in days:
            count += 1
    return count


def _month_length(year: int, month: int) -> int:
    nxt = date(year + month // 12, month % 12 + 1, 1)
    return (nxt - timedelta(days=1)).day


def _months_between(x: X, v: list) -> object:
    a, b = v
    if b < a:
        return None
    span = (b.year * 12 + b.month) - (a.year * 12 + a.month)
    rule = x.param[0]
    if rule == "calendar":
        return span
    if rule == "day":
        return span - (1 if b.day < a.day else 0)
    return span - (1 if min(a.day, _month_length(b.year, b.month)) > b.day else 0)


def _add_months(x: X, v: list) -> object:
    d, n = v
    total = d.year * 12 + d.month - 1 + n
    first = date(total // 12, total % 12 + 1, 1)
    last = _month_length(first.year, first.month)
    reach = last if x.param[0] == "end" else last + 1
    return first + timedelta(days=min(d.day, reach) - 1)


def _period(x: X, v: list) -> object:
    start = period_start(v[0], x.param[0])
    if x.op == "period_start":
        return start
    return next_period(start, x.param[0]) - timedelta(days=1)


def _part(x: X, v: list) -> object:
    d = v[0]
    return {
        "weekday": lambda: d.isoweekday(),
        "year": lambda: d.year,
        "month": lambda: d.month,
        "day_of_month": lambda: d.day,
        "day_number": lambda: (d - _EPOCH).days,
        "quarter": lambda: (d.month - 1) // 3 + 1,
        "iso_week": lambda: d.isocalendar().week,
        "iso_year": lambda: d.isocalendar().year,
    }[x.op]()


_FUNCTIONS: dict[str, Callable[[X, list], object]] = {
    "eq": _cmp(lambda a, b: a == b),
    "ne": _cmp(lambda a, b: a != b),
    "lt": _cmp(lambda a, b: a < b),  # type: ignore[operator]
    "le": _cmp(lambda a, b: a <= b),  # type: ignore[operator]
    "gt": _cmp(lambda a, b: a > b),  # type: ignore[operator]
    "ge": _cmp(lambda a, b: a >= b),  # type: ignore[operator]
    "add": _add,
    "sub": _add,
    "mul": lambda x, v: v[0] * v[1],
    "div": _divided,
    "percent": _divided,
    "round": lambda x, v: _mode(float(v[0]), x.param[0]),
    "abs": lambda x, v: abs(v[0]),
    "mod": _mod,
    "least": lambda x, v: min(v[0], v[1]),
    "greatest": lambda x, v: max(v[0], v[1]),
    "days_between": lambda x, v: (v[1] - v[0]).days,
    "count_days": _count_days,
    "months_between": _months_between,
    "add_months": _add_months,
    "period_start": _period,
    "period_end": _period,
    **{
        p: _part
        for p in ("weekday", "year", "month", "day_of_month", "day_number", "quarter", "iso_week", "iso_year")
    },
    "length": lambda x, v: len(v[0]),
    "trim": lambda x, v: v[0].strip(" "),
    "contains": lambda x, v: v[1] in v[0],
    "starts_with": lambda x, v: v[0].startswith(v[1]),
    "ends_with": lambda x, v: v[0].endswith(v[1]),
}
