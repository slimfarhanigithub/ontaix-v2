"""What a checked plan of the algebra names and does, as the rules of `span_draft_cover` read it.

The rules read the question's words against facts of the plan. Here those facts are taken from the
algebra's operations, with no reference to a family of questions:

    membership   every order, take, first or last value, rank, position, smallest or largest value
                 taken across the rows of a step whose rows are places, regions or the things the
                 rows belong to, and every average or count across them, with how those members are
                 fixed: by a list (a listed source, the parents), by the data (a group of rows), the
                 two at once (`mixed`: values of the members with rows read onto every listed one),
                 or the same in both readings (`all`); a pick among the years that occur among the
                 rows is the operation `pick:year`
    repeated     a sum or an average of a value of the parent record over detail rows
    pairs        a count of rows that hold a thing once per place it has rows at
    one_row      a count of a step that keeps one row
    ends         gap for days_between; both for count_days, period where both days are written
    backward     a number of days from the day of the row after a day, or to that of the row before
    months, shifts, rounded, weekdays, numbers, dates, states, places, regions, flag, signed, ops

Some picks give the same figure in both readings and are taken back: the largest of a value never
below 0 read as the answer with 0 for no row, the first member in the descending order of such a
value whose value is the answer, inside each member the first by a count of its rows, and a pick
of the members with the largest count of their rows where the answer is proven the same in both
readings (`span_algebra_absent`).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import date

from trial.span_algebra import Agg, Checked, Op, Source, X
from trial.span_algebra_absent import FIRST, LARGEST, same_in_both_readings
from trial.span_algebra_eval import evaluate_expression as _evaluate
from trial.span_draft_catalog import BOOL, DATE, INT, PARENTS, PLACE, REGION, STATE, Catalog
from trial.span_draft_plan import Features

_PARTS = ("weekday", "month", "year", "day_of_month", "quarter", "iso_week", "iso_year")


@dataclass
class _State:
    """A step while its operations are read."""

    groups: dict[str, str] = field(default_factory=dict)  # kind of member: shape
    per: dict[str, dict[str, str]] = field(default_factory=dict)  # column: kind: shape
    record: set[str] = field(default_factory=set)
    never: set[str] = field(default_factory=set)  # never below 0
    positive: set[str] = field(default_factory=set)  # a count of rows, at least 1 per member
    origin: dict[str, tuple[str, str]] = field(default_factory=dict)  # lag or lead: (side, day)
    yearly: set[str] = field(default_factory=set)
    extreme: dict[str, tuple[str, str]] = field(default_factory=dict)  # min or max of one column
    numbered: dict[str, tuple[str, ...]] = field(default_factory=dict)  # row_number: its per columns
    # The value a column has for a member without any matching row: what its aggregate gives on no
    # row, and what is derived from such values.
    empty: dict[str, object] = field(default_factory=dict)
    grouped: tuple[str, ...] = ()
    cut: bool = False
    single: bool = False
    kinds: dict[str, str] = field(default_factory=dict)  # column: type


def features(plan: Checked, cat: Catalog) -> Features:
    """The facts the rules read, for a checked plan."""
    return _Reader(plan, cat).read()


class _Reader:
    def __init__(self, plan: Checked, cat: Catalog):
        self.plan = plan
        self.cat = cat
        self.f = Features()
        self.steps: dict[str, _State] = {}
        self.entity = cat.role("entity").name
        self.area = cat.role("area").name
        self.flag = cat.role("flag").name
        # Picks the answer can take back, by (pick, step read, column): the largest of a value never
        # below 0 over a step, and the first row of a step in the descending order of such a value.
        self.largest: list[tuple[int, str, str]] = []
        self.firsts: list[tuple[int, str, str]] = []
        # Picks that prefer larger counts of rows per member, by (pick, step, shape), taken back
        # where the answer is proven the same whether or not a member without a row takes part.
        self.counted: list[tuple[int, str, str]] = []
        self.current = ""
        self.read_from: dict[str, str] = {}  # step: the step it reads
        self.reads: dict[str, int] = {}  # step: how often other steps read it
        # The picks of a position per group by a count, by (step, column), taken back where the
        # first position is kept; and the picks taken back.
        self.pending: dict[tuple[str, str], list[int]] = {}
        self.dropped: set[int] = set()
        # The shifts by whole years whose day is read only through its year.
        self.yearly_shifts: set[int] = set()

    def read(self) -> Features:
        for step in self.plan.steps:
            self.current = step.name
            self.read_from[step.name] = step.source.name if step.source.kind == "step" else ""
            for name in _reads(step):
                self.reads[name] = self.reads.get(name, 0) + 1
            state = self.source(step.source)
            state.kinds = dict(step.source.out)
            for op in step.ops:
                self.op(op, state)
                state.kinds = dict(op.out)
            self.steps[step.name] = state
        self.f.empty = self.plan.empty
        self.f.numbers.append(self.plan.empty)
        self.answer()
        return self.f

    # --- the answer ---------------------------------------------------------------------------
    def answer(self) -> None:
        name, column = self.plan.answer
        step = next(s for s in self.plan.steps if s.name == name)
        node = None
        for op in step.ops:
            if op.kind == "derive":
                node = dict(op.items).get(column, node)
        while node is not None and node.op in ("coalesce", "round"):
            node = node.args[0]
        self.f.signed = node is not None and node.op == "sub" and node.kind != DATE
        if self.plan.empty == 0:
            found = self.origin(name, column)
            drop: set[int] = set()
            if found is not None:
                fn, read, col = found
                if fn == "max":
                    drop |= {at for at, s, c in self.largest if (s, c) == (read, col)}
                if fn in ("max", "sum") and self.reads.get(read) == 1:
                    drop |= {at for at, s, c in self.firsts if (s, c) == (read, col)}
            # The answer is the lead value of the first row of its own step, in the descending order
            # of a value never below 0.
            drop |= {at for at, s, c in self.firsts if (s, c) == (name, column)}
            self.dropped |= drop
        proven: dict[tuple[str, str], bool] = {}
        for at, step_name, shape in self.counted:
            if (step_name, shape) not in proven:
                proven[(step_name, shape)] = same_in_both_readings(self.plan, step_name, shape)
            if proven[(step_name, shape)]:
                self.dropped.add(at)
        self.f.picks = [p for at, p in enumerate(self.f.picks) if at not in self.dropped]

    def origin(self, name: str, column: str) -> tuple[str, str, str] | None:
        """The aggregate an answer is, as (function, step it reads, column), through a derived copy,
        a coalesce with a written number and a join of a one-row step on nothing."""
        step = next(s for s in self.plan.steps if s.name == name)
        for _ in range(4):
            node = None
            for op in step.ops:
                if op.kind == "derive":
                    node = dict(op.items).get(column, node)
            while node is not None and node.op == "coalesce" and node.args[1].op == "lit":
                node = node.args[0]
            if node is not None:
                if node.op != "col":
                    return None
                column = node.args[0]
                continue
            for op in step.ops:
                if op.kind == "group" and not op.columns and column in dict(op.items):
                    a = dict(op.items)[column]
                    if a.arg is not None and a.arg.op == "col":
                        return a.fn, self.read_from[step.name], a.arg.args[0]
                    return None
                if op.kind == "join" and column in dict(op.added):
                    step = next(s for s in self.plan.steps if s.name == op.step)
                    break
            else:
                return None
        return None

    # --- sources ------------------------------------------------------------------------------
    def source(self, src: Source) -> _State:
        if src.kind == "step":
            found = self.steps[src.name]
            return _State(
                dict(found.groups),
                {k: dict(v) for k, v in found.per.items()},
                set(found.record),
                set(found.never),
                set(found.positive),
                dict(found.origin),
                set(found.yearly),
                dict(found.extreme),
                dict(found.numbered),
                dict(found.empty),
                found.grouped,
                found.cut,
                found.single,
            )
        if src.kind == "table":
            self.f.sources.add(src.name)
            if src.name == PARENTS:
                return _State(groups={"entity": "every"}, grouped=(self.entity,))
            own = {c.name for c in self.cat.parent if c.role != "key"}
            return _State(record=own)
        if src.kind == "list":
            self.f.sources.add(src.name)
            kind = {"places": "place", "regions": "region"}.get(src.name)
            return _State(groups={kind: "every"} if kind else {})
        if src.kind == "periods":
            self.f.ops.add("periods")
            for bound in (src.low, src.high):
                if isinstance(bound, date):
                    if (bound.month, bound.day) in ((1, 1), (12, 31)) and src.name == "year":
                        self.f.numbers.append(bound.year)
                    else:
                        self.f.dates.add(bound.isoformat())
            return _State()
        (left, _), (right, _) = src.members
        if left == right:
            # Pairs of two rows of one source: which members take part decides which pairs there are.
            for kind, shape in self.source(left).groups.items():
                if shape != "all":
                    self.f.spread.append((shape, kind, f"the pairs of {kind} values of a cross"))
            self.f.ops.add("pairs")
            return _State()
        # Every member of one with every member of the other: each of its kinds as its source has it.
        state = _State()
        for member in (left, right):
            for kind, shape in self.source(member).groups.items():
                state.groups[kind] = shape if kind not in state.groups else "mixed"
        return state

    # --- operations ---------------------------------------------------------------------------
    def op(self, op: Op, s: _State) -> None:
        if op.kind == "filter":
            assert op.cond is not None
            self.expr(op.cond, s)
            self.kept(op.cond, s)
            for column in _first_positions(op.cond):
                self.dropped |= set(self.pending.pop((self.current, column), []))
                source = self.read_from.get(self.current, "")
                if (source, column) in self.pending and self.reads.get(source) == 1:
                    self.dropped |= set(self.pending.pop((source, column)))
                if column in s.numbered:
                    s.grouped = s.numbered[column]
            s.cut = True
            return
        if op.kind == "derive":
            for name, e in op.items:
                self.expr(e, s)
                self.derived(name, e, s)
            return
        if op.kind == "group":
            self.group(op, s)
            return
        if op.kind == "join":
            self.join(op, s)
            return
        if op.kind == "order":
            self.f.ops.add("top")
            if (
                any(c in s.yearly for c, _ in op.order)
                and s.grouped
                and all(c in s.yearly for c in s.grouped)
            ):
                self.f.ops.add("pick:year")
            lead = op.order[0]
            before = len(self.f.picks)
            self.pick(
                s, [c for c, _ in op.order], f"a pick of the first rows in the order {_order(op.order)}"
            )
            if op.take == 1 and not op.skip and lead[1] == "desc" and lead[0] in s.never:
                self.firsts += [(at, self.current, lead[0]) for at in range(before, len(self.f.picks))]
            if op.take == 1 and not op.skip and lead[1] == "desc" and lead[0] in s.positive:
                self.counted += [(at, self.current, FIRST) for at in range(before, len(self.f.picks))]
            if op.take > 1:
                self.f.numbers.append(op.take)
            if op.skip:
                self.f.numbers.append(op.skip + 1)
            s.single = s.single or op.take == 1
            s.cut = True
            return
        if op.kind == "window":
            for name, w in op.items:
                self.f.ops.add(f"window:{w.fn}")
                if w.of is not None:
                    self.expr(w.of, s)
                within = {self.kind(c, s) for c in w.per}
                if w.order and w.fn in ("row_number", "rank", "dense_rank", "lag", "lead", "first", "last"):
                    before = len(self.f.picks)
                    self.pick(s, [c for c, _ in w.order] + _names(w.of), f"a {w.fn} in an order", within)
                    lead, direction = w.order[0]
                    if (
                        w.fn in ("row_number", "rank", "dense_rank")
                        and within - {None}
                        and direction == "desc"
                    ):
                        if lead in s.positive:
                            # The first member inside each group by a count of its rows is the same
                            # in both readings, where only that first position is kept.
                            self.pending[(self.current, name)] = list(range(before, len(self.f.picks)))
                    if w.fn == "row_number" and w.per:
                        s.numbered[name] = w.per
                elif w.fn in ("min", "max") and not w.order:
                    self.pick(s, _names(w.of), f"the {w.fn} of a window", within, rows=False)
                if w.fn in ("avg", "count") and not w.order:
                    self.spread(
                        s,
                        None if w.fn == "count" else Agg("avg", w.of, None, (), w.kind),
                        f"the {w.fn} of a window",
                        within,
                    )
                if w.fn in ("lag", "lead") and w.of is not None and w.of.op == "col" and w.order:
                    lead_col, direction = w.order[0]
                    if lead_col == w.of.args[0]:
                        earlier = (w.fn == "lag") == (direction == "asc")
                        s.origin[name] = ("before" if earlier else "after", lead_col)
                if isinstance(w.frame, int):
                    self.f.numbers.append(w.frame)
                if w.fn in ("lag", "lead") and w.offset != 1:
                    self.f.numbers.append(w.offset)
                if w.fn in ("row_number", "rank", "dense_rank", "count"):
                    s.never.add(name)
                s.per[name] = {k: v for k, v in s.groups.items() if k not in within}
            return
        if op.kind == "distinct":
            self.regroup(op.columns, s)
            return

    def kept(self, cond: X, s: _State) -> None:
        """A filter: members kept by a test on their values are those with a matching record; a test
        that a value is not 0 keeps the same members in both readings."""
        referenced = {k for c in _names(cond) for k in s.per.get(c, {})}
        zeroless = {k for c in _not_at_zero(cond) for k in s.per.get(c, {})}
        passes = _at_empty(cond, s)
        if passes is True:
            # A member without any matching row passes the test: the members stay as they are.
            return
        if passes is not _UNKNOWN:
            # A member without any matching row fails the test, in both readings.
            zeroless = referenced

        def kept(shapes: dict[str, str]) -> dict[str, str]:
            return {
                k: "all" if k in zeroless else "matched" if k in referenced and v == "every" else v
                for k, v in shapes.items()
            }

        if referenced:
            s.groups = kept(s.groups)
            s.per = {c: kept(v) for c, v in s.per.items()}

    def derived(self, name: str, e: X, s: _State) -> None:
        per = self.per_of(e, s)
        if per:
            s.per[name] = per
        found = _empty_of(e, s)
        if found is not _UNKNOWN:
            s.empty[name] = found
        if self.never_negative(e, s):
            s.never.add(name)
        if e.op == "year":
            s.yearly.add(name)
        if _names(e) and all(c in s.record for c in _values(e)) and _values(e):
            s.record.add(name)

    def group(self, op: Op, s: _State) -> None:
        self.f.ops.add("group")
        cols = op.columns
        inside = {self.kind(c, s) for c in cols} - {None}
        for name, a in op.items:
            self.f.ops.add(f"agg:{a.fn}")
            for x in (a.arg, a.cond):
                if x is not None:
                    self.expr(x, s)
            self.aggregate(name, a, s, inside, cols)
        shapes: dict[str, str] = {}
        for c in cols:
            kind = self.kind(c, s)
            if kind is None:
                continue
            if kind in s.groups:
                shapes[kind] = s.groups[kind]
            elif kind in ("place", "region") or self.cat.related or s.cut:
                shapes[kind] = "matched"
            else:
                shapes[kind] = "all"
        never = {
            n
            for n, a in op.items
            if a.fn in ("count", "count_distinct")
            or (a.arg is not None and a.fn in ("sum", "min", "max", "avg") and self.never_negative(a.arg, s))
        }
        positive = {n for n, a in op.items if a.fn == "count" and a.cond is None}
        # A condition inside an aggregate gives every member a value, also one with no matching row.
        given = {"all": "every", "matched": "mixed"}
        per: dict[str, dict[str, str]] = {}
        for n, agg in op.items:
            per[n] = {k: given.get(v, v) if _conditioned(agg) else v for k, v in shapes.items()}
        s.per = per
        s.empty = {n: _EMPTY.get(agg.fn) for n, agg in op.items}
        s.groups = shapes
        s.record = set()
        s.never = never | {c for c in cols if c in s.never}
        s.positive = positive
        s.origin = {}
        s.numbered = {}
        s.yearly = {c for c in cols if c in s.yearly}
        s.extreme = {
            n: (a.fn, a.arg.args[0])
            for n, a in op.items
            if a.fn in ("min", "max") and a.arg is not None and a.arg.op == "col"
        }
        s.grouped = cols
        s.single = not cols
        s.cut = False

    def aggregate(self, name: str, a: Agg, s: _State, inside: set, cols: tuple[str, ...]) -> None:
        if a.fn in ("sum", "avg") and a.arg is not None:
            for c in _values(a.arg):
                if c in s.record:
                    word = "adds up" if a.fn == "sum" else "averages"
                    self.f.repeated.append(
                        f"the plan {word} {c}, a value of the {self.cat.entity} record, over "
                        f"{self.cat.item} rows, "
                        "so a record with several rows counts several times"
                    )
        if a.fn == "count":
            if (
                self.entity in s.grouped
                and self.area in s.grouped
                and self.entity not in cols
                and self.area not in cols
            ):
                # Counted across things, one with rows at two places counts twice; counted per
                # thing, it is the number of its places, and per place the number of its things.
                self.f.pairs.append(
                    f"the plan counts rows that hold each {self.entity} once per {self.area}, so one "
                    "with rows "
                    f"at two {self.area} values is counted twice"
                )
            if s.single and not cols:
                self.f.one_row.append(
                    "the plan counts the rows of a step that keeps one row only, so the count is 0 or 1"
                )
        if a.fn in ("first", "last"):
            # Inside each member, the first by a count of its rows, descending, is the same member in
            # both readings: one without a matching row counts 0 and never comes first.
            first = (
                bool(inside) and a.fn == "first" and a.order[0][1] == "desc" and a.order[0][0] in s.positive
            )
            if not first:
                self.pick(
                    s, [c for c, _ in a.order], f"the {a.fn} value in the order {_order(a.order)}", inside
                )
        if a.fn in ("min", "max") and a.arg is not None:
            before = len(self.f.picks)
            word = "smallest" if a.fn == "min" else "largest"
            self.pick(s, _names(a.arg), f"the {word} {' '.join(_names(a.arg))}", inside, rows=False)
            if a.fn == "max" and a.arg.op == "col" and a.arg.args[0] in s.never and not cols:
                read = self.read_from[self.current]
                self.largest += [(at, read, a.arg.args[0]) for at in range(before, len(self.f.picks))]
            if a.fn == "max" and a.arg.op == "col" and a.arg.args[0] in s.positive and not cols:
                self.counted += [(at, self.current, LARGEST) for at in range(before, len(self.f.picks))]
        if a.fn in ("avg", "count", "count_distinct"):
            self.spread(s, a, f"{'an average' if a.fn == 'avg' else 'a count'} across groups", inside)

    def join(self, op: Op, s: _State) -> None:
        self.f.ops.add("join")
        other = self.steps[op.step]
        if op.cond is not None:
            self.expr(op.cond, s)
        if op.join in ("left", "inner"):
            if op.join == "inner":
                for kind, shape in other.groups.items():
                    if s.groups.get(kind) == "every" and shape != "every":
                        s.groups[kind] = shape
            for n, _ in op.added:
                if n in other.empty and op.pairs:
                    s.empty[n] = None
                mixed = {}
                for kind, shape in other.per.get(n, {}).items():
                    mixed[kind] = "mixed" if s.groups.get(kind, shape) != shape else shape
                if mixed:
                    s.per[n] = mixed
                if n in other.never:
                    s.never.add(n)
                if n in other.record:
                    s.record.add(n)
                if n in other.positive and op.join == "inner":
                    s.positive.add(n)
            if op.join == "inner":
                s.cut = True
        elif op.join == "semi":
            for kind, shape in other.groups.items():
                if s.groups.get(kind) == "every":
                    s.groups[kind] = "matched" if shape != "every" else "every"
            s.cut = True
        elif op.join == "anti":
            self.f.ops.add("not")
            s.cut = True
        else:
            self.f.ops.add("within" if op.cond is not None else "exists")

    def regroup(self, cols: tuple[str, ...], s: _State) -> None:
        shapes: dict[str, str] = {}
        for c in cols:
            kind = self.kind(c, s)
            if kind is not None:
                shapes[kind] = s.groups.get(
                    kind, "matched" if kind != "entity" or self.cat.related or s.cut else "all"
                )
        s.groups = shapes
        s.per = {c: v for c, v in s.per.items() if c in cols}
        s.grouped = cols

    # --- membership ---------------------------------------------------------------------------
    def pick(
        self, s: _State, columns: list[str], what: str, within: set | None = None, rows: bool = True
    ) -> None:
        """A pick across members: over the values per member it reads, and where `rows` says the
        rows themselves are ordered, over which members have a row. Every listed member ordered by
        its name alone is no choice of members."""
        within = within or set()
        found: dict[str, set[str]] = {}
        valued = False
        for c in columns:
            for kind, shape in s.per.get(c, {}).items():
                found.setdefault(kind, set()).add(shape)
                valued = True
        if rows and s.groups and (valued or any(shape != "every" for shape in s.groups.values())):
            for kind, shape in s.groups.items():
                found.setdefault(kind, set()).add(shape)
        for kind, shapes in found.items():
            shapes.discard("all")
            if kind in within or not shapes:
                continue
            shape = shapes.pop() if len(shapes) == 1 else "mixed"
            self.f.picks.append((shape, kind, f"{what} is taken over {self._over(kind, shape)}"))

    def spread(self, s: _State, a: Agg | None, what: str, within: set) -> None:
        """An average or a count across members whose members depend on the reading: one without a
        matching record changes it, as 0 or as one more member. A count of every listed member with
        no value per member is the same in both readings."""
        fn = a.fn if a is not None else "count"
        if fn == "count" and a is not None and a.cond is not None:
            # A count of the rows that meet a test is the count of the rows a filter by that test
            # keeps: it is read as one.
            kept = copy.deepcopy(s)
            self.kept(a.cond, kept)
            self.spread(kept, None, what, within)
            return
        valued = {k for c in s.per.values() for k in c if k != "entity"}
        found: dict[str, set[str]] = {}
        for kind, shape in s.groups.items():
            if shape == "all" or kind in within:
                continue
            if shape == "every" and kind not in valued:
                continue
            if fn == "avg" or shape in ("mixed", "every"):
                found.setdefault(kind, set()).add(shape)
        if fn == "avg" and a is not None and a.arg is not None:
            for c in _names(a.arg):
                for kind, shape in s.per.get(c, {}).items():
                    if shape != "all" and kind not in within:
                        found.setdefault(kind, set()).add(shape)
        for kind, shapes in found.items():
            shape = shapes.pop() if len(shapes) == 1 else "mixed"
            self.f.spread.append((shape, kind, f"{what} is taken over {self._over(kind, shape)}"))

    def _over(self, kind: str, shape: str) -> str:
        noun = {
            "place": self.area,
            "region": self.cat.role("region").name if self.cat.related else "region",
            "entity": self.cat.entity,
        }[kind]
        if shape == "every":
            return f"every listed {noun}, each once; one without a matching row takes part"
        if shape == "matched":
            return f"the {noun} values that have a matching row; one without any takes no part"
        return f"the {noun} values, some with a value only where they have a matching row"

    def kind(self, column: str, s: _State) -> str | None:
        k = s.kinds.get(column)
        if k == PLACE:
            return "place"
        if k == REGION:
            return "region"
        return "entity" if column == self.entity else None

    # --- expressions --------------------------------------------------------------------------
    def expr(self, x: X, s: _State) -> None:
        op = x.op
        if op == "lit":
            v = x.args[0]
            if isinstance(v, bool):
                return
            if isinstance(v, date):
                self.f.dates.add(v.isoformat())
            elif isinstance(v, int):
                self.f.numbers.append(v)
            elif isinstance(v, str):
                target = {STATE: self.f.states, PLACE: self.f.places, REGION: self.f.regions}.get(x.kind)
                if target is not None:
                    target.add(v)
            return
        if op == "col":
            name = x.args[0]
            self.f.columns.add(name)
            if x.kind == BOOL and name == self.flag:
                self.f.flag = True
            return
        if op == "their":
            return
        self.f.ops.add({"is_undefined": "null"}.get(op, op))
        if op == "year" or (op == "period_start" and x.param[0] == "year"):
            inner = x.args[0]
            if inner.op == "add_months" and _whole_years(inner.args[1]):
                self.yearly_shifts.add(id(inner))
        quiet = op in ("eq", "ne", "lt", "le", "gt", "ge", "in", "between") and any(
            a.op in _PARTS for a in x.args
        )
        for a in x.args:
            if quiet and a.op == "lit" and a.kind == INT:
                continue
            self.expr(a, s)
        if op in ("eq", "le", "lt") and x.args[1].op == "lit" and x.args[1].args[0] == 0:
            self.f.ops.add("zero")
        if op == "lt" and x.args[1].op == "lit" and x.args[1].args[0] == 1:
            self.f.ops.add("zero")
        if op == "weekday":
            self.f.weekdays = True
        if op == "days_between":
            self.f.ends.add("gap")
            self.backward(x, s)
        if op == "count_days":
            literal = all(a.op == "lit" for a in x.args)
            self.f.ends.add("period" if literal else "both")
            if len(x.param[0]) < 7:
                self.f.weekdays = True
            self.backward(x, s)
        if op in ("add", "sub") and any(a.op == "months_between" for a in x.args):
            if any(a.op == "lit" and a.args[0] == 1 for a in x.args):
                # A number of months with 1 added counts both end months.
                self.f.ends.add("both")
        if op == "months_between":
            self.f.months.add(str({"end": "clamped"}.get(x.param[0], x.param[0])))
        if op == "add_months" and id(x) not in self.yearly_shifts and not _first_of_month(x.args[0]):
            # A day 1 of a month exists in every month, and a shift by whole years read only
            # through its year is the same year whichever day the month reached lacks.
            self.f.shifts.add(str({"end": "clamped"}.get(x.param[0], x.param[0])))
        if op in ("div", "percent") and x.param[0] != "exact" and not self.never_negative(x, s):
            self.f.rounded.append(f"({op} of {', '.join(_names(x)) or 'written numbers'}, {x.param[0]})")
        if op == "round" and not self.never_negative(x.args[0], s):
            self.f.rounded.append(f"({', '.join(_names(x)) or 'a value'}, {x.param[0]})")

    def per_of(self, e: X, s: _State) -> dict[str, str]:
        """Which members have the value of an expression, per kind: those of its columns, combined;
        a column or part made 0 where it is undefined has it for every member the rows have."""
        if e.op == "col":
            return dict(s.per.get(e.args[0], {}))
        parts = [self.per_of(a, s) for a in e.args if isinstance(a, X)]
        shapes: dict[str, set[str]] = {}
        for part in parts:
            for kind, shape in part.items():
                shapes.setdefault(kind, set()).add(shape)
        per = {k: (v.pop() if len(v) == 1 else "mixed") for k, v in shapes.items()}
        if e.op == "coalesce" and e.args[1].op == "lit":
            per = {k: ("every" if s.groups.get(k) == "every" else v) for k, v in per.items()}
        return per

    def backward(self, x: X, s: _State) -> None:
        a, b = x.args
        if a.op == "col" and b.op == "col":
            first, last = a.args[0], b.args[0]
            if s.origin.get(first) == ("after", last) or s.origin.get(last) == ("before", first):
                self.f.backward.append(f"the days from {first} to {last}")

    def never_negative(self, x: X, s: _State) -> bool:
        op = x.op
        if op == "lit":
            return isinstance(x.args[0], int) and not isinstance(x.args[0], bool) and x.args[0] >= 0
        if op == "col":
            return x.args[0] in s.never
        if op in (
            "abs",
            "count_days",
            "months_between",
            "length",
            "weekday",
            "month",
            "year",
            "day_of_month",
            "quarter",
            "iso_week",
            "iso_year",
        ):
            return True
        if op == "sub" and x.args[0].op == "col" and x.args[0].args[0] in s.positive:
            # A count of the rows of a member, at least 1, less 1.
            one = x.args[1]
            return one.op == "lit" and one.args[0] == 1
        if op in ("add", "mul", "coalesce", "least") and x.kind != DATE:
            return all(self.never_negative(a, s) for a in x.args)
        if op == "greatest":
            return any(self.never_negative(a, s) for a in x.args)
        if op in ("div", "percent", "round"):
            return all(self.never_negative(a, s) for a in x.args)
        if op == "if":
            return all(self.never_negative(a, s) for a in x.args[1:])
        if op == "days_between":
            a, b = x.args
            if a.op == "col" and b.op == "col":
                first, last = s.extreme.get(a.args[0]), s.extreme.get(b.args[0])
                if first and last and first[0] == "min" and last[0] == "max" and first[1] == last[1]:
                    return True
                before = s.origin.get(a.args[0]) == ("before", b.args[0])
                return before or s.origin.get(b.args[0]) == ("after", a.args[0])
        return False


_EMPTY: dict[str, object] = {"count": 0, "count_distinct": 0, "sum": 0, "any": False, "all": True}
_UNKNOWN = object()


def _empty_of(x: X, s: _State) -> object:
    """The value of an expression for a member without any matching row, or _UNKNOWN where it reads
    a column whose value there is not known."""
    names = _names(x)
    if not names or any(n not in s.empty for n in names) or any(a.op == "their" for a in _leaves(x)):
        return _UNKNOWN
    return _evaluate(x, {n: s.empty[n] for n in names})


def _at_empty(cond: X, s: _State) -> object:
    """The test for a member without any matching row: True, False, None where it is undefined (so
    not true), or _UNKNOWN where it reads a value not known there."""
    return _empty_of(cond, s)


def _leaves(x: X) -> list[X]:
    if not x.args or not any(isinstance(a, X) for a in x.args):
        return [x]
    return [leaf for a in x.args if isinstance(a, X) for leaf in _leaves(a)]


def _whole_years(n: X) -> bool:
    return (
        n.op == "lit"
        and isinstance(n.args[0], int)
        and not isinstance(n.args[0], bool)
        and n.args[0] % 12 == 0
    )


def _first_of_month(d: X) -> bool:
    """Whether a day is always the first day of its month."""
    if d.op == "period_start":
        return d.param[0] in ("month", "quarter", "year")
    return d.op == "lit" and isinstance(d.args[0], date) and d.args[0].day == 1


def _first_positions(cond: X) -> list[str]:
    """The columns a condition keeps at 1: a test that one is 1 or at most 1, alone or in an "and"."""
    if cond.op == "and":
        return [c for a in cond.args for c in _first_positions(a)]
    if cond.op in ("eq", "le"):
        a, b = cond.args
        if a.op == "col" and b.op == "lit" and b.args[0] == 1:
            return [a.args[0]]
    return []


def _conditioned(a: Agg) -> bool:
    """Whether an aggregate takes only some rows of a member: a condition of its own, or an "if"
    inside its value."""
    return a.cond is not None or (a.arg is not None and _has(a.arg, "if"))


def _has(x: X, op: str) -> bool:
    return x.op == op or any(isinstance(a, X) and _has(a, op) for a in x.args)


def _reads(step: object) -> list[str]:
    """The steps a step reads: its source, its joins and set operations, its period bounds."""
    out = []
    src = step.source  # type: ignore[attr-defined]
    if src.kind == "step":
        out.append(src.name)
    for bound in (src.low, src.high):
        if isinstance(bound, tuple):
            out.append(bound[0])
    for member, _ in src.members:
        if member.kind == "step":
            out.append(member.name)
    out += [op.step for op in step.ops if op.step]  # type: ignore[attr-defined]
    return out


def _names(x: X | None) -> list[str]:
    if x is None:
        return []
    if x.op == "col":
        return [x.args[0]]
    return [n for a in x.args if isinstance(a, X) for n in _names(a)]


def _values(x: X) -> list[str]:
    """The names an expression takes its value from: through arithmetic and the two values of
    an "if", not through a condition."""
    if x.op == "col":
        return [x.args[0]]
    if x.op == "if":
        return [n for a in x.args[1:] for n in _values(a)]
    if x.op in ("add", "sub", "mul", "div", "percent", "round", "abs", "coalesce", "least", "greatest"):
        return [n for a in x.args for n in _values(a)]
    return []


def _not_at_zero(cond: X) -> list[str]:
    """The columns a condition keeps only where they are not 0: a comparison with a written
    number that 0 fails, alone or as one condition of an "and"."""
    if cond.op == "and":
        return [c for a in cond.args for c in _not_at_zero(a)]
    if cond.op not in ("eq", "ne", "lt", "le", "gt", "ge"):
        return []
    a, b = cond.args
    if a.op != "col" or b.op != "lit" or not isinstance(b.args[0], int) or isinstance(b.args[0], bool):
        return []
    n = b.args[0]
    holds = {"eq": 0 == n, "ne": 0 != n, "lt": 0 < n, "le": 0 <= n, "gt": 0 > n, "ge": 0 >= n}[cond.op]
    return [] if holds else [a.args[0]]


def _order(order: tuple[tuple[str, str], ...]) -> str:
    return ", then ".join(f"{c} {'ascending' if d == 'asc' else 'descending'}" for c, d in order)
