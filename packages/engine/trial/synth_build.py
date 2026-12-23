"""Build a few verified calculations from the grounded meanings of one question, before any model.

The builder never reads the sentence as a whole. It derives a bounded set of
programs from what was grounded and from closed structural cues:

- the requested unit (head) fixes the reported measure;
- values are read as runs (values of one kind joined by "or", "and" or a comma);
  a negation or "only" directly before a run fixes its polarity;
- a number attaches to the values inside its own noun phrase and is placed by
  its unit: a count, distinct days, places or entities, or a parent amount are
  group tests; an amount is a row filter, a group total or one described row;
- shapes, each gated by a cue: flat rows, one group grain (entity, day, area,
  entity and day), a ranking, a temporal anchor, an "A than B" comparison, a
  signed difference by operand order;
- each remaining run takes one role: a row filter, a condition of the reported
  rows only, or a group test.

Every candidate passes the same synth_check chain as a written program. The
pure checks run first on at most MAX_GENERATED texts; at most MAX_CHECKED may
reach lowering and compilation, otherwise the builder gives up. Only 1 to
MAX_SHOWN distinct admitted plans are offered; otherwise nothing is.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.scoped_draft import Release
from trial import stage_path
from trial.relation_path import _ERRORS
from trial.stage_graph import _JOIN
from trial.stage_ground import DAY_WORDS, PUNCT
from trial.suggestion_catalog import compact
from trial.synth_check import Rejected, _side_unit, _structures, precheck, verify
from trial.synth_ground import (
    EARLIER,
    FEWEST,
    FIRST,
    GROUPING,
    LAST,
    LATER,
    MOST,
    NEGATION,
    ONLY,
    SUBTRACT,
    UNCLEAR_TIME,
    Grounded,
    head,
    noun_after,
)

MAX_UNITS = 4
MAX_GENERATED = 256
MAX_CHECKED = 12
MAX_SHOWN = 6

_BRIDGE = frozenset(
    """
    a an the any at in from on by with of had have has did do does was were is are been be @event their
    its
    """.split()
)
_FIELD = {"days": "day", "areas": "area", "entities": "entity"}
_KEY_UNIT = {"entity": "entities", "area": "areas", "day": "days"}


class _TooMany(ValueError):
    pass


@dataclass(frozen=True)
class Run:
    """Values of one kind written together, with the polarity the wording gives them."""

    values: tuple[int, ...]
    kind: str
    start: int
    end: int
    joiner: str
    negated: bool
    only: bool

    def text(self) -> str:
        return " or ".join(f"p{i}" for i in self.values)

    def each(self) -> list[str]:
        return [f"p{i}" for i in self.values]


def _wrap(x: str) -> str:
    return f"({x})" if " or " in x or " and " in x else x


def conj(parts: list[str]) -> str | None:
    parts = [p for p in parts if p]
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else " and ".join(_wrap(p) for p in parts)


def _negate(x: str) -> str:
    return "not " + _wrap(x)


def runs(g: Grounded) -> list[Run]:
    """The value runs of a grounded question, in reading order."""
    t = g.tokens
    spots = sorted((k, i, v.kind) for i, v in enumerate(g.values, 1) for k in v.at)
    groups: list[list[tuple[int, int, str]]] = []
    for spot in spots:
        if groups:
            last = groups[-1][-1]
            between = set(t[last[0] + 1 : spot[0]])
            if spot[2] == last[2] and between and between <= _JOIN and between & {"or", "and", ","}:
                groups[-1].append(spot)
                continue
        groups.append([spot])
    out = []
    for members in groups:
        gaps = {w for a, b in zip(members, members[1:], strict=False) for w in t[a[0] + 1 : b[0]]}
        joiners = gaps & {"or", "and"}
        require(len(joiners) <= 1)
        start, end = members[0][0], members[-1][0]
        k = start - 1
        while k >= 0 and g.free[k] and t[k] in _BRIDGE:
            k -= 1
        cue = t[k] if k >= 0 and g.free[k] else ""
        other = cue == "than" and k > 0 and t[k - 1] == "other"
        values = tuple(dict.fromkeys(i for _, i, _ in members))
        out.append(
            Run(
                values=values,
                kind=members[0][2],
                start=start,
                end=end,
                joiner=next(iter(joiners), ""),
                negated=cue in NEGATION or other,
                only=cue in ONLY,
            )
        )
    return out


def _noun(g: Grounded, end: int) -> int:
    at = {k for v in g.values for k in v.at} | set(g.scoped)
    return noun_after(list(g.tokens), end, at)


def _attached(g: Grounded, rs: list[Run]) -> dict[int, list[Run]]:
    """The runs inside each number's own noun phrase: "at least 2 Tinted treatments"."""
    out: dict[int, list[Run]] = {}
    for n, b in enumerate(g.bounds, 1):
        j = _noun(g, b.end)
        out[n] = [x for x in rs if b.end <= x.start and x.end < j]
    return out


