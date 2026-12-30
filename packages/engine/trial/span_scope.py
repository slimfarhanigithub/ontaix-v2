"""Qualification versus report scope: one structural comparison of the question and the plan.

Two small, auditable representations are built and compared; no condition is compared as text.

From the question (`verdict`), through the clause frame:

- "frame": the frame read every token as a population qualified by conditions with a separate
  report. Each released value of the question is placed by phase: bound only to entity
  qualification, only to the reported rows, or to both (kept rows, or a value written on both
  sides). Value numbers are read from the frame's own program fragments with the program
  language's lexer; each number maps to its released row test (a nested list from grounding).
- "unsupported": the frame stopped on a wording it reads but cannot express, and that reason
  binds every route (an absence or universal over an anchor; a sequence of conditions).
- "unknown": no frame (an unread word, another refusal). Nothing is proven, so only the weak
  check of `unproven` applies.

From the checked plan (`phases`), by where each predicate acts:

- pre: row filters before any per-entity aggregate; they restrict qualification and report;
- qualify: predicates of the aggregates that the qualifying conditions read (post-aggregate
  filters, parent filters, rollup tests), with every anchor they reference;
- report: predicates of the aggregates the result reads, with their anchors, and row filters
  after a per-entity window (they restrict only the reported rows).

A value is present in a phase when its released test is a subtree of a predicate there.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.relation_path import _ERRORS
from trial.span_frame import Frame, programs, restated
from trial.synth_check import precheck
from trial.synth_lower import lower
from trial.synth_program import lex

if TYPE_CHECKING:
    from trial.span_reader import Reading

# Frame refusals that hold for every route: the wording is read, and its meaning is not one
# any released form here states, so no plan from any wire may answer it.
BINDING = frozenset({"anchor-under-absence", "sequence-of-conditions"})
# A frame refusal that leaves the clause boundary of a qualified question unproven. A plan then
# needs the role proof of span_reader, never only a per-entity grouping.
BOUNDARY = frozenset({"clause-boundary"})


@dataclass(frozen=True)
class Verdict:
    """What the question allows: frame phases, a binding unsupported reason, or unknown."""

    kind: str  # frame, unsupported or unknown
    reason: str = ""
    grouped: bool = False
    report: str = ""  # the frame's report kind: groups, budget, measure, peak, difference
    qualify: frozenset[int] = frozenset()  # values bound only to entity qualification
    reported: frozenset[int] = frozenset()  # values bound only to the reported rows
    shared: frozenset[int] = frozenset()
    universal: frozenset[int] = frozenset()  # qualification values written in every condition
    tests: dict[int, object] = field(default_factory=dict)  # value number -> released row test


@dataclass(frozen=True)
class Phases:
    """Where the plan's predicates act."""

    pre: tuple = ()
    qualify: tuple = ()
    report: tuple = ()
    per_entity: bool = False
    rows_report: bool = False  # the report reads rows or amounts (not entities or a parent amount)


def _values(texts) -> frozenset[int]:
    out: set[int] = set()
    for text in texts:
        for lexeme in lex(text):
            if len(lexeme) > 1 and lexeme[0] == "p" and lexeme[1:].isdigit():
                out.add(int(lexeme[1:]))
    return frozenset(out)


def _from_frame(frame: Frame, tests: dict[int, object]) -> Verdict:
    qualify = _values(o for x in frame.tests for o in x.options)
    report = _values([*frame.left, *frame.right, *(s.part for s in frame.shared)])
    kept = _values(frame.keeps)
    per_test = [_values(x.options) for x in frame.tests]
    universal = frozenset.intersection(*per_test) if per_test else frozenset()
    return Verdict(
        kind="frame",
        grouped=frame.grouped and bool(frame.tests),
        report=frame.report,
        qualify=qualify - report - kept,
        reported=report - qualify - kept,
        shared=(qualify & report) | kept,
        universal=universal - report - kept,
        tests=tests,
    )


