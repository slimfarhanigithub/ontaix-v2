"""The plain wording of a checked plan of the algebra, for the comparison call and for review.

Every step reads as "Step s: take <source>; then <operation>; ...", every operation and function in
the same words wherever it stands, and the answer as the value of one column of the one row of a
step. The wording names columns as the plan names them and listed values by their names.
"""

from __future__ import annotations

from datetime import date

from trial.span_algebra import Agg, Checked, Op, Source, Win, X
from trial.span_draft_catalog import DATE, PARENTS, ROWS, STATE, Catalog

_CMP = {
    "eq": "is",
    "ne": "is not",
    "lt": "is below",
    "le": "is at most",
    "gt": "is above",
    "ge": "is at least",
}
_MODE = {
    "exact": "as a decimal",
    "floor": "rounded down",
    "ceil": "rounded up",
    "trunc": "cut towards zero",
    "nearest": "rounded to the nearest whole number, a half away from zero",
}
_WEEKDAYS = ("", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_PARTS = {
    "weekday": "the weekday of {d} (1 Monday to 7 Sunday)",
    "year": "the year of {d}",
    "month": "the month of {d}",
    "day_of_month": "the day of the month of {d}",
    "day_number": "the day number of {d} (whole days since 2000-01-01)",
    "quarter": "the quarter of {d} (1 to 4)",
    "iso_week": "the ISO week of {d}",
    "iso_year": "the ISO week-year of {d}",
}


def render(plan: Checked, cat: Catalog) -> str:
    """The plan in plain lines, one per step and one for the answer."""
    return _Text(plan, cat).plan()


class _Text:
    def __init__(self, plan: Checked, cat: Catalog):
        self.plan_ = plan
        self.cat = cat
        self.names = {code: name for name, code in cat.states}
        self.narrowed: dict[str, bool] = {}

    def plan(self) -> str:
        lines = []
        for step in self.plan_.steps:
            parts = [f"Step {step.name}: take {self.source(step.source)}"]
            parts += [self.op(op) for op in step.ops]
            lines.append("; then ".join(parts) + ".")
            self.narrowed[step.name] = any(
                op.kind in ("filter", "order", "join") and op.join != "left" for op in step.ops
            )
        name, column = self.plan_.answer
        lines.append(
            f"Answer: {column} of the one row of step {name}. When there is no row, or {column} is "
            f"undefined, the answer is {self.plan_.empty}."
        )
        return "\n".join(lines)

    # --- sources ------------------------------------------------------------------------------
    def source(self, src: Source) -> str:
        cat = self.cat
        if src.kind == "table":
            if src.name == ROWS:
                return f"the {cat.item} rows"
            assert src.name == PARENTS
            return f"the {cat.entity} records, each once, also one without any {cat.item}"
        if src.kind == "list":
            what = {"places": cat.role("area").name, "regions": "region", "states": "state"}[src.name]
            return f"the listed {what} values, each once, also one without any row"
        if src.kind == "step":
            if self.narrowed.get(src.name):
                return f"the rows that remain at the end of step {src.name}"
            return f"the rows of step {src.name}"
        if src.kind == "periods":
            return (
                f"one row per {src.name}, from the {src.name} that holds {self.bound(src.low)} to the "
                f"{src.name} that holds {self.bound(src.high)}, both included, also a {src.name} without "
                f"any row (period is its first day)"
            )
        (a, sa), (b, sb) = src.members
        first = self.source(a) + (f", its columns ending in {sa}" if sa else "")
        second = self.source(b) + (f", its columns ending in {sb}" if sb else "")
        return f"every pair of a row of ({first}) with a row of ({second})"

    def bound(self, bound: object) -> str:
        if isinstance(bound, date):
            return bound.isoformat()
        assert isinstance(bound, tuple)
        return f"{bound[1]} of the one row of step {bound[0]}"

    # --- operations ---------------------------------------------------------------------------
    def op(self, op: Op) -> str:
        if op.kind == "filter":
            assert op.cond is not None
            return f"keep only the rows where {self.x(op.cond)}"
        if op.kind == "derive":
            return "add " + "; ".join(f"{n} = {self.x(e)}" for n, e in op.items)
        if op.kind == "group":
            if not op.columns:
                # One row of all the rows the step has here: what it counts are those rows, not
                # the one row it makes.
                these = "".join(
                    f"; {n} = {self.agg(a, 'rows the step has before it makes this one row')}"
                    for n, a in op.items
                )
                return "make exactly one row in all" + these
            aggs = "".join(f"; {n} = {self.agg(a)}" for n, a in op.items)
            named = ", ".join(op.columns)
            return (
                f"make one row per {named} that occurs among these rows: only a {named} with at least one "
                f"of these rows takes part, and one without any has no row at all" + aggs
            )
        if op.kind == "join":
            same = ", ".join(m if m == t else f"{m} (its {t})" for m, t in op.pairs)
            match = f"a row with the same {same}" if op.pairs else "a row"
            if op.cond is not None:
                match += f" where {self.x(op.cond)}"
            if op.join == "left":
                cols = ", ".join(n for n, _ in op.added) or "none"
                where = f" where {self.x(op.cond)}" if op.cond is not None else ""
                if not op.pairs:
                    # A step of at most one row, read on every row.
                    return (
                        f"give each row the columns {cols} of the one row of step {op.step}{where} "
                        "(undefined where it has none)"
                    )
                return (
                    f"give each row the columns {cols} of the row of step {op.step} that has the same "
                    f"{same}{where} (undefined where there is none)"
                )
            if op.join == "inner":
                cols = ", ".join(n for n, _ in op.added) or "none"
                return (
                    f"keep only the rows for which step {op.step} has {match}, and give them its "
                    f"columns {cols}"
                )
            if op.join == "semi":
                return f"keep only the rows for which step {op.step} has {match}"
            if op.join == "anti":
                return f"keep only the rows for which step {op.step} has no {match.removeprefix('a ')}"
            return f"add {op.mark} = whether step {op.step} has {match} (true or false)"
        if op.kind == "order":
            n, k = op.take, op.skip
            which = f"the first {n} row{'s' if n > 1 else ''}" if not k else f"rows {k + 1} to {k + n}"
            return f"keep only {which} in the order {self.order(op.order)}"
        if op.kind == "window":
            return "add " + "; ".join(f"{n} = {self.window(w)}" for n, w in op.items)
        if op.kind == "distinct":
            return f"keep one row per different combination of {', '.join(op.columns)}"
        word = {
            "union": f"add the rows of step {op.step} that are not here yet, each different row once",
            "intersect": f"keep only the rows that step {op.step} also has, each different row once",
            "except": f"remove the rows that step {op.step} has, each different row once",
        }[op.join]
        return word

    def order(self, order: tuple[tuple[str, str], ...]) -> str:
        return ", then ".join(f"{c} {'ascending' if d == 'asc' else 'descending'}" for c, d in order)

    def window(self, w: Win) -> str:
        where = f"within the same {', '.join(w.per)}" if w.per else "over all rows"
        if w.fn in ("row_number", "rank", "dense_rank"):
            word = {
                "row_number": "the position of the row",
                "rank": "the rank of the row (equal rows share a rank, the next rank is skipped)",
                "dense_rank": "the rank of the row (equal rows share a rank, no rank is skipped)",
            }[w.fn]
            return f"{word} {where} in the order {self.order(w.order)}"
        of = self.x(w.of) if w.of is not None else ""
        if w.fn in ("lag", "lead"):
            side = "before" if w.fn == "lag" else "after"
            places = (
                "the previous row"
                if w.offset == 1 and w.fn == "lag"
                else "the next row"
                if w.offset == 1
                else f"the row {w.offset} places {side} this one"
            )
            return (
                f"{of} of {places} {where} in the order {self.order(w.order)} (undefined where there is none)"
            )
        if w.fn in ("first", "last"):
            return f"{of} of the {w.fn} row {where} in the order {self.order(w.order)}"
        among = "" if not w.per else " " + where
        if not w.order:
            frame = f"over all rows{among}"
        elif w.frame is None:
            frame = f"over the rows{among} from the first up to this one in the order {self.order(w.order)}"
        elif w.frame == "before":
            frame = (
                f"over the rows{among} before this one in the order {self.order(w.order)}, without this one"
            )
        else:
            rows = int(w.frame) - 1  # type: ignore[call-overload]
            frame = (
                f"over this row and the {rows} rows before it{among} in the order "
                f"{self.order(w.order)} (fewer at the start)"
            )
        if w.fn == "count":
            return f"the number of rows {frame}"
        word = {"sum": "the sum", "min": "the smallest", "max": "the largest", "avg": "the average"}[w.fn]
        return f"{word} of {of} {frame} (undefined over no value)"

    def agg(self, a: Agg, rows: str = "rows") -> str:
        where = f" over the {rows} where {self.x(a.cond)}" if a.cond is not None else ""
        if a.fn == "count":
            return f"the number of {rows}" + (f" where {self.x(a.cond)}" if a.cond is not None else "")
        if a.fn == "any":
            return f"whether any row has {self.x(a.cond)}" if a.cond is not None else "whether there is a row"
        if a.fn == "all":
            return (
                f"whether every row has {self.x(a.cond)} (true when there is no row)"
                if a.cond is not None
                else "true"
            )
        assert a.arg is not None
        e = self.x(a.arg)
        if a.fn in ("first", "last"):
            among = f" among the rows where {self.x(a.cond)}" if a.cond is not None else ""
            return (
                f"{e} of the {a.fn} row{among} in the order {self.order(a.order)} "
                "(undefined when there is none)"
            )
        if a.fn == "sum":
            return f"the sum of {e}{where} (0 when there is none)"
        if a.fn == "avg":
            return f"the average of {e}{where} (undefined when there is none)"
        if a.fn == "count_distinct":
            return f"the number of different values of {e}{where}"
        dated = a.arg.kind == DATE
        word = (
            ("earliest" if a.fn == "min" else "latest")
            if dated
            else ("smallest" if a.fn == "min" else "largest")
        )
        return f"the {word} {e}{where} (undefined when there is none)"

    # --- expressions --------------------------------------------------------------------------
    def x(self, x: X) -> str:
        op = x.op
        if op == "lit":
            v = x.args[0]
            if isinstance(v, bool):
                return "true" if v else "false"
            if isinstance(v, date):
                return v.isoformat()
            if isinstance(v, str):
                return self.names.get(v, v) if x.kind == STATE else (f'"{v}"' if x.kind == "text" else v)
            return str(v)
        if op == "col":
            return str(x.args[0])
        if op == "their":
            return f"its {x.args[0]}"
        a = [self.x(arg) for arg in x.args]
        if op in ("and", "or"):
            return "(" + f" {op} ".join(a) + ")"
        if op == "not":
            return f"not ({a[0]})"
        if op in _CMP:
            return f"{a[0]} {_CMP[op]} {a[1]}"
        if op == "in":
            if x.args[0].op == "weekday":
                return f"{a[0]} is one of " + ", ".join(_WEEKDAYS[int(v.args[0])] for v in x.args[1:])
            return f"{a[0]} is one of {', '.join(a[1:])}"
        if op == "between":
            return f"{a[0]} is from {a[1]} to {a[2]}, both ends included"
        if op == "is_undefined":
            return f"{a[0]} is undefined"
        if op in ("add", "sub"):
            if x.kind == DATE:
                return f"the day {a[1]} days {'after' if op == 'add' else 'before'} {a[0]}"
            return f"({a[0]} {'plus' if op == 'add' else 'minus'} {a[1]})"
        if op == "mul":
            return f"({a[0]} times {a[1]})"
        if op in ("div", "percent"):
            lead = "100 times " if op == "percent" else ""
            return f"({lead}{a[0]} divided by {a[1]}, {_MODE[x.param[0]]}; undefined when the divisor is 0)"
        if op == "round":
            return f"({a[0]}, {_MODE[x.param[0]]})"
        if op == "abs":
            return f"the size of {a[0]} without its sign"
        if op == "mod":
            return (
                f"the remainder of {a[0]} divided by {a[1]} (with the sign of {a[0]}; undefined when "
                f"{a[1]} is 0)"
            )
        if op in ("least", "greatest"):
            return f"the {'smaller' if op == 'least' else 'larger'} of {a[0]} and {a[1]}"
        if op == "if":
            return f"({a[1]} if {a[0]}, otherwise {a[2]})"
        if op == "coalesce":
            return f"({a[0]}, or {a[1]} when that is undefined)"
        if op == "days_between":
            return f"the whole days from {a[0]} to {a[1]} (the same day is 0, the next day 1)"
        if op == "count_days":
            days = x.param[0]
            only = "" if len(days) == 7 else " that fall on " + ", ".join(_WEEKDAYS[d] for d in days)
            return (
                f"the number of calendar days from {a[0]} to {a[1]}, both included{only} "
                "(0 when the second day is before the first)"
            )
        if op == "months_between":
            rule = x.param[0]
            if rule == "calendar":
                said = f"the calendar months from the month of {a[0]} to the month of {a[1]}"
            elif rule == "day":
                said = (
                    f"the whole months from {a[0]} to {a[1]}: a month ends on the same day of the month "
                    f"as {a[0]}, "
                    "and a day of the month that the later month lacks is never reached"
                )
            else:
                said = (
                    f"the whole months from {a[0]} to {a[1]}: n months after {a[0]} keeps its day of the "
                    "month, or is "
                    "the last day of a shorter month"
                )
            return said + " (undefined when the second day is before the first)"
        if op == "add_months":
            lacks = "the last day of that month" if x.param[0] == "end" else "the first day of the next month"
            return (
                f"the day {a[1]} months after {a[0]} (where that month lacks the day of the month of "
                f"{a[0]}: {lacks})"
            )
        if op in ("period_start", "period_end"):
            return f"the {'first' if op == 'period_start' else 'last'} day of the {x.param[0]} of {a[0]}"
        if op in _PARTS:
            return _PARTS[op].format(d=a[0])
        if op == "length":
            return f"the number of characters of {a[0]}"
        if op == "trim":
            return f"{a[0]} without the spaces at its start and end"
        word = {"contains": "contains", "starts_with": "starts with", "ends_with": "ends with"}[op]
        return f"{a[0]} {word} {a[1]}"