def _cond(x: Run) -> str:
    return _negate(x.text()) if x.negated else x.text()


def _measure(unit: str, focus: str | None) -> str:
    if unit == "rows":
        return f"rows({focus})" if focus else "rows"
    if unit in ("units", "cents"):
        return f"sum({unit},{focus})" if focus else f"sum({unit})"
    field = _FIELD.get(unit)
    if field is None:
        return ""
    return f"distinct({field},{focus})" if focus else f"distinct({field})"


def _reports(g: Grounded, unit: str, focus: str | None, group: tuple[str, ...]) -> list[str]:
    words = {t for t, f in zip(g.tokens, g.free, strict=True) if f}
    m = _measure(unit, focus)
    if words & MOST or words & FEWEST:
        return [f"{'max' if words & MOST else 'min'}({m})"] if group and m else []
    if unit == "budget":
        return ["budget"] if group == ("entity",) and focus is None else []
    out = []
    if len(group) == 1 and _KEY_UNIT[group[0]] == unit and focus is None:
        out.append("groups")
    elif m:
        out.append(m)
    if words & SUBTRACT and unit == "cents" and "@budget" in g.tokens and group == ("entity",):
        out.append(f"{_measure('cents', focus)}-budget")
    return out


class _Out:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def add(self, text: str) -> None:
        if text not in self.texts:
            self.texts.append(text)
            if len(self.texts) > MAX_GENERATED:
                raise _TooMany("Too many candidates")


def _flat(g: Grounded, unit: str, rs: list[Run], out: _Out) -> None:
    if any(b.unit not in ("units", "cents") for b in g.bounds) or any(x.only for x in rs):
        return
    bounds = [f"n{n}({b.unit})" for n, b in enumerate(g.bounds, 1)]
    words = [(k, t) for k, (t, f) in enumerate(zip(g.tokens, g.free, strict=True)) if f]
    cut = next((k for k, t in words if t in SUBTRACT), -1)
    if cut < 0:
        for report in _reports(g, unit, conj([*map(_cond, rs), *bounds]), ()):
            out.add(f"report {report}")
        return
    # A signed difference: the operand order of the wording fixes the sides.
    if unit not in ("rows", "units", "cents"):
        return
    left = [x for x in rs if x.start < cut]
    right = [x for x in rs if x.start > cut]
    if not left or not right:
        return
    later = right[1:]
    for roles in product(("right", "both"), repeat=len(later)):
        side = [_cond(right[0])] + [_cond(x) for x, role in zip(later, roles, strict=True) if role == "right"]
        shared = [_cond(x) for x, role in zip(later, roles, strict=True) if role == "both"] + bounds
        a = _measure(unit, conj([*map(_cond, left), *shared]))
        b = _measure(unit, conj([*side, *shared]))
        out.add(f"report {a}-{b}")


def _grains(g: Grounded) -> list[tuple[str, ...]]:
    t, free = g.tokens, g.free
    entity = "@entity" in t
    day = g.daily or any(
        free[k] and t[k] in GROUPING and k + 1 < len(t) and t[k + 1] in DAY_WORDS for k in range(len(t))
    )
    area = any(free[k] and t[k] == "@area" for k in range(len(t)))
    out: list[tuple[str, ...]] = []
    if entity:
        out.append(("entity",))
    if day:
        out.append(("day",))
    if area:
        out.append(("area",))
    if entity and g.daily:
        out.append(("entity", "day"))
    return out


def _run_roles(x: Run, group: tuple[str, ...], related: bool) -> list[tuple[str, str]]:
    """(role, text) choices of one free run inside a grouped calculation."""
    if x.kind == "region":
        if group == ("entity",) and related:
            return [("test", ("not " if x.negated else "") + x.text())] if len(x.values) == 1 else []
        return [("keep", _cond(x))]
    if x.only:
        return [("test", f"all({x.text()})")]
    if x.negated:
        return [("keep", _cond(x)), ("focus", _cond(x)), ("test", f"none({x.text()})")]
    out = [("keep", x.text()), ("focus", x.text()), ("test", f"any({x.text()})")]
    if x.joiner == "and":
        out.append(("test", " and ".join(f"any({p})" for p in x.each())))
    return out