def verdict(question: str, r: Release, found: Reading | None = None) -> Verdict:
    """The scope verdict of one question from the shared reading. Deterministic; no model."""
    from trial import span_reader  # the reader builds on this module's normal form

    found = found if found is not None else span_reader.reading(question, r)
    g = found.grounded
    if g is None:
        return Verdict("unknown")
    if found.frame is None:
        if found.reason in BINDING:
            return Verdict("unsupported", found.reason)
        return Verdict("unknown", "" if found.reason == "unexplained-token" else found.reason)
    tests = {i: v.test for i, v in enumerate(g.values, 1)}
    return _from_frame(found.frame, tests)


# The plan side.


def _tag(node: object) -> str | None:
    if isinstance(node, list) and node and isinstance(node[0], str):
        return node[0]
    return None


def _walk(node: object):
    yield node
    if isinstance(node, dict):
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _conjuncts(node: object) -> list:
    if _tag(node) == "and" and isinstance(node, list):
        return [x for y in node[1:] for x in _conjuncts(y)]
    return [node]


def contains(tree: object, sub: object) -> bool:
    """Whether sub is a structural subtree of tree (equal nested lists and values)."""
    return any(node == sub for node in _walk(tree))


def _aggregating(step: list) -> bool:
    """A group step, or a window keyed by entity with a count or total (not first/last days only)."""
    if _tag(step) == "group":
        return True
    if _tag(step) == "window" and isinstance(step[1], list) and "entity" in step[1]:
        outputs = step[-1] if isinstance(step[-1], dict) else {}
        return any(_tag(spec) not in ("min", "max") for spec in outputs.values())
    return False


def phases(plan: dict) -> Phases:
    """The plan's predicates by phase. Raises on a malformed plan (callers fail closed)."""
    outputs: dict[str, object] = {}
    rollup = plan.get("rollup")
    if isinstance(rollup, dict):
        outputs.update(rollup)
    steps = [s for s in [*plan.get("before", []), *plan.get("steps", [])]]
    for s in steps:
        if _tag(s) is None:
            raise ValueError("Malformed plan step")
        if _tag(s) in ("group", "window", "derive") and isinstance(s[-1], dict):
            outputs.update(s[-1])

    def names(node: object) -> set[str]:
        return {n for n in _walk(node) if isinstance(n, str) and n in outputs}

    def reach(roots: set[str]) -> list:
        """The predicates of the named outputs and of every output they reference (anchors too)."""
        found: list = []
        seen: set[str] = set()
        todo = list(roots)
        while todo:
            name = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            for n in _walk(outputs[name]):
                if _tag(n) in ("count_if", "if") and isinstance(n, list) and len(n) > 1:
                    found.append(n[1])
                    todo += list(names(n[1]))
                elif isinstance(n, str) and n in outputs:
                    todo.append(n)
        return found

    parent = plan.get("grain") == "parent"
    pre: list = []
    qualify: list = []
    report: list = []
    conds: list = []
    aggregated = parent
    detail = list(plan.get("before", []))
    later = [] if parent else list(plan.get("steps", []))
    for s in detail:
        if _tag(s) == "filter" and len(s) > 1:
            pre.append(s[1])
            qualify += reach(names(s[1]))
    for s in later:
        if _aggregating(s):
            aggregated = True
            continue
        if _tag(s) != "filter" or len(s) < 2:
            continue
        for atom in _conjuncts(s[1]):
            referenced = names(atom)
            aggregates = {n for n in referenced if _tag(outputs[n]) not in ("min", "max")}
            if not aggregated:
                pre.append(atom)
                pre += reach(referenced)
            elif aggregates:
                conds.append(atom)
            else:
                # A row filter after a per-entity window restricts only the reported rows.
                report.append(atom)
                report += reach(referenced)
    if parent:
        for s in plan.get("steps", []):
            if _tag(s) == "filter" and len(s) > 1:
                for atom in _conjuncts(s[1]):
                    if names(atom):
                        conds.append(atom)
                    else:
                        qualify.append(atom)  # a parent condition (a region)
    for atom in conds:
        qualify += reach(names(atom))
    result = plan.get("result")
    report += reach(names(result))
    entities = result in (["distinct", "entity"],) or (parent and result == ["count"])
    budget = parent and result == ["sum", "budget"]
    rows_report = not (entities or budget)
    if rows_report and not names(result):
        # A plain count or total of rows: every row filter restricts what is reported.
        report += pre
    return Phases(tuple(pre), tuple(qualify), tuple(report), aggregated, rows_report)


