"""Check one synthesized program against its question, then verify its plan end to end.

Checks run in a fixed order and each failure is named:

1. syntax       the closed program language (synth_program.parse)
2. meanings     every numbered value is used, every number exactly once, each
                number bounds a quantity of its own unit
3. unit         the reported unit is the unit the wording asks for (first head
                cue, and the shared request reader when it names one)
4. wording      closed operator cues and program operators imply each other:
                ranking, negation, universals, alternatives, distinct counts,
                peaks, comparisons, subtraction, temporal order, per-group
                wording, kept ties and signs, named amounts; a qualitative
                comparison is bound to its "A than B" wording (direction,
                strictness, which values belong to which side, one unit on
                both sides) and a day comparison to its temporal cue
                (strictness and the anchor phrase after the cue)
5. lower        a representable typed plan (synth_lower)
6. compile      the released compiler and its explanation, widened arithmetic
7. consistency  the shared check that every named value and field is used
8. output       the shared unit of the compiled plan
9. screen       the shared scalar screen
10. obligation  the stage path's obligations of the wording on the exact plan
11. admission   the shared assessment

Nothing is repaired: the first failure rejects the program.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial import intent_legacy, stage_path
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.portable_admission import assess, screen
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import requested
from trial.stage_compiler import _ASKED, UNIT
from trial.stage_graph import _JOIN
from trial.stage_ground import DAY_WORDS, PUNCT
from trial.suggestion_catalog import compact
from trial.synth_ground import (
    BELOW,
    DISTINCT,
    EARLIER,
    EXCEEDS,
    FEWEST,
    FIRST,
    GREATER,
    GROUPING,
    LAST,
    LATER,
    MOST,
    NEGATION,
    ONLY,
    OR,
    SMALLER,
    SUBTRACT,
    SUBTRACT_CUES,
    UNCLEAR_TIME,
    UNITS,
    UNIVERSAL,
    Grounded,
    head,
)
from trial.synth_lower import lower
from trial.synth_program import Program, parse, render

_KEY_UNIT = {"entity": "entities", "area": "areas", "day": "days"}
_NOUN = {"entity": frozenset({"@entity"}), "area": frozenset({"@area"}), "day": DAY_WORDS}
_MIRROR = {"gt": "lt", "lt": "gt"}
OUTNUMBER = frozenset({"outnumber", "outnumbers", "outnumbered", "outnumbering"})
_SIDE_NOUNS = frozenset({"@event", "@cents", "@units", "@area", "@entity"})


class Rejected(ValueError):
    """A program that failed one named check."""

    def __init__(self, stage: str):
        super().__init__("Rejected at " + stage)
        self.stage = stage


@dataclass
class _Uses:
    values: set[int] = field(default_factory=set)
    bounds: list[tuple[int, str]] = field(default_factory=list)
    row_bounds: set[int] = field(default_factory=set)
    ranks: list[tuple[str, bool]] = field(default_factory=list)
    days: list[tuple[str, str]] = field(default_factory=list)
    fields: set[str] = field(default_factory=set)
    distinct: set[str] = field(default_factory=set)
    negated: bool = False
    alls: bool = False
    ors: bool = False
    compares: bool = False
    subtract: bool = False
    peak: str = ""
    windows: set[int] = field(default_factory=set)  # opt-in day-window numbers
    parent_days: list[str] = field(default_factory=list)  # opt-in: comparators with the parent's day


def unit_of(m: tuple) -> str:
    if m[0] == "rows":
        return "rows"
    if m[0] == "sum":
        return m[1]
    return _KEY_UNIT[m[1]]


def _row(u: _Uses, x: tuple) -> None:
    kind = x[0]
    if kind == "p":
        u.values.add(x[1])
    elif kind == "n":
        u.bounds.append((x[1], x[2]))
        u.row_bounds.add(x[1])
        u.fields.add(x[2])
    elif kind == "opened":
        # Opt-in: the row's day against its parent's opening day, with optional window numbers.
        u.parent_days.append(x[1])
        u.negated |= x[1] == "ne"
        for n in x[2:]:
            u.bounds.append((n, "days"))
            u.row_bounds.add(n)
            u.windows.add(n)
    elif kind == "day":
        u.days.append((x[1], x[2]))
        u.negated |= x[1] == "ne"
        if x[3] is not None:
            _row(u, x[3])
        for n in x[4:]:
            # Opt-in day window: its numbers bound days between a row and its anchor.
            u.bounds.append((n, "days"))
            u.row_bounds.add(n)
            u.windows.add(n)
    elif kind == "not":
        u.negated = True
        _row(u, x[1])
    else:
        u.ors |= kind == "or"
        for y in x[1]:
            _row(u, y)


def _measure(u: _Uses, m: tuple | str) -> None:
    if isinstance(m, str):
        require(m == "budget")
        u.fields.add("budget")
        return
    if m[0] == "sum":
        u.fields.add(m[1])
    elif m[0] == "distinct":
        u.distinct.add(m[1])
    if m[-1] is not None:
        _row(u, m[-1])


def uses(p: Program) -> _Uses:
    """Every meaning, field and operator a program uses."""
    u = _Uses()
    for row in (*p.before, *p.after):
        _row(u, row)
    if p.rank is not None:
        u.ranks.append((p.rank[0], p.rank[1]))
        if p.rank[2] is not None:
            _row(u, p.rank[2])
    for t in p.qualify:
        kind = t[0]
        if kind in ("any", "none", "all"):
            _row(u, t[1])
            u.negated |= kind == "none"
            u.alls |= kind == "all"
        elif kind == "parent":
            u.values.add(t[1])
            u.negated |= t[2]
        elif kind == "bound":
            _measure(u, t[2])
            u.bounds.append((t[1], "budget" if t[2] == "budget" else unit_of(t[2])))
        else:
            u.compares = True
            u.negated |= t[1] == "ne"
            _measure(u, t[2])
            _measure(u, t[3])
    rep = p.report
    if rep[0] == "budget":
        u.fields.add("budget")
    elif rep[0] in ("max", "min"):
        u.peak = rep[0]
        _measure(u, rep[1])
    elif rep[0] == "value":
        _measure(u, rep[1])
        if rep[2] is not None:
            u.subtract = True
            _measure(u, rep[2])
    return u


def report_unit(p: Program) -> str:
    """The unit of the one number a program returns. Raises on a mixed or undefined unit."""
    rep = p.report
    if rep[0] == "groups":
        require(len(p.group) == 1)
        return _KEY_UNIT[p.group[0]]
    if rep[0] == "budget":
        return "budget"
    if rep[0] in ("max", "min"):
        require(bool(p.group))
        return unit_of(rep[1])
    _, m, minus = rep
    unit = unit_of(m)
    if minus == "budget":
        require(unit == "cents")
    elif minus is not None:
        require(unit_of(minus) == unit and unit in ("rows", "units", "cents"))
    return unit


def _meanings(g: Grounded, p: Program) -> None:
    u = uses(p)
    require(u.values == set(range(1, len(g.values) + 1)))
    require(sorted(i for i, _ in u.bounds) == list(range(1, len(g.bounds) + 1)))
    for i, unit in u.bounds:
        require(g.bounds[i - 1].unit == unit)
        # "100 cents each": a bound of every single row, never of a total.
        require(not g.bounds[i - 1].each or i in u.row_bounds)
    # A day-window number is used exactly as a window, and only a window number is (opt-in only;
    # by default no bound is a window and no program has one).
    require(u.windows == {i for i, b in enumerate(g.bounds, 1) if b.window})


def _unit(g: Grounded, p: Program) -> str:
    unit = report_unit(p)
    require(head(g) == unit)
    # "count each batch once" restates a distinct count of exactly that object.
    require(not g.dedup or g.dedup == unit)
    try:
        asked = requested(g.question, g.text)
    except _ERRORS:
        asked = None
    require(asked not in _ASKED or _ASKED[asked] == unit)
    return unit


def _vals(x: tuple | None, anchors: bool = True) -> set[int]:
    """The value numbers a row tree names; without anchors, not inside first() or last()."""
    if x is None:
        return set()
    kind = x[0]
    if kind == "p":
        return {x[1]}
    if kind in ("n", "opened"):
        return set()
    if kind == "day":
        return _vals(x[3]) if anchors else set()
    if kind == "not":
        return _vals(x[1], anchors)
    return set().union(*(_vals(y, anchors) for y in x[1]))


def _mvals(m: tuple | str) -> set[int]:
    return set() if isinstance(m, str) else _vals(m[-1])


def _trees(p: Program) -> list[tuple]:
    """Every row tree of a program: keeps, ranking, tests and the reported measures."""
    out = [*p.before, *p.after]
    if p.rank is not None and p.rank[2] is not None:
        out.append(p.rank[2])
    measures: list = []
    for t in p.qualify:
        if t[0] in ("any", "none", "all"):
            out.append(t[1])
        elif t[0] == "bound":
            measures.append(t[2])
        elif t[0] == "cmp":
            measures += [t[2], t[3]]
    rep = p.report
    if rep[0] in ("max", "min"):
        measures.append(rep[1])
    elif rep[0] == "value":
        measures += [rep[1], rep[2]]
    for m in measures:
        if isinstance(m, tuple) and m[-1] is not None:
            out.append(m[-1])
    return out


def _days(x: tuple, kind: str = "day") -> list[tuple]:
    """The day comparisons of a row tree: with an anchor ("day"), or opt-in with the parent's
    own day ("opened")."""
    if x[0] == kind:
        return [x]
    if x[0] == "not":
        return _days(x[1], kind)
    if x[0] in ("and", "or"):
        return [d for y in x[1] for d in _days(y, kind)]
    return []


def _clause_end(t: list[str], start: int) -> int:
    end = start
    while end < len(t) and t[end] not in PUNCT:
        end += 1
    return end


def _side_unit(words: list[str]) -> str:
    """The unit one side of a comparison names: an amount, distinct places or days, or rows."""
    for w in words:
        if w in ("@cents", "@units"):
            return UNITS[w]
    if set(words) & DISTINCT:
        if "@area" in words:
            return "areas"
        if set(words) & DAY_WORDS:
            return "days"
        return "entities" if "@entity" in words else ""
    return "rows" if "@event" in words else ""


def _structures(g: Grounded) -> list[tuple[int, int, int, int, str]]:
    """Each "A than B" of the wording: (cue, than, end of B's noun phrase, clause end, direction).

    The cue is the nearest comparative word before "than" in the same clause.
    A "than" without one raises.
    """
    t = list(g.tokens)
    out = []
    for m in range(len(t)):
        if g.free[m] and t[m] in OUTNUMBER:
            # "A outnumbered B": A is the clause before the verb, B the phrase after it.
            lo = m - 1
            while lo >= 0 and t[lo] not in PUNCT:
                lo -= 1
            end = _clause_end(t, m + 1)
            head = m + 1
            while head < end and t[head] not in _SIDE_NOUNS:
                head += 1
            out.append((lo, m, min(head + 1, end), end, "gt"))
            continue
        if not g.free[m] or t[m] != "than" or (m and t[m - 1] == "other"):
            continue
        k = m - 1
        while k >= 0 and t[k] not in PUNCT and not (g.free[k] and t[k] in GREATER | SMALLER):
            k -= 1
        require(k >= 0 and t[k] not in PUNCT)
        end = _clause_end(t, m + 1)
        head = m + 1
        while head < end and t[head] not in _SIDE_NOUNS:
            head += 1
        out.append((k, m, min(head + 1, end), end, "gt" if t[k] in GREATER else "lt"))
    return out


def _comparisons(g: Grounded, p: Program) -> None:
    """Bind every qualitative comparison to its wording: direction, strictness, sides and unit.

    "more A than B" is A > B and never A >= B; the mirrored B < A is the same
    test. A value written in the A phrase belongs to A only, a value in B's
    noun phrase to B only, and any other value to both sides or neither. Both
    sides have the unit the wording names. A comparison with a parent amount
    compares cents and takes its direction from the one cue the wording has.
    """
    t = list(g.tokens)
    found = _structures(g)
    tests = [x for x in p.qualify if x[0] == "cmp"]
    require(len(tests) <= 1 and len(found) <= 1)
    if found:
        require(bool(tests))
    if not tests:
        return
    _, op, left, right = tests[0]
    if isinstance(right, str):
        require(unit_of(left) == "cents")
        ops = {s[-1] for s in found}
        ops |= {"gt" for k in range(len(t)) if g.free[k] and t[k] in EXCEEDS}
        ops |= {"lt" for k in range(len(t)) if g.free[k] and t[k] in BELOW}
        require(ops == {op})
        return
    require(len(found) == 1)
    k, m, head, end, want = found[0]
    if op == _MIRROR.get(want):
        left, right, op = right, left, want
    require(op == want)
    unit = _side_unit(t[k + 1 : m]) or _side_unit(t[m + 1 : head])
    require(bool(unit) and unit_of(left) == unit and unit_of(right) == unit)
    lv, rv = _mvals(left), _mvals(right)
    # Values used anywhere else in the program: a keep, another test, the report.
    rest = replace(p, qualify=tuple(x for x in p.qualify if x[0] != "cmp"))
    outside = set().union(*(_vals(x) for x in _trees(rest)), *_parents(rest))
    left_kinds = {v.kind for v in g.values if any(k < a < m for a in v.at)}
    for i, v in enumerate(g.values, 1):
        in_left = any(k < a < m for a in v.at)
        in_right = any(m < a < head for a in v.at)
        # "more A at X than B at Y": a modifier of B of the same kind as A's is B's own.
        own = v.kind in left_kinds and any(head <= a < end for a in v.at)
        require(not (in_left and (in_right or own)))
        if in_left:
            require(i in lv and i not in rv and i not in outside)
        elif in_right or own:
            require(i in rv and i not in lv and i not in outside)
        else:
            require((i in lv) == (i in rv))


def _temporal(g: Grounded, p: Program) -> None:
    """Bind a day comparison to its temporal cue: direction, strictness and anchor.

    "after" is strict (>) and "on or after" inclusive (>=); "before" and "on or
    before" likewise. "since" and "until" are refused. The anchor of
    first(R) or last(R) is the noun phrase after the cue: its first or last
    word and exactly the values up to its event noun, and no value may follow
    that noun in the clause. A value of the anchor is used elsewhere only if
    the wording also names it outside the anchor.
    """
    t = list(g.tokens)
    free = [k for k in range(len(t)) if g.free[k]]
    require(not any(t[k] in UNCLEAR_TIME for k in free))
    cues = []
    for k in free:
        if t[k] in LATER | EARLIER:
            inclusive = t[max(0, k - 2) : k] == ["on", "or"]
            strict = "gt" if t[k] in LATER else "lt"
            cues.append((k, {"gt": "ge", "lt": "le"}[strict] if inclusive else strict))
    days = [d for x in _trees(p) for d in _days(x)]
    parents = [d for x in _trees(p) for d in _days(x, "opened")]
    require(len(days) + len(parents) == len(cues) <= 1)
    if parents:
        # Opt-in: the cue's own direction and strictness against the parent's opening day,
        # written as the noun phrase after the cue, with no first/last event and no value there.
        (op, *numbers), (c, want) = parents[0][1:], cues[0]
        require(op == want)
        end = _clause_end(t, c + 1)
        require("@opened" in t[c + 1 : end])
        require(not any(g.free[j] and t[j] in FIRST | LAST for j in range(c + 1, end)))
        require(not any(c < a < end for v in g.values for a in v.at))
        if numbers:
            limits = [g.bounds[i - 1] for i in numbers]
            inclusive = op in ("ge", "le")
            require(all(b.window for b in limits) and limits[-1].end == (c - 2 if inclusive else c))
            if len(limits) == 2:
                low, high = limits
                require(low.op == "ge" and high.op == "le" and low.end <= high.start)
                require(low.value <= high.value and (inclusive or low.value >= 1))
        return
    if not days:
        return
    (op, which, inner), (c, want) = days[0][1:4], cues[0]
    require(op == want)
    if len(days[0]) > 4:
        # An opt-in day window is the distance written directly before its own cue; a two-sided
        # one is its lower then its upper endpoint, adjacent, the upper one ending at the cue.
        limits = [g.bounds[i - 1] for i in days[0][4:]]
        inclusive = op in ("ge", "le")
        require(all(b.window for b in limits) and limits[-1].end == (c - 2 if inclusive else c))
        if len(limits) == 2:
            low, high = limits
            require(low.op == "ge" and high.op == "le" and low.end <= high.start)
            require(low.value <= high.value and (inclusive or low.value >= 1))
    end = _clause_end(t, c + 1)
    words = FIRST if which == "first" else LAST
    picks = [j for j in range(c + 1, end) if g.free[j] and t[j] in words]
    require(bool(picks))
    head = picks[0] + 1
    while head < end and t[head] != "@event":
        head += 1
    require(head < end)
    anchor = {i for i, v in enumerate(g.values, 1) if any(c < a <= head for a in v.at)}
    require(not any(head < a < end for v in g.values for a in v.at))
    require(anchor == _vals(inner))
    outside = set().union(*(_vals(x, anchors=False) for x in _trees(p)), *_parents(p))
    for i in anchor & outside:
        require(any(not c < a < end for a in g.values[i - 1].at))
    # A number written in the anchor phrase ("first had a Tinted treatment costing more than
    # 5200 cents") bounds the anchor rows only; any other number never bounds them.
    written = {n for n, b in enumerate(g.bounds, 1) if c < b.start < end}
    require(_bnums(inner) == written)
    elsewhere = set().union(*(_bnums(x, anchors=False) for x in _trees(p)))
    elsewhere |= {x[1] for x in p.qualify if x[0] == "bound"}
    require(not written & elsewhere)


def _bnums(x: tuple | None, anchors: bool = True) -> set[int]:
    """The row-level number meanings a row tree uses; without anchors, not inside first() or last()."""
    if x is None:
        return set()
    kind = x[0]
    if kind == "n":
        return {x[1]}
    if kind in ("p", "opened"):
        return set()
    if kind == "day":
        return _bnums(x[3]) if anchors else set()
    if kind == "not":
        return _bnums(x[1], anchors)
    return set().union(*(_bnums(y, anchors) for y in x[1]))


def _parents(p: Program) -> list[set[int]]:
    return [{x[1]} for x in p.qualify if x[0] == "parent"]


def _pooled(g: Grounded) -> bool:
    """Two values of one kind joined by "and" pool their rows: "Tinted and Rinsed treatments"."""
    spots = sorted((k, v.kind) for v in g.values for k in v.at)
    for (a, kind), (b, other) in zip(spots, spots[1:], strict=False):
        between = set(g.tokens[a + 1 : b])
        if kind == other and between and between <= _JOIN and "and" in between:
            return True
    return False


def _wording(g: Grounded, p: Program) -> None:
    u = uses(p)
    t = list(g.tokens)
    free = [k for k in range(len(t)) if g.free[k]]
    words = {t[k] for k in free}

    # Ranking: a first or last cue is used, in its own direction, with its owner.
    picks = [k for k in free if t[k] in FIRST | LAST and not stage_path._calendar(t, k)]
    used = [*u.ranks, *((which, False) for _, which in u.days)]
    require(bool(picks) == bool(used))
    for which, overall in used:
        cues = [k for k in picks if t[k] in (FIRST if which == "first" else LAST)]
        require(any(stage_path._owned(t, k) != overall for k in cues))
    for k in picks:
        require(any(which == ("first" if t[k] in FIRST else "last") for which, _ in used))

    # Negation, universals and alternatives.
    other_than = any(t[k] == "other" and t[k + 1 : k + 2] == ["than"] for k in free)
    require(bool(words & NEGATION or other_than) == u.negated)
    if words & ONLY:
        require(u.alls)
    if u.alls:
        require(bool(words & UNIVERSAL))
    # The "or" of "on or after" belongs to the temporal cue.
    inclusive = LATER | EARLIER
    timed = {k for k in free if t[k] == "or" and 0 < k < len(t) - 1}
    timed = {k for k in timed if t[k - 1] == "on" and t[k + 1] in inclusive}
    alternatives = {t[k] for k in free if k not in timed} & OR
    if alternatives:
        require(u.ors)
    if u.ors:
        require(bool(alternatives) or _pooled(g))

    # Distinct counts and peaks.
    if words & DISTINCT:
        require(bool(u.distinct))
    for name in u.distinct:
        require(bool(words & DISTINCT or set(t) & _NOUN[name]) or (name == "day" and g.daily))
    most, fewest = bool(words & MOST), bool(words & FEWEST)
    require(not (most and fewest))
    require((u.peak == "max") == most and (u.peak == "min") == fewest)

    # Comparisons, subtraction and temporal order, each bound to its wording.
    _comparisons(g, p)
    _temporal(g, p)
    if words & SUBTRACT:
        require(u.subtract)
    if u.subtract:
        require(bool(words & SUBTRACT_CUES))
    if "less" in words:
        require(u.subtract or u.compares)

    # Groups: each key is named, per-group wording is grouped, a group is consumed.
    if "same" in words:
        require(bool(p.group) or any(op == "eq" for op, _ in u.days))
    if g.daily:
        require("day" in p.group)
    if "day" in p.group:
        require(g.daily or bool(set(t) & DAY_WORDS))
    if "area" in p.group:
        require("@area" in t)
    if "entity" in p.group:
        require("@entity" in t)
    for k in free:
        if t[k] not in GROUPING:
            continue
        j = k + 2 if t[k + 1 : k + 2] == ["calendar"] else k + 1
        noun = t[j] if j < len(t) else ""
        if noun == "@entity":
            per_entity = p.rank is not None and not p.rank[1]
            require("entity" in p.group or per_entity or bool(u.days))
        elif noun == "@area":
            require("area" in p.group)
        elif noun in DAY_WORDS:
            require("day" in p.group)
    if p.group:
        require(bool(p.qualify) or p.report[0] in ("groups", "max", "min"))
    if g.ties:
        require(bool(u.ranks or u.days))
    if g.signed:
        rep = p.report
        require(rep[0] in ("value", "max", "min") and rep[1][0] == "sum")

    # A field is used only where the wording names it or a number bounds it.
    for name in ("units", "cents"):
        if name in u.fields:
            require("@" + name in t or any(b.unit == name for b in g.bounds))
    if "budget" in u.fields:
        require("@budget" in t)


def _at(stage: str, call, *args):
    try:
        return call(*args)
    except Rejected:
        raise
    except _ERRORS as exc:
        raise Rejected(stage) from exc


def _require(condition: bool) -> None:
    require(condition)


def precheck(g: Grounded, text: object, windows: bool = False) -> tuple[Program, str]:
    """The pure checks before lowering: syntax, meanings, unit and wording. No compiler.

    `windows` (default off) admits the opt-in day-window form of the program language.
    """
    program = _at("syntax", parse, text, windows)
    _at("meanings", _meanings, g, program)
    measure = _at("unit", _unit, g, program)
    _at("wording", _wording, g, program)
    return program, measure


def verify(
    question: str,
    r: Release,
    g: Grounded,
    text: object,
    windows: bool = False,
    wording: str | None = None,
) -> dict:
    """The admitted plan of one program for one grounded question, or Rejected(stage).

    Both options default to off and leave the established checks unchanged:
    - `windows` admits and lowers the opt-in day-window form; every later check (compile,
      consistency, output, screen, obligation, admission) is the same;
    - `wording` is the text the wording obligations read (an opt-in normal form of the
      question, with every rewrite proven); admission still reads the question itself.
    """
    program, measure = precheck(g, text, windows)
    plan = _at("lower", lower, g, program, isinstance(r, RelatedRelease), windows)
    explanation = _at("compile", lambda: prepare(plan, r).explanation)
    sql = _at("compile", widened, plan, r)
    _at("consistency", lambda: _require(_consistent(g.question, plan, r)))
    produced = _at("output", intent_legacy.output, plan)
    _at("output", _require, produced is None or produced == UNIT[measure])
    _at("screen", lambda: _require(screen(sql, r) is None))
    said = question if wording is None else wording
    _at("obligation", lambda: _require(not stage_path._violates(said, plan, r)))
    packet = dict(answerable=True, sql=sql, missing=[])
    job = dict(question=question, arm="native", skip=None)
    _at("admission", lambda: _require(assess(job, payload(compact(packet)), None, r).kind == "sql"))
    return dict(typed=plan, report=measure, program=render(program), explanation=explanation, sql=sql)
