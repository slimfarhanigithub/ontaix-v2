"""Lower one parsed synthesis program to the released typed plan language.

A pure function of the program, the grounded meanings and the kind of
release. It emits only operations the released compiler already accepts:
filter, derive, group and window steps, a parent grain with detail rollups,
and one final scalar that the compiler wraps so empty input is zero.

Grain is not the model's choice. On a related release a program grouped by
entity, without ranking, is lowered at parent grain: every permitted parent
is one row, details are rolled up with zero for parents without matches, and
a parent amount is summed once per qualifying parent. A keep that names only
parent regions becomes a parent condition. Everything else is lowered on
detail rows, where an entity is only known through its rows, so a test that
admits zero matches is lowered there only when every entity in scope is
enumerated: on an event release, without an earlier row filter or ranking,
and with a row predicate (the same rule as the stage compiler). A related
release never lowers such a test at detail grain. Any form that cannot be
represented raises; nothing is repaired or guessed.
"""

from __future__ import annotations

from ontaix_engine.analytics.expressions import require
from trial.stage_graph import conj
from trial.synth_ground import Bound, Grounded, Value
from trial.synth_program import Program


def admits_zero(op: str, n: int) -> bool:
    """Whether a group with no matching rows passes [op, measure, n]."""
    return {"ge": 0 >= n, "gt": 0 > n, "le": 0 <= n, "lt": 0 < n, "eq": n == 0, "ne": n != 0}[op]


class _Names:
    def __init__(self) -> None:
        self.next = 0

    def __call__(self) -> str:
        require(self.next < 10)
        self.next += 1
        return f"v{self.next - 1}"


def _values(g: Grounded, x: tuple) -> list[Value]:
    """The released values a row tree names, in order. Raises on an unknown reference."""
    kind = x[0]
    if kind == "p":
        require(1 <= x[1] <= len(g.values))
        return [g.values[x[1] - 1]]
    if kind in ("n", "opened"):
        return []
    if kind == "day":
        return [] if x[3] is None else _values(g, x[3])
    if kind == "not":
        return _values(g, x[1])
    return [v for y in x[1] for v in _values(g, y)]


def regional(g: Grounded, x: tuple) -> bool:
    """A row test that only names parent regions: pN, not pN, or a membership of regions."""
    if x[0] == "p":
        return _values(g, x)[0].kind == "region"
    if x[0] == "not":
        return regional(g, x[1])
    if x[0] == "or":
        return all(regional(g, y) for y in x[1])
    return False


def _regions(g: Grounded, x: tuple | None) -> bool:
    return x is not None and any(v.kind == "region" for v in _values(g, x))


def _measure_rows(m: tuple | str) -> list:
    return [] if isinstance(m, str) or m[-1] is None else [m[-1]]


def _test_rows(p: Program) -> list:
    """Every row tree inside a qualifying test, the ranking or the report."""
    out: list = []
    for t in p.qualify:
        if t[0] in ("any", "none", "all"):
            out.append(t[1])
        elif t[0] == "bound":
            out += _measure_rows(t[2])
        elif t[0] == "cmp":
            out += _measure_rows(t[2]) + _measure_rows(t[3])
    rep = p.report
    if rep[0] in ("max", "min"):
        out += _measure_rows(rep[1])
    elif rep[0] == "value":
        out += _measure_rows(rep[1]) + ([] if rep[2] is None else _measure_rows(rep[2]))
    if p.rank is not None and p.rank[2] is not None:
        out.append(p.rank[2])
    return out


def parent_grain(g: Grounded, p: Program) -> bool:
    """Whether a related program is lowered with one row per permitted parent."""
    if p.group != ("entity",) or p.rank is not None or p.after:
        return False
    rep = p.report
    if rep[0] == "value" and rep[1][0] == "distinct" and rep[1][1] != "entity":
        return False
    for row in p.before:
        parts = row[1] if row[0] == "and" else (row,)
        if any(_regions(g, x) and not regional(g, x) for x in parts):
            return False
    return not any(_regions(g, x) for x in _test_rows(p))