def _in(predicates: tuple, test: object) -> bool:
    return any(contains(p, test) for p in predicates)


def problems(v: Verdict, plan: dict) -> tuple[str, ...]:
    """Every scope obligation the plan breaks under this verdict; empty when none.

    Under a grouped frame:
    - qualify-missing: a qualification-only value does not qualify the entities;
    - qualify-leak: a qualification-only value restricts the reported rows or every row;
    - report-missing: a report-only value does not restrict the reported rows;
    - report-leak: a report-only value restricts the qualification or every row;
    - not-per-entity: entities are not qualified by an aggregate.
    """
    if v.kind != "frame" or not v.grouped:
        return ()
    ph = phases(plan)
    out: list[str] = []
    if not ph.per_entity:
        out.append("not-per-entity")
    # A row filter before aggregation also removes every entity without a matching row; that is
    # harmless only when such an entity fails the conditions anyway (no zero-admitting conjunction).
    excluded = _excludes_empty(plan)
    for i in sorted(v.qualify):
        test = v.tests.get(i)
        if test is None:
            continue
        in_pre = _in(ph.pre, test)
        # With an entity or parent-amount report, a row filter before aggregation only narrows the
        # qualifying rows; that is equivalent when the frame writes the value in every condition
        # and an entity left without rows cannot qualify.
        pre_ok = not ph.rows_report and i in v.universal and excluded
        if not (_in(ph.qualify, test) or (pre_ok and in_pre)):
            out.append("qualify-missing")
        if (in_pre and not pre_ok) or (ph.rows_report and _in(ph.report, test)):
            out.append("qualify-leak")
    if v.report not in ("groups", "budget"):
        for i in sorted(v.reported):
            test = v.tests.get(i)
            if test is None:
                continue
            if not _in(ph.report, test):
                out.append("report-missing")
            if _in(ph.pre, test) or _in(ph.qualify, test):
                out.append("report-leak")
    return tuple(dict.fromkeys(out))


# Structural equivalence: one sound, restricted normal form of a checked plan.
#
# A plan is reduced to (grain, conditions, parent conditions, report). Every aggregate becomes
# (kind, field, predicate) where the predicate is the conjunction of the row filters before it and
# its own condition, as a canonical sorted tuple of normalized atoms. Each rewriting preserves
# meaning:
# - a row-level derived alias is replaced by its definition ("derive c = if(P, cents, 0); sum(c)"
#   is "sum(if(P, cents, 0))");
# - a per-entity first/last window is a term carrying its own aggregate and row predicate;
# - a row filter before aggregation is conjoined into every aggregate it feeds (it changes both
#   the qualifying and the reported populations), and it narrows the entity support, which is
#   recorded and compared on its own (`Structure.support`, `fails_empty`);
# - a per-entity value is totalled only at one row per entity: a window output summed over
#   detail rows has no form (output grain);
# - integer bounds are closed ("> n" is ">= n + 1") and comparisons are oriented;
# - each threshold keeps its own aggregate, operator and signed value; nothing is flattened.
# Anything outside these shapes has no normal form and is never proven equivalent.

_INT_OPS = {"gt": ("ge", 1), "lt": ("le", -1)}
_MIRROR = {"gt": "lt", "lt": "gt", "ge": "le", "le": "ge", "eq": "eq", "ne": "ne"}


def _key(x: object) -> tuple:
    """A deterministic total order on normal-form values (never on their text)."""
    if isinstance(x, tuple):
        return ("t", tuple(_key(y) for y in x))
    if isinstance(x, bool):
        return ("b", int(x))
    if isinstance(x, int):
        return ("i", x)
    if x is None:
        return ("n", 0)
    return ("s", str(x))