def _bound_roles(g: Grounded, n: int, attached: list[Run], group: tuple[str, ...]) -> list[tuple[str, str]]:
    b = g.bounds[n - 1]
    x = conj([_cond(r) for r in attached])
    inner = "," + x if x else ""
    key = f"n{n}"
    if b.unit == "rows":
        return [("test", f"{key}(rows({x}))" if x else f"{key}(rows)")]
    if b.unit in ("days", "areas", "entities"):
        field = _FIELD[b.unit]
        return [] if field in group else [("test", f"{key}(distinct({field}{inner}))")]
    if b.unit == "budget":
        return [("test", f"{key}(budget)")] if group == ("entity",) else []
    row = conj([x or "", f"{key}({b.unit})"]) or ""
    rows = [("test", f"any({row})"), ("keep", row), ("focus", row)]
    # "100 cents each" bounds every single row, never a group total.
    return rows if b.each else [("test", f"{key}(sum({b.unit}{inner}))"), *rows]


def _grouped(g: Grounded, unit: str, rs: list[Run], out: _Out) -> None:
    attached = _attached(g, rs)
    claimed = {id(x) for xs in attached.values() for x in xs}
    free = [x for x in rs if id(x) not in claimed]
    if len(free) + len(g.bounds) > MAX_UNITS:
        return
    for group in _grains(g):
        choices = [_run_roles(x, group, g.related) for x in free]
        choices += [_bound_roles(g, n, attached[n], group) for n in range(1, len(g.bounds) + 1)]
        if any(not c for c in choices):
            continue
        for combo in product(*choices):
            keeps = [text for role, text in combo if role == "keep"]
            focus = conj([text for role, text in combo if role == "focus"])
            tests = [text for role, text in combo if role == "test"]
            for report in _reports(g, unit, focus, group):
                stages = [f"keep {conj(keeps)}"] if keeps else []
                stages.append("group " + "+".join(group))
                if tests:
                    stages.append("qualify " + " and ".join(tests))
                stages.append("report " + report)
                out.add("; ".join(stages))


def _picks(g: Grounded) -> list[int]:
    t = list(g.tokens)
    return [k for k in range(len(t)) if g.free[k] and t[k] in FIRST | LAST and not stage_path._calendar(t, k)]


def _temporal_cues(g: Grounded) -> list[int]:
    return [k for k in range(len(g.tokens)) if g.free[k] and g.tokens[k] in LATER | EARLIER]


def _ranked(g: Grounded, unit: str, rs: list[Run], out: _Out) -> None:
    picks = _picks(g)
    if len(picks) != 1 or _temporal_cues(g) or any(b.unit not in ("units", "cents") for b in g.bounds):
        return
    t = list(g.tokens)
    k = picks[0]
    which = "first" if t[k] in FIRST else "last"
    end = k + 1
    while end < len(t) and t[end] not in PUNCT:
        end += 1
    day = k + 1 < len(t) and t[k + 1] in DAY_WORDS
    noun = k + 1 if day else next((j for j in range(k + 1, end) if t[j] == "@event"), -1)
    if noun < 0 or any(x.only for x in rs):
        return
    before = [x for x in rs if x.start < k]
    inside = [x for x in rs if k < x.start < noun]
    after = [x for x in rs if x.start > noun]
    bounds = [f"n{n}({b.unit})" for n, b in enumerate(g.bounds, 1)]
    overall = not stage_path._owned(t, k)
    m = _measure(unit, None)
    if not m:
        return
    for roles in product(("pre", "post"), repeat=len(after) + len(bounds)):
        movable = [*map(_cond, after), *bounds]
        pre = conj([*map(_cond, inside), *(c for c, r in zip(movable, roles, strict=True) if r == "pre")])
        post = conj([c for c, r in zip(movable, roles, strict=True) if r == "post"])
        stages = [f"keep {conj([*map(_cond, before)])}"] if before else []
        stages.append(" ".join(["rank", which] + (["overall"] if overall else []) + ([pre] if pre else [])))
        if post:
            stages.append(f"keep {post}")
        stages.append("report " + m)
        out.add("; ".join(stages))


