"""Whether a pick among the members of a grouping gives the same answer in both readings of a
question that does not say whether a member without a matching record takes part.

The grouping G is rows of a table, kept by filters F, grouped on member columns K, with an
unconditioned count c: every member G holds has c of 1 or more. The other reading adds to G every
member without a kept row, with c of 0. The pick prefers larger values of c: the first row in the
descending order of c, or the rows whose c equals the largest c. G is read by nothing else.

Where G holds a row, the pick is the same rows in both readings: an added member has c of 0, below
every member G holds, so it is never first and never equal to the largest. The plan then runs on
the same rows from there on.

Where G holds no row, no row of the table passes F. The pick is then no row in one reading and
added members in the other. The answer is the same where it does not depend on the pick: each step
is read again under that one fact, without reading what the pick holds. A step of the same table
whose filters include every condition of F has no row in both readings; a step that keeps only the
rows matching a step without a row has none either; a step built only from steps the two readings
share is the same in both. The answer is proven the same where its step is the same in both.
"""

from __future__ import annotations

from dataclasses import dataclass

from trial.span_algebra import Checked, Op, Source, Step, X

FIRST = "first"
LARGEST = "largest"


@dataclass
class _Read:
    """A step read where G holds no row: `empty` holds no row in both readings, `same` is the same
    rows in both; `table` and `said` are the table and the filter conditions its rows passed, while
    the rows are still rows of that table."""

    empty: bool = False
    same: bool = True
    table: str = ""
    said: frozenset = frozenset()
    changed: frozenset = frozenset()


def same_in_both_readings(plan: Checked, step_name: str, shape: str) -> bool:
    """Whether the pick `shape` in step `step_name` gives the same answer whether or not a member
    without a matching record takes part with a count of 0."""
    steps = {s.name: s for s in plan.steps}
    reads = _readers(plan)
    found = _grouping(steps, reads, steps[step_name], shape)
    if found is None:
        return False
    grouping, conditions = found
    return _answer_same(plan, steps, grouping, conditions)


def _grouping(
    steps: dict[str, Step], reads: dict[str, list[str]], step: Step, shape: str
) -> tuple[str, frozenset] | None:
    """(G, the conditions of F) where the pick has one of the two shapes and G is read by the pick
    alone; None otherwise."""
    if shape == FIRST:
        at = next((i for i, o in enumerate(step.ops) if o.kind == "group"), None)
        if at is not None:
            # The order follows the grouping in the same step, with only derived values between.
            g, between = step, step.ops[at + 1 :]
            order = next((o for o in between if o.kind == "order"), None)
            before = between[: between.index(order)] if order is not None else ()
        else:
            if step.source.kind != "step" or reads.get(step.source.name) != [step.name]:
                return None
            g = steps[step.source.name]
            order = next((o for o in step.ops if o.kind == "order"), None)
            before = step.ops[: step.ops.index(order)] if order is not None else ()
            at = next((i for i, o in enumerate(g.ops) if o.kind == "group"), None)
            if at is None or any(o.kind != "derive" for o in g.ops[at + 1 :]):
                return None
        if order is None or order.take != 1 or order.skip or order.order[0][1] != "desc":
            return None
        if any(o.kind != "derive" for o in before):
            return None
        conditions = _counted(g, order.order[0][0])
        return None if conditions is None else (g.name, conditions)
    if shape == LARGEST:
        # M holds the largest count of G, and T keeps the rows of G whose count equals it.
        if step.source.kind != "step" or len(step.ops) != 1:
            return None
        op = step.ops[0]
        if op.kind != "group" or op.columns or len(op.items) != 1:
            return None
        largest, agg = op.items[0]
        if agg.fn != "max" or agg.cond is not None or agg.arg is None or agg.arg.op != "col":
            return None
        g = steps[step.source.name]
        if g.ops and any(o.kind != "derive" for o in g.ops[_group_at(g) + 1 :]):
            return None
        readers = reads.get(g.name, [])
        others = [r for r in readers if r != step.name]
        if len(readers) != 2 or len(others) != 1 or reads.get(step.name) != others:
            return None
        t = steps[others[0]]
        column = agg.arg.args[0]
        if t.source.kind != "step" or t.source.name != g.name or len(t.ops) < 2:
            return None
        join, kept = t.ops[0], t.ops[1]
        if join.kind != "join" or join.join != "inner" or join.step != step.name or join.pairs:
            return None
        if join.cond is not None or kept.kind != "filter" or kept.cond is None:
            return None
        if not _equal_columns(kept.cond, column, largest):
            return None
        conditions = _counted(g, column)
        return None if conditions is None else (g.name, conditions)
    return None


def _group_at(step: Step) -> int:
    return next((i for i, o in enumerate(step.ops) if o.kind == "group"), len(step.ops))


