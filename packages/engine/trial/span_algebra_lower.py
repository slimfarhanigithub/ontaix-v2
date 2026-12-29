"""The plan of the drafting route written in the plan algebra, with the same figure on every data.

The route's plan (`span_draft_plan`) keeps its own front end: a request drafted under an earlier
version is read and checked as before, then written here in the algebra, which every backend
evaluates. The writing is one for one except where the route's plan says in one construct what
the algebra says in two:

    places, regions                  a list source
    {"years": [a, b]}                periods of a year from 1 January of a to 31 December of b
    {"pairs": S}                     the cross of S with itself, suffixes _a and _b, kept where the
                                     first row comes first in the order of the key of S
    calc, window                     one derive or window per entry, so a join a later entry needs
                                     can stand between them
    top                              order with take and skip
    ["from", S, AGG]                 a one-row step grouping S on nothing, joined on nothing
    ["rows", AGG], ["parents", AGG]  a step grouping the rows (or parents) on the column that ties
                                     them to this place, region or parent, joined left on it; a
                                     count or a sum of none is 0
    ["exists", S, cols, window]      a mark join on those columns, the day window as its condition
    days gap, days both, calendar_days, day, daynum, months, shift, month_end, null, distinct
                                     days_between, count_days, day_of_month, day_number,
                                     months_between, add_months, period_end, is_undefined,
                                     count_distinct
    the answer                       a last step over one row that derives it from such joins

The names this writing adds start with a prefix no name of the plan starts with.
"""

from __future__ import annotations

from trial.span_draft_catalog import PARENTS, PLACES, REGIONS, ROWS, Catalog


class LowerError(ValueError):
    """A plan of the route that has no writing in the algebra."""


_MONTH_RULE = {"clamped": "end", "day": "day", "calendar": "calendar"}
_SHIFT_RULE = {"clamped": "end", "next": "next"}
_COUNTED = ("count", "distinct", "sum")


def lower(plan: dict, cat: Catalog) -> dict:
    """The algebra plan of a route plan that `span_draft_plan.compile_plan` admits."""
    return _Lower(plan, cat).plan()


class _Context:
    """Where an expression is written: the operations to put before the one it stands in."""

    def __init__(self, unit: str | None):
        self.unit = unit
        self.prelude: list[dict] = []