def _set(items) -> tuple:
    unique = {_key(x): x for x in items}
    return tuple(unique[k] for k in sorted(unique))


class _NoForm(ValueError):
    pass


def _point(x: object) -> bool:
    """A date point: an event's own day, its parent's opening day, or a first/last anchor."""
    return x in ("day", "opened") or (isinstance(x, tuple) and x[:1] == ("anchor",))


def _relation(atom: object) -> tuple[object, object, int | None, int | None] | None:
    """(earlier point, later point, low, high): integer bounds on later minus earlier, or None."""
    if isinstance(atom, tuple) and len(atom) == 5 and atom[0] == "interval":
        # An interval already merged (from another filter of the same rows) merges again.
        low, high = atom[3], atom[4]
        if (low is None or type(low) is int) and (high is None or type(high) is int):
            return atom[1], atom[2], low, high
        return None
    if not (isinstance(atom, tuple) and len(atom) == 3 and atom[0] in ("ge", "gt", "le", "lt", "eq")):
        return None
    op, x, y = atom
    if isinstance(x, tuple) and len(x) == 3 and x[0] == "days" and type(y) is int:
        p, q, value = x[1], x[2], y
    elif _point(x) and _point(y):
        p, q, value = y, x, 0  # x op y is x - y op 0
    else:
        return None
    if not (_point(p) and _point(q)):
        return None
    low = {"ge": value, "gt": value + 1, "eq": value}.get(op)
    high = {"le": value, "lt": value - 1, "eq": value}.get(op)
    return p, q, low, high


def _intervals(atoms: list) -> list:
    """The atoms with every date relation between one pair of points merged into one interval."""
    rest: list = []
    points: dict[tuple, tuple[object, object]] = {}
    lows: dict[tuple, int | None] = {}
    highs: dict[tuple, int | None] = {}
    for atom in atoms:
        rel = _relation(atom)
        if rel is None:
            rest.append(atom)
            continue
        p, q, low, high = rel
        if _key(p) > _key(q):
            p, q, low, high = q, p, (None if high is None else -high), (None if low is None else -low)
        key = (_key(p), _key(q))
        points[key] = (p, q)
        old_low, old_high = lows.get(key), highs.get(key)
        lows[key] = low if old_low is None else (old_low if low is None else max(old_low, low))
        highs[key] = high if old_high is None else (old_high if high is None else min(old_high, high))
    return rest + [("interval", *points[k], lows[k], highs[k]) for k in points]


def _conj(items) -> tuple:
    """One conjunction of normalized atoms, with every date relation of one pair merged.

    Row filters written as separate steps or separate conjuncts restrict the same rows, so their
    bounds on one pair of date points intersect exactly as within one "and".
    """
    return _set(_intervals(list(items)))