def _counted(g: Step, column: str) -> frozenset | None:
    """The conditions of F where G is a table's rows, kept by filters, grouped on columns with
    `column` an unconditioned count of its rows; None otherwise."""
    if g.source.kind != "table":
        return None
    at = _group_at(g)
    if at == len(g.ops) or any(o.kind != "filter" for o in g.ops[:at]):
        return None
    group = g.ops[at]
    aggs = dict(group.items)
    count = aggs.get(column)
    if not group.columns or count is None or count.fn != "count" or count.cond is not None:
        return None
    if count.arg is not None:
        return None
    return frozenset(repr(c) for o in g.ops[:at] for c in _conjuncts(o.cond))


def _equal_columns(cond: X, a: str, b: str) -> bool:
    if cond.op != "eq" or len(cond.args) != 2:
        return False
    names = {x.args[0] for x in cond.args if isinstance(x, X) and x.op == "col"}
    return names == {a, b}


def _answer_same(plan: Checked, steps: dict[str, Step], grouping: str, conditions: frozenset) -> bool:
    """Whether the answer's step is the same in both readings where no row passes F."""
    table = steps[grouping].source.name
    read: dict[str, _Read] = {}
    for step in plan.steps:
        state = _source(step.source, read)
        if state.table == table and not conditions:
            state = _Read(empty=True, same=True)
        for op in step.ops:
            if step.name == grouping and op.kind == "group":
                # The grouping itself: no row in one reading, the added members in the other.
                state = _Read(empty=False, same=False)
                continue
            state = _op(op, state, read)
            if state.table == table and conditions <= state.said:
                state = _Read(empty=True, same=True)
        read[step.name] = state
    return read[plan.answer[0]].same


def _source(src: Source, read: dict[str, _Read]) -> _Read:
    if src.kind == "table":
        return _Read(table=src.name)
    if src.kind == "step":
        found = read[src.name]
        return _Read(found.empty, found.same, found.table, found.said, found.changed)
    if src.kind == "list":
        return _Read()
    if src.kind == "periods":
        bounds = [read[b[0]] for b in (src.low, src.high) if isinstance(b, tuple)]
        return _Read(same=all(b.same for b in bounds))
    if src.kind == "cross":
        members = [_source(m, read) for m, _ in src.members]
        if any(m.empty for m in members):
            return _Read(empty=True)
        return _Read(same=all(m.same for m in members))
    return _Read(same=False)


def _op(op: Op, s: _Read, read: dict[str, _Read]) -> _Read:
    """The step after `op`: rows only ever leave a step without a row, except for a grouping on no
    column, which gives one row from no row in both readings alike."""
    if op.kind == "filter":
        if s.empty or not s.table or op.cond is None:
            return s
        own = {repr(c) for c in _conjuncts(op.cond) if not (_names(c) & s.changed)}
        return _Read(s.empty, s.same, s.table, s.said | own, s.changed)
    if op.kind in ("derive", "window"):
        return _Read(s.empty, s.same, s.table, s.said, s.changed | {n for n, _ in op.items})
    if op.kind == "order":
        return s
    if op.kind == "join":
        other = read[op.step]
        added = frozenset(n for n, _ in op.added) | ({op.mark} if op.mark else set())
        if s.empty:
            return s
        if op.join in ("semi", "inner") and other.empty:
            return _Read(empty=True)
        if op.join == "anti" and other.empty:
            return s
        return _Read(False, s.same and other.same, s.table, s.said, s.changed | added)
    if op.kind == "group":
        if op.columns:
            return _Read(s.empty, s.same)
        return _Read(False, s.same)
    if op.kind == "distinct":
        return _Read(s.empty, s.same)
    if op.kind == "union":
        other = read[op.step]
        return _Read(s.empty and other.empty, s.same and other.same)
    if op.kind in ("intersect", "except"):
        other = read[op.step]
        if s.empty or (op.kind == "intersect" and other.empty):
            return _Read(empty=True)
        return _Read(False, s.same and other.same)
    return _Read(False, False)


def _readers(plan: Checked) -> dict[str, list[str]]:
    """The steps that read each step, once per reading."""
    out: dict[str, list[str]] = {}
    for step in plan.steps:
        src = step.source
        names = [src.name] if src.kind == "step" else []
        names += [b[0] for b in (src.low, src.high) if isinstance(b, tuple)]
        names += [m.name for m, _ in src.members if m.kind == "step"]
        names += [op.step for op in step.ops if op.step]
        for name in names:
            out.setdefault(name, []).append(step.name)
    return out


def _conjuncts(x: X | None) -> list[X]:
    if x is None:
        return []
    if x.op == "and":
        return [c for a in x.args for c in _conjuncts(a)]
    return [x]


def _names(x: X) -> set[str]:
    if x.op == "col":
        return {x.args[0]}
    return {n for a in x.args if isinstance(a, X) for n in _names(a)}