class _Lower:
    def __init__(self, plan: dict, cat: Catalog):
        self.source_plan = plan
        self.cat = cat
        self.out: list[dict] = []
        self.info: dict[str, tuple[str | None, tuple[str, ...]]] = {}  # step: (unit, key)
        words = _strings(plan)
        self.prefix = next(
            p for p in ("zq", "zv", "zx", "zz", "yq", "yv") if not any(w.startswith(p) for w in words)
        )
        self.count = 0

    def fresh(self) -> str:
        self.count += 1
        return f"{self.prefix}{self.count}"

    def plan(self) -> dict:
        for step in self.source_plan.get("steps", []):
            self.step(step)
        unit = self.fresh()
        self.out.append({"name": unit, "from": ROWS, "do": [{"group": [], "agg": {self.fresh(): ["count"]}}]})
        ctx = _Context(None)
        value = self.expr(self.source_plan["answer"], ctx)
        answer, last = self.fresh(), self.fresh()
        self.out.append({"name": last, "from": unit, "do": [*ctx.prelude, {"derive": {answer: value}}]})
        return {
            "steps": self.out,
            "answer": {"step": last, "column": answer},
            "empty": self.source_plan.get("empty", 0),
        }

    def step(self, step: dict) -> None:
        name, src = step["name"], step["from"]
        ops: list[dict] = []
        if isinstance(src, dict) and "years" in src:
            low, high = src["years"]
            source: object = {"periods": "year", "from": f"{low:04d}-01-01", "to": f"{high:04d}-12-31"}
            unit, key = None, ("year",)
        elif isinstance(src, dict) and "pairs" in src:
            other = src["pairs"]
            source = {"cross": [{"source": other, "suffix": "_a"}, {"source": other, "suffix": "_b"}]}
            other_key = self.info[other][1]
            tests = []
            for at, k in enumerate(other_key):
                same = [["eq", f"{e}_a", f"{e}_b"] for e in other_key[:at]]
                tests.append(["and", *same, ["lt", f"{k}_a", f"{k}_b"]])
            ops.append({"filter": ["or", *tests]})
            unit, key = None, (*(f"{k}_a" for k in other_key), *(f"{k}_b" for k in other_key))
        elif src in (PLACES, REGIONS):
            source = {"list": src}
            unit, key = src, self.cat.key(src)
        elif src in (ROWS, PARENTS):
            source = src
            unit, key = (PARENTS if src == PARENTS else None), self.cat.key(src)
        else:
            source = src
            unit, key = self.info[str(src)]
        for op in step.get("do", []):
            if "filter" in op:
                ctx = _Context(unit)
                cond = self.expr(op["filter"], ctx)
                ops += [*ctx.prelude, {"filter": cond}]
            elif "calc" in op:
                for col, node in op["calc"].items():
                    ctx = _Context(unit)
                    value = self.expr(node, ctx)
                    ops += [*ctx.prelude, {"derive": {col: value}}]
            elif "window" in op:
                for col, node in op["window"].items():
                    ctx = _Context(unit)
                    win = dict(node)
                    if "of" in win:
                        win["of"] = self.expr(win["of"], ctx)
                    ops += [*ctx.prelude, {"window": {col: win}}]
            elif "group" in op:
                ctx = _Context(unit)
                aggs = {col: self.agg(node, ctx) for col, node in op.get("agg", {}).items()}
                ops += [*ctx.prelude, {"group": op["group"], "agg": aggs}]
                unit, key = None, tuple(op["group"])
            elif "join" in op:
                ops.append(
                    {
                        "join": {
                            "step": op["join"]["step"],
                            "kind": "left",
                            "on": [[c, c] for c in op["join"]["on"]],
                        }
                    }
                )
            elif "top" in op:
                top = op["top"]
                ops.append({"order": top["order"], "take": top.get("n", 1), "skip": top.get("skip", 0)})
            else:
                raise LowerError(f"an operation with no writing: {sorted(op)}")
        self.out.append({"name": name, "from": source, "do": ops})
        self.info[name] = (unit, key)

    def source_of(self, name: str) -> object:
        return {"list": name} if name in (PLACES, REGIONS) else name

    def agg(self, node: list, ctx: _Context) -> list:
        fn, args = node[0], node[1:]
        if fn == "count":
            return ["count", *(self.expr(a, ctx) for a in args)]
        if fn in ("first", "last"):
            rest = [self.expr(args[2], ctx)] if len(args) == 3 else []
            return [fn, self.expr(args[0], ctx), args[1], *rest]
        name = "count_distinct" if fn == "distinct" else fn
        return [name, *(self.expr(a, ctx) for a in args)]

    def helper(self, source: object, node: list, by: list[str]) -> tuple[str, str]:
        """A step that groups a source on `by` with one aggregate: its name and that of its value."""
        inner = _Context(None)
        agg = self.agg(node, inner)
        value, name = self.fresh(), self.fresh()
        self.out.append(
            {"name": name, "from": source, "do": [*inner.prelude, {"group": by, "agg": {value: agg}}]}
        )
        return name, value

    def expr(self, node: object, ctx: _Context) -> object:
        if not isinstance(node, list) or not node or not isinstance(node[0], str):
            return node
        op, args = node[0], node[1:]
        if op == "in":
            return ["in", self.expr(args[0], ctx), args[1]]
        if op == "null":
            return ["is_undefined", self.expr(args[0], ctx)]
        if op == "date":
            return args[0]
        if op == "days":
            pair = [self.expr(a, ctx) for a in args[:2]]
            return ["days_between", *pair] if args[2] == "gap" else ["count_days", *pair]
        if op == "calendar_days":
            pair = [self.expr(a, ctx) for a in args[:2]]
            return ["count_days", *pair, *args[2:]]
        if op == "day":
            return ["day_of_month", self.expr(args[0], ctx)]
        if op == "daynum":
            return ["day_number", self.expr(args[0], ctx)]
        if op == "months":
            return ["months_between", self.expr(args[0], ctx), self.expr(args[1], ctx), _MONTH_RULE[args[2]]]
        if op == "shift":
            n = args[1]
            months = n if args[2] == "months" else (n * 12 if type(n) is int else ["mul", n, 12])
            return ["add_months", self.expr(args[0], ctx), self.expr(months, ctx), _SHIFT_RULE[args[3]]]
        if op == "month_end":
            return ["period_end", self.expr(args[0], ctx), "month"]
        if op in ("div", "percent", "round"):
            return [op, *(self.expr(a, ctx) for a in args[:-1]), args[-1]]
        if op == "exists":
            mark = self.fresh()
            join: dict = {"step": args[0], "kind": "mark", "on": [[c, c] for c in args[1]], "as": mark}
            if len(args) == 3:
                day, low, high = args[2]
                join["where"] = [
                    "and",
                    ["ge", ["their", day], ["add", day, low]],
                    ["le", ["their", day], ["add", day, high]],
                ]
            ctx.prelude.append({"join": join})
            return mark
        if op == "from":
            source, agg = args
            step, value = self.helper(self.source_of(source), agg, [])
            ctx.prelude.append({"join": {"step": step, "kind": "inner", "on": []}})
            return value
        if op in ("rows", "parents"):
            if ctx.unit is None:
                raise LowerError(f"{op} outside a step over parents, places or regions")
            link = self.cat.key(ctx.unit)[0]
            table = ROWS if op == "rows" else PARENTS
            step, value = self.helper(table, args[0], [link])
            ctx.prelude.append({"join": {"step": step, "kind": "left", "on": [[link, link]]}})
            return ["coalesce", value, 0] if args[0][0] in _COUNTED else value
        return [op, *(self.expr(a, ctx) for a in args)]


def _strings(node: object) -> set[str]:
    if isinstance(node, str):
        return {node}
    if isinstance(node, dict):
        return set(node) | set().union(*(_strings(v) for v in node.values()))
    if isinstance(node, list):
        return set().union(*(_strings(v) for v in node)) if node else set()
    return set()