class _Normal:
    def __init__(self) -> None:
        self.env: dict[str, object] = {}  # row-level aliases and per-entity anchors
        self.raw: dict[str, object] = {}  # row-level alias definitions, re-normalized where read
        self.outputs: dict[str, object] = {}  # per-entity aggregates and derived per-entity values

    def alias(self, name: str, spec: object) -> None:
        self.raw[name] = spec
        self.env[name] = self.term(spec)

    def resolve(self, node: object) -> object:
        """A row-level alias replaced by its definition, recursively (dependency-preserving)."""
        seen: set[str] = set()
        while isinstance(node, str) and node in self.raw and node not in seen:
            seen.add(node)
            node = self.raw[node]
        return node

    def term(self, node: object) -> object:
        """A row-level expression with aliases and anchors substituted, as nested tuples."""
        if isinstance(node, str):
            if node in self.env:
                return self.env[node]
            if node in self.outputs:
                raise _NoForm("A per-entity value inside a row expression")
            return node
        if isinstance(node, list):
            if _tag(node) == "and":
                return ("and", self.pred(node))
            return tuple(self.term(x) for x in node)
        if isinstance(node, dict):
            raise _NoForm("A mapping inside an expression")
        return node

    def atom(self, node: object) -> object:
        tag = _tag(node)
        if tag == "or" and isinstance(node, list):
            return ("or", _set(self.pred(x) for x in node[1:]))
        if tag == "not" and isinstance(node, list) and len(node) == 2:
            return ("not", self.pred(node[1]))
        if tag in _MIRROR and isinstance(node, list) and len(node) == 3:
            op, a, b = node[0], self.term(node[1]), self.term(node[2])
            if type(a) is int and type(b) is not int:
                op, a, b = _MIRROR[op], b, a
            if type(b) is int and op in _INT_OPS:
                op, step = _INT_OPS[op]
                b = b + step
            elif type(b) is not int and _key(a) > _key(b):
                op, a, b = _MIRROR[op], b, a
            return (op, a, b)
        return self.term(node)

    def pred(self, node: object) -> tuple:
        """A conjunction as a canonical sorted tuple of normalized atoms.

        Bounds on the difference of the same two date points are one interval: "day > v0" and
        "days(v0, day) <= 3" are days(v0, day) in 1..3, as "days(v0, day) >= 1" and the same upper
        bound are. Intersecting bounds of one conjunction is exact.
        """
        return _set(_intervals([self.atom(x) for x in _conjuncts(node)]))

    def aggregate(self, spec: object, rows: tuple) -> tuple:
        """(kind, field, predicate) of one aggregate over rows already restricted by `rows`."""
        tag = _tag(spec)
        if not isinstance(spec, list) or tag not in ("count", "count_if", "sum", "distinct", "min", "max"):
            raise _NoForm("Not an aggregate")
        if tag == "count":
            return ("count", None, rows)
        if tag == "count_if":
            return ("count", None, _conj([*rows, *self.pred(spec[1])]))
        x = self.resolve(spec[1])
        if isinstance(x, list) and _tag(x) == "if" and len(x) >= 3:
            # A conditional value: summed with a zero default, or counted / ranged without one.
            if tag == "sum" and (len(x) != 4 or x[3] != 0):
                raise _NoForm("A conditional sum with a non-zero default")
            if tag != "sum" and len(x) != 3:
                raise _NoForm("A conditional value with a default")
            return (tag, self.term(self.resolve(x[2])), _conj([*rows, *self.pred(x[1])]))
        return (tag, self.term(x), rows)

    def value(self, node: object) -> object:
        """A per-entity value: an aggregate output, a derived difference or peak, a parent field."""
        if isinstance(node, str):
            if node in self.outputs:
                return self.outputs[node]
            if node in ("budget", "opened"):
                return ("parent", node)  # a field of the parent row: its amount or opening day
            raise _NoForm("An unknown per-entity value")
        if type(node) is int:
            return node
        if isinstance(node, list) and _tag(node) in ("sub", "add", "days") and len(node) == 3:
            # A difference of values, or of two days (an extreme day against the parent's day).
            return (node[0], self.value(node[1]), self.value(node[2]))
        raise _NoForm("An unsupported per-entity value")


@dataclass(frozen=True)
class Structure:
    """The normal form of one checked plan."""

    grain: str  # entity, entity-day (a daily grouping) or parent
    conditions: tuple  # per-entity thresholds and comparisons
    parents: tuple  # conditions on parent rows (regions)
    report: tuple
    # Which entities exist before any condition is tested: ("rows", P) for the entities with at
    # least one row passing the row predicate P when they are aggregated; ("parents",) for every
    # parent row, with or without child rows.
    support: tuple = ()


def _condition(n: _Normal, atom: object) -> tuple:
    if not (isinstance(atom, list) and len(atom) == 3 and _tag(atom) in _MIRROR):
        raise _NoForm("Not a comparison")
    op, a, b = atom[0], n.value(atom[1]), n.value(atom[2])
    if type(a) is int and type(b) is not int:
        op, a, b = _MIRROR[op], b, a
    if type(b) is int:
        if op in _INT_OPS:
            op, step = _INT_OPS[op]
            b = b + step
        return ("bound", op, a, b)
    if _key(a) > _key(b):
        op, a, b = _MIRROR[op], b, a
    return ("compare", op, a, b)