class _Lower:
    def __init__(self, g: Grounded, p: Program, grain: str, windows: bool = False):
        self.g = g
        self.p = p
        self.grain = grain  # event, detail or parent
        self.name = _Names()
        self.windows = windows

    def value(self, i: int) -> Value:
        require(1 <= i <= len(self.g.values))
        return self.g.values[i - 1]

    def bound(self, i: int) -> Bound:
        require(1 <= i <= len(self.g.bounds))
        return self.g.bounds[i - 1]

    def pred(self, x: tuple, win: dict | None, region: bool = False) -> object:
        """One row predicate. A day comparison adds a per-entity window output to win."""
        kind = x[0]
        if kind == "p":
            v = self.value(x[1])
            require(v.kind != "region" or region or self.grain == "detail")
            return v.test
        if kind == "n":
            b = self.bound(x[1])
            require(x[2] in ("units", "cents"))
            return [b.op, x[2], b.value]
        if kind == "opened":
            # Opt-in: the row's day against its own parent's opening day, a field of every detail
            # row of a related release. Inside a parent rollup the parent's day is not a row
            # field, so that form is not lowered.
            require(self.windows and self.grain == "detail" and x[1] in ("gt", "ge", "lt", "le"))
            op = x[1]
            gap = ["days", "opened", "day"] if op in ("gt", "ge") else ["days", "day", "opened"]
            limits = [self.bound(i) for i in x[2:]]
            require(len(limits) <= 2 and all(b.window and b.unit == "days" for b in limits))
            if len(limits) == 2:
                low, high = limits
                require(low.op == "ge" and high.op == "le" and low.value <= high.value)
            return conj([op, "day", "opened"], *([b.op, gap, b.value] for b in limits))
        if kind == "day":
            op, which, inner = x[1], x[2], x[3]
            # A window output cannot reference another output of the same window.
            if win is None:
                raise ValueError("Nested day comparison")
            base = "day" if inner is None else ["if", self.pred(inner, None), "day"]
            v = self.name()
            win[v] = ["min" if which == "first" else "max", base]
            if len(x) == 4:
                return [op, "day", v]
            # Opt-in day window: the order of the row and its anchor, and the days between them
            # (expressions.days: end minus start) bounded by the window number.
            require(self.windows and len(x) in (5, 6) and op in ("gt", "ge", "lt", "le"))
            gap = ["days", v, "day"] if op in ("gt", "ge") else ["days", "day", v]
            limits = [self.bound(i) for i in x[4:]]
            require(all(b.window and b.unit == "days" for b in limits))
            if len(limits) == 2:
                # A two-sided window: both endpoints, inclusive, in the cue's direction.
                low, high = limits
                require(low.op == "ge" and high.op == "le" and low.value <= high.value)
            return conj([op, "day", v], *([b.op, gap, b.value] for b in limits))
        if kind == "not":
            return ["not", self.pred(x[1], win, region)]
        parts = [self.pred(y, win, region) for y in x[1]]
        if kind == "and":
            return conj(*parts)
        require(kind == "or")
        return ["or", *parts]

    def agg(self, m: tuple, win: dict) -> list:
        kind = m[0]
        if kind == "rows":
            return ["count"] if m[1] is None else ["count_if", self.pred(m[1], win)]
        field = m[1]
        if m[2] is None:
            return [kind, field]
        test = self.pred(m[2], win)
        return ["sum", ["if", test, field, 0]] if kind == "sum" else ["distinct", ["if", test, field]]

    def filter(self, steps: list, row: tuple) -> None:
        win: dict = {}
        test = self.pred(row, win)
        if win:
            steps.append(["window", ["entity"], win])
        steps.append(["filter", test])

    def tests(self, outputs: dict, conds: list, parents: list, win: dict) -> list[bool]:
        """Group tests as rollup or group outputs and conditions.

        Returns, for every test a group with no matching rows would pass,
        whether that test has a row predicate.
        """
        zero: list[bool] = []
        for t in self.p.qualify:
            kind = t[0]
            if kind in ("any", "none", "all"):
                test = self.pred(t[1], win)
                v = self.name()
                outputs[v] = ["count_if", test]
                if kind == "any":
                    conds.append(["ge", v, 1])
                elif kind == "none":
                    conds.append(["eq", v, 0])
                    zero.append(True)
                else:
                    n = self.name()
                    outputs[n] = ["count"]
                    conds += [["eq", v, n], ["ge", n, 1]]
            elif kind == "parent":
                v = self.value(t[1])
                require(v.kind == "region")
                parents.append(["not", v.test] if t[2] else v.test)
            elif kind == "bound":
                b = self.bound(t[1])
                if t[2] == "budget":
                    require(self.grain == "parent")
                    conds.append([b.op, "budget", b.value])
                    continue
                a = self.agg(t[2], win)
                v = self.name()
                outputs[v] = a
                conds.append([b.op, v, b.value])
                if admits_zero(b.op, b.value):
                    zero.append(t[2][-1] is not None)
            else:
                _, op, left, right = t
                a = self.agg(left, win)
                v = self.name()
                outputs[v] = a
                if right == "budget":
                    require(self.grain == "parent")
                    conds.append([op, v, "budget"])
                    continue
                b = self.agg(right, win)
                w = self.name()
                outputs[w] = b
                conds.append([op, v, w])
                if op in ("ge", "le", "eq"):
                    zero.append(left[-1] is not None and right[-1] is not None)
        return zero

    def plan(self, steps: list, result: list) -> dict:
        plan: dict = dict(steps=steps, result=result)
        if self.grain == "detail":
            plan["grain"] = "detail"
        return plan

    def parent(self) -> dict:
        p, g = self.p, self.g
        require(parent_grain(g, p))
        before: list = []
        parents: list = []
        for row in p.before:
            parts = row[1] if row[0] == "and" else (row,)
            rest = [x for x in parts if not regional(g, x)]
            # A parent region restricts parents, never single rows.
            parents += [self.pred(x, None, region=True) for x in parts if regional(g, x)]
            if rest:
                self.filter(before, rest[0] if len(rest) == 1 else ("and", tuple(rest)))
        outputs: dict = {}
        conds: list = []
        win: dict = {}
        self.tests(outputs, conds, parents, win)
        rep = p.report
        kind = rep[0]
        derive = None
        peak = None
        if kind == "groups":
            result = ["count"]
        elif kind == "budget":
            result = ["sum", "budget"]
        elif kind in ("max", "min"):
            a = self.agg(rep[1], win)
            v = self.name()
            outputs[v] = a
            w = self.name()
            peak = ["group", [], {w: [kind, v]}]
            result = ["sum", w]
        else:
            _, m, minus = rep
            a = self.agg(m, win)
            v = self.name()
            outputs[v] = a
            result = ["sum", v]
            if minus == "budget":
                c = self.name()
                derive, result = {c: ["sub", v, "budget"]}, ["sum", c]
            elif minus is not None:
                require(minus[0] != "distinct" and m[0] != "distinct")
                b = self.agg(minus, win)
                w = self.name()
                outputs[w] = b
                c = self.name()
                derive, result = {c: ["sub", v, w]}, ["sum", c]
        if before and not p.qualify and kind in ("groups", "budget"):
            # Rows kept before grouping ask for parents with at least one such row.
            v = self.name()
            outputs[v] = ["count"]
            conds.append(["ge", v, 1])
        if win:
            before.append(["window", ["entity"], win])
        require(bool(outputs) or not before)
        steps: list = []
        guard = conj(*parents, *conds)
        if guard is not None:
            steps.append(["filter", guard])
        if derive is not None:
            steps.append(["derive", derive])
        if peak is not None:
            steps.append(peak)
        plan: dict = dict(grain="parent", steps=steps, result=result)
        if outputs:
            plan["rollup"] = outputs
        if before:
            plan["before"] = before
        return plan

    def detail(self) -> dict:
        p, g = self.p, self.g
        require(not g.include_empty)
        steps: list = []
        for row in p.before:
            self.filter(steps, row)
        if p.rank is not None:
            which, overall, cond = p.rank
            if cond is not None:
                self.filter(steps, cond)
            v = self.name()
            extreme = ["min" if which == "first" else "max", "day"]
            steps.append(["window", [] if overall else ["entity"], {v: extreme}])
            steps.append(["filter", ["eq", "day", v]])
        for row in p.after:
            self.filter(steps, row)
        rep = p.report
        kind = rep[0]
        require(kind != "budget" and not (kind == "value" and rep[2] == "budget"))
        if not p.group:
            require(kind == "value" and not p.qualify)
            _, m, minus = rep
            if minus is None:
                if m[-1] is not None:
                    self.filter(steps, m[-1])
                return self.plan(steps, ["count"] if m[0] == "rows" else [m[0], m[1]])
            require(m[0] != "distinct" and minus[0] != "distinct")
            win: dict = {}
            a = self.agg(m, win)
            v = self.name()
            b = self.agg(minus, win)
            w = self.name()
            c = self.name()
            if win:
                steps.append(["window", ["entity"], win])
            steps += [["group", [], {v: a, w: b}], ["derive", {c: ["sub", v, w]}]]
            return self.plan(steps, ["sum", c])

        keys = list(p.group)
        outputs: dict = {}
        conds: list = []
        parents: list = []
        win = {}
        zero = self.tests(outputs, conds, parents, win)
        if zero:
            # Entities, days and places are only known through their rows.
            require(self.grain == "event" and not p.before and not p.after and p.rank is None)
            require(all(zero))
        if parents:
            # A parent region is constant per entity: it removes whole entities.
            require(keys == ["entity"])
            steps.append(["filter", conj(*parents)])
        if kind == "groups":
            require(len(keys) == 1)
            if outputs:
                if win:
                    steps.append(["window", ["entity"], win])
                steps += [["group", keys, outputs], ["filter", conj(*conds)]]
            return self.plan(steps, ["distinct", keys[0]])
        if kind in ("max", "min"):
            a = self.agg(rep[1], win)
            v = self.name()
            outputs[v] = a
            if win:
                steps.append(["window", ["entity"], win])
            steps.append(["group", keys, outputs])
            if conds:
                steps.append(["filter", conj(*conds)])
            w = self.name()
            steps.append(["group", [], {w: [kind, v]}])
            return self.plan(steps, ["sum", w])
        _, m, minus = rep
        # A grouping that no test consumes would only restate an ungrouped total.
        require(bool(conds))
        if m[0] == "distinct":
            require(minus is None)
            if m[1] in keys and m[2] is None:
                if win:
                    steps.append(["window", ["entity"], win])
                steps += [["group", keys, outputs], ["filter", conj(*conds)]]
                return self.plan(steps, ["distinct", m[1]])
            focus = None if m[2] is None else self.pred(m[2], win)
            if win:
                steps.append(["window", ["entity"], win])
            # Keep the rows of qualifying groups to count their distinct values.
            steps += [["window", keys, outputs], ["filter", conj(*conds, focus)]]
            return self.plan(steps, ["distinct", m[1]])
        a = self.agg(m, win)
        v = self.name()
        outputs[v] = a
        result = ["sum", v]
        derive = None
        if minus is not None:
            require(minus[0] != "distinct")
            b = self.agg(minus, win)
            w = self.name()
            outputs[w] = b
            c = self.name()
            derive, result = {c: ["sub", v, w]}, ["sum", c]
        if win:
            steps.append(["window", ["entity"], win])
        steps += [["group", keys, outputs], ["filter", conj(*conds)]]
        if derive is not None:
            steps.append(["derive", derive])
        return self.plan(steps, result)


def lower(g: Grounded, p: Program, related: bool, windows: bool = False) -> dict:
    """The typed plan of one program. Deterministic; raises when it cannot be represented.

    `windows` (default off) lowers an opt-in day window ("day>first(R) within nN") with the
    compiler's own day difference; without it such a node raises.
    """
    if related and parent_grain(g, p):
        return _Lower(g, p, "parent", windows).parent()
    return _Lower(g, p, "detail" if related else "event", windows).detail()