def _anchored(g: Grounded, unit: str, rs: list[Run], out: _Out) -> None:
    t = list(g.tokens)
    cues = _temporal_cues(g)
    if len(cues) != 1 or any(g.free[k] and t[k] in UNCLEAR_TIME for k in range(len(t))):
        return
    if any(b.unit not in ("units", "cents") for b in g.bounds):
        return
    c = cues[0]
    end = c + 1
    while end < len(t) and t[end] not in PUNCT:
        end += 1
    picks = [j for j in range(c + 1, end) if g.free[j] and t[j] in FIRST | LAST]
    if not picks:
        return
    stop = next((j for j in range(picks[0] + 1, end) if t[j] == "@event"), -1)
    if stop < 0:
        return
    anchor = [x for x in rs if c < x.start < stop]
    outer = [x for x in rs if not c < x.start < end]
    if len(anchor) + len(outer) != len(rs) or any(x.only for x in rs):
        return
    inclusive = t[max(0, c - 2) : c] == ["on", "or"]
    op = (">" if t[c] in LATER else "<") + ("=" if inclusive else "")
    which = "first" if t[picks[0]] in FIRST else "last"
    # A number written in the anchor phrase bounds the anchor rows, any other the counted rows.
    numbers = list(enumerate(g.bounds, 1))
    inside = [f"n{n}({b.unit})" for n, b in numbers if c < b.start < end]
    beside = [f"n{n}({b.unit})" for n, b in numbers if not c < b.start < end]
    day = f"day{op}{which}({conj([*map(_cond, anchor), *inside]) or ''})"
    rows = conj([*map(_cond, outer), *beside])
    test = conj([rows or "", day]) or day
    m = _measure(unit, test)
    if m and unit != "entities":
        out.add(f"report {m}")
    if unit == "entities" and "@entity" in t:
        out.add(f"group entity; qualify any({test}); report groups")
    elif unit == "entities":
        out.add(f"report {m}")


def _compared(g: Grounded, unit: str, rs: list[Run], out: _Out) -> None:
    try:
        found = _structures(g)
    except _ERRORS:
        return
    if len(found) != 1 or g.bounds or "@entity" not in g.tokens:
        return
    lo, m, stop, end, direction = found[0]
    t = list(g.tokens)
    side = _side_unit(t[lo + 1 : m]) or _side_unit(t[m + 1 : stop])
    left = [x for x in rs if lo < x.start < m]
    kinds = {x.kind for x in left}
    # "more A at X than B at Y": B's own modifier of a kind A also has stays with B.
    right = [x for x in rs if m < x.start < stop or (stop <= x.start < end and x.kind in kinds)]
    shared = [x for x in rs if x not in left and x not in right]
    if not side or any(x.only for x in rs):
        return
    a = _measure(side, conj([*map(_cond, left)]))
    b = _measure(side, conj([*map(_cond, right)]))
    if not a or not b:
        return
    op = ">" if direction == "gt" else "<"
    for report in _reports(g, unit, None, ("entity",)):
        stages = [f"keep {conj([*map(_cond, shared)])}"] if shared else []
        stages += ["group entity", f"qualify {a}{op}{b}", f"report {report}"]
        out.add("; ".join(stages))


def candidates(g: Grounded) -> list[str]:
    """Every candidate program text, in a fixed order. Raises _TooMany above the bound."""
    unit = head(g)
    rs = runs(g)
    out = _Out()
    for shape in (_flat, _grouped, _ranked, _anchored, _compared):
        shape(g, unit, rs, out)
    return out.texts


def build(question: str, r: Release, g: Grounded) -> list[dict] | None:
    """The admitted calculations to offer, 1 to MAX_SHOWN distinct plans, or None."""
    try:
        texts = candidates(g)
    except _ERRORS:
        return None
    passing = []
    for text in texts:
        try:
            precheck(g, text)
        except Rejected:
            continue
        passing.append(text)
        if len(passing) > MAX_CHECKED:
            return None
    found: dict[str, dict] = {}
    for text in passing:
        try:
            selected = verify(question, r, g, text)
        except Rejected:
            continue
        found.setdefault(compact(selected["typed"]), selected)
    if not 1 <= len(found) <= MAX_SHOWN:
        return None
    return list(found.values())


def audit(question: str, r: Release, g: Grounded) -> dict:
    """Every candidate with the verdict of its checks. Deterministic; no model, no data."""
    try:
        texts = candidates(g)
    except _TooMany:
        return dict(bounded=False, candidates=[])
    except _ERRORS:
        return dict(bounded=True, candidates=[])
    items = []
    for text in texts:
        try:
            precheck(g, text)
            verdict = "checked"
        except Rejected as exc:
            verdict = "rejected at " + exc.stage
        items.append(dict(program=text, verdict=verdict))
    return dict(bounded=True, candidates=items)