def structure(plan: object) -> Structure:
    """The normal form of a plan. Raises when its shape is outside the proven rewritings."""
    if not isinstance(plan, dict):
        raise _NoForm("Not a plan")
    n = _Normal()
    parent = plan.get("grain") == "parent"
    rows: list = []
    # rows: detail rows; window: detail rows of entities after a per-entity aggregate window;
    # entities: one row per entity (after a group keyed by entity, or a parent rollup).
    level = "rows"
    conditions: list = []
    parents: list = []
    post: list = []
    support: list[tuple] = []  # the row predicate at the first per-entity aggregation
    repeated: set[str] = set()  # window outputs: one per-entity value repeated on every row
    # The grouping unit: one entity, or one entity on one calendar day (a daily grouping).
    unit = ["entity"]

    def aggregated() -> None:
        if not support:
            support.append(("rows", _conj(rows)))

    def keyed(keys: object) -> str | None:
        """entity for ["entity"], entity-day for the entity and the day in either order."""
        if keys == ["entity"]:
            return "entity"
        if isinstance(keys, list) and len(keys) == 2 and set(keys) == {"entity", "day"}:
            return "entity-day"
        return None

    def steps(items: list) -> None:
        nonlocal level
        for s in items:
            tag = _tag(s)
            if tag == "filter" and len(s) == 2:
                for atom in _conjuncts(s[1]):
                    if level == "rows":
                        rows.extend(n.pred(atom))
                        continue
                    try:
                        conditions.append(_condition(n, atom))
                    except _NoForm:
                        if level == "window":
                            post.extend(n.pred(atom))  # restricts only the reported rows
                        elif parent:
                            parents.append(n.atom(atom))  # a condition on the parent row
                        else:
                            raise
            elif tag == "derive" and isinstance(s[1], dict):
                for name, spec in s[1].items():
                    if level == "entities":
                        n.outputs[name] = n.value(spec)
                    else:
                        n.alias(name, spec)
            elif tag == "window" and isinstance(s[1], list) and isinstance(s[-1], dict):
                kind = keyed(s[1])
                if kind is None or level == "entities":
                    raise _NoForm("A window that is not per entity over rows")
                if post:
                    # Rows already narrowed after an earlier window: this window reads fewer rows
                    # than the row predicate states.
                    raise _NoForm("A window after a row filter of reported rows")
                for name, spec in s[-1].items():
                    if _tag(spec) in ("min", "max"):
                        if kind != "entity":
                            raise _NoForm("An anchor per entity and day")
                        n.env[name] = ("anchor", n.aggregate(spec, _conj(rows)))
                    else:
                        if level == "window" and unit[0] != kind:
                            raise _NoForm("Windows of two grouping units")
                        aggregated()
                        unit[0] = kind
                        n.outputs[name] = n.aggregate(spec, _conj(rows))
                        repeated.add(name)
                        level = "window"
            elif tag == "group" and isinstance(s[1], list) and isinstance(s[-1], dict):
                kind = keyed(s[1])
                if kind is not None and level == "rows" and not parent:
                    # One row per entity, or per entity and calendar day (a daily grouping).
                    aggregated()
                    unit[0] = kind
                    for name, spec in s[-1].items():
                        n.outputs[name] = n.aggregate(spec, _conj(rows))
                    level = "entities"
                elif s[1] == [] and level == "entities" and unit[0] == "entity":
                    # A peak over entities: max or min of one per-entity value.
                    for name, spec in s[-1].items():
                        if _tag(spec) not in ("max", "min") or not isinstance(spec, list):
                            raise _NoForm("An aggregate over all entities")
                        n.outputs[name] = ("peak", spec[0], n.value(spec[1]))
                else:
                    # An empty key over rows, or any other key, is not one row per entity.
                    raise _NoForm("A group that is not keyed by entity")
            else:
                raise _NoForm("An unsupported step")

    if parent:
        steps(list(plan.get("before", [])))
        if level != "rows":
            raise _NoForm("Parent rows are aggregated only by the rollup")
        rollup = plan.get("rollup") or {}
        if not isinstance(rollup, dict):
            raise _NoForm("A malformed rollup")
        for name, spec in rollup.items():
            n.outputs[name] = n.aggregate(spec, _conj(rows))
        support.append(("parents",))  # every parent row, also one without any child row
        level = "entities"
        steps(list(plan.get("steps", [])))
    else:
        if plan.get("before") or plan.get("rollup"):
            raise _NoForm("Detail plans have no parent rows")
        steps(list(plan.get("steps", [])))
        if level == "rows" and plan.get("result") == ["distinct", "entity"] and not post:
            # The distinct entities of the filtered rows are the entities with at least one row
            # passing every filter: one per-entity count of at least 1.
            conditions.append(("bound", "ge", ("count", None, _conj(rows)), 1))
            support.append(("rows", ()))
            level = "entities"
        if level == "rows":
            raise _NoForm("No per-entity grain")
    windowed = level == "window"
    result = plan.get("result")
    daily = unit[0] == "entity-day"
    if result in (["distinct", "entity"],) or (parent and result == ["count"]):
        # After a daily grouping: the entities with at least one qualifying day.
        report: tuple = ("entities",)
    elif daily and result == ["count"] and level == "entities":
        report = ("groups",)  # the qualifying entity-days themselves
    elif parent and result == ["sum", "budget"]:
        report = ("parent-amount",)
    elif isinstance(result, list) and _tag(result) == "sum" and len(result) == 2 and result[1] in n.outputs:
        # One row per entity: the sum over entities. After a window the rows are still detail
        # rows, and a per-entity value repeated on each of them is summed once per row (a count
        # times the entity's row count), which no entity-grain total states.
        if level != "entities" or result[1] in repeated:
            raise _NoForm("A per-entity value summed over detail rows")
        report = ("total", n.outputs[result[1]])
    elif windowed and isinstance(result, list) and _tag(result) in ("count", "sum"):
        # Rows of the qualifying entities after a per-entity window: their total. The summed
        # field must be a row value (a repeated window output has no row term and is refused).
        report = ("total", n.aggregate(result, _conj([*rows, *post])))
    else:
        raise _NoForm("An unsupported result")
    if post and report[0] != "total":
        raise _NoForm("Row filters after a window that no total reads")
    grain = "parent" if parent else unit[0]
    return Structure(grain, _set(conditions), _set(parents), report, support[0] if support else ())


_OPS = {
    "ge": lambda a, b: a >= b,
    "le": lambda a, b: a <= b,
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a > b,
    "lt": lambda a, b: a < b,
}


def _empty(value: object) -> int | None:
    """A per-entity value over an empty row set: 0 for counts and conditional sums, unknown
    (None) for anything else (ranges, peaks, parent fields), which is never assumed."""
    if type(value) is int:
        return value
    if isinstance(value, tuple) and value:
        if value[0] in ("count", "sum") and len(value) == 3:
            return 0
        if value[0] in ("sub", "add") and len(value) == 3:
            a, b = _empty(value[1]), _empty(value[2])
            if a is None or b is None:
                return None
            return a - b if value[0] == "sub" else a + b
    return None


def fails_empty(conditions: tuple) -> bool:
    """Whether the conjunction of conditions is proven false for an entity whose aggregates all
    read no row. An SQL total over no row is NULL or 0; both fail a comparison that 0 fails."""
    for cond in conditions:
        if cond[0] not in ("bound", "compare") or cond[1] not in _OPS:
            continue
        a = _empty(cond[2])
        b = _empty(cond[3])
        if a is not None and b is not None and not _OPS[cond[1]](a, b):
            return True
    return False


def _excludes_empty(plan: object) -> bool:
    """Whether the plan's own conditions are proven to exclude an entity without matching rows."""
    try:
        return fails_empty(structure(plan).conditions)
    except (_NoForm, *_ERRORS):
        return False


def equivalent(a: object, b: object) -> bool:
    """Whether two plans are proven to compute the same number by the restricted normal form.

    Three facts are proven, not only the predicates:
    - input: every aggregate has the same kind, field and full row predicate (row filters before
      it included), and every condition, parent condition and report are equal;
    - output grain: a per-entity value is totalled once per entity, never once per detail row
      (a window output repeated on each row has no normal form as a total);
    - entity support: the entities that exist before the conditions are the same, or every entity
      in only one of the two supports fails the conditions. Equal normal forms put both supports'
      row predicates inside every aggregate, so such an entity has every aggregate over no row;
      it is excluded on both sides exactly when the conjunction fails at those empty values. A
      zero-admitting condition (no matches, an upper bound) needs equal supports.
    Parent and entity grain also need no parent condition and a report other than the parent
    amount. Without a normal form, only identical plans are equivalent.
    """
    if a == b:
        return True
    try:
        sa, sb = structure(a), structure(b)
    except (_NoForm, *_ERRORS):
        return False
    if (sa.conditions, sa.parents, sa.report) != (sb.conditions, sb.parents, sb.report):
        return False
    if sa.grain != sb.grain and {sa.grain, sb.grain} != {"entity", "parent"}:
        return False  # a daily grouping is never the same grouping as one per entity
    if sa.grain != sb.grain and (sa.parents or sa.report[0] in ("parent-amount",)):
        return False
    if sa.support == sb.support and sa.support:
        return True
    return bool(sa.support and sb.support) and fails_empty(sa.conditions)


def references(question: str, r: Release, found: Reading | None = None, daily: bool = False) -> list[dict]:
    """The checked plans of the question's own typed readings: pure checks, then lowering.

    From the shared reading (opt-in day windows included): the clause frame's readings when the
    frame reads a grouped question, otherwise the bounded phrase parser's (span_parse), which
    reads a qualified question after a generic frame stop or a calendar-day grouping. A text
    that fails the pure checks (syntax, meanings, unit, wording) or lowering is not a reference.
    Composition still runs the full chain before anything is offered; these plans only serve as
    the evidence an earlier plan must match.
    """
    from trial import span_parse, span_reader

    found = found if found is not None else span_reader.reading(question, r)
    frame, g = found.frame, found.grounded
    if g is None:
        return []
    if frame is None:
        return list(span_parse.parse(found, r, daily).plans)
    if not (frame.grouped and frame.tests):
        return []
    g = restated(g, frame)
    out: list[dict] = []
    try:
        texts = programs(frame)
    except _ERRORS:
        return []
    for text in texts:
        try:
            program, _ = precheck(g, text, windows=True)
            out.append(lower(g, program, isinstance(r, RelatedRelease), windows=True))
        except _ERRORS:
            continue
    return out


def proven(
    question: str, r: Release, plan: object, found: Reading | None = None, daily: bool = False
) -> bool | None:
    """True when the plan is equivalent to a checked reading of the question, False when it is
    not, None when neither the frame nor the parser offers a reading to compare with."""
    refs = references(question, r, found, daily)
    if not refs:
        return None
    return any(equivalent(plan, ref) for ref in refs)


def unproven(tokens: list[str], plan: dict) -> bool:
    """Without a frame: a qualified entity with a row report needs a per-entity aggregate.

    The wording names an entity followed by a relative opener ("stations that had ...", "for
    stations with ..."), and the head does not count entities. A plan with no per-entity
    aggregate can only have merged that qualification into the reported rows.
    """
    openers = {"that", "which", "who", "whose", "with", "having", "where"}
    qualified = any(
        w == "@entity" and k + 1 < len(tokens) and tokens[k + 1] in openers for k, w in enumerate(tokens)
    )
    if not qualified:
        return False
    try:
        ph = phases(plan)
    except _ERRORS:
        return True
    return ph.rows_report and not ph.per_entity
