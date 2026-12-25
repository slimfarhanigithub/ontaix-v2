"""General semantic obligations of the wording, checked on every plan the span path lets through.

They apply to inherited options (stage reviews, compose reviews, built
synthesis options, a checked frame plan, an admitted written program) exactly as
to span options. Each obligation reads the original question's linked tokens
and the exact typed plan; none reads a stored question or a sample. A plan
that breaks one is never offered or admitted. Each obligation is named:

- wording        the stage path's obligations (stage_path._violates)
- contradiction  a row condition no row can meet: one field equal to two
                 different values, or integer bounds that leave no value
                 ("cents < 0 and cents > 100"), in one conjunction, in
                 successive row filters before a regrouping, or between those
                 filters and a conditional aggregate (count_if, if) computed
                 on the rows they keep, which would be forced to zero
- comparison     the wording compares two measures ("more A than B", "the
                 count of A exceeded the count of B", "outnumbered", "exceeded
                 the authorised amount"), with no number after the cue, but the
                 plan compares no two measures: a co-occurrence or a filter
                 is not a comparison
- difference     "how many/much more|fewer|less A than B" asks for a
                 difference, but the plan subtracts no two measures
- universal days a condition on every calendar day ("at least twice every day",
                 "two checks each day", "per day"): refused on every plan
                 (`unsupported:universal-days`); no plan proves a whole day domain
- separate grain a qualified peak reported per another unit than the entity
                 ("recorded by a network"): refused on every plan
- restatement    a restatement that contradicts the reading ("excluding refunds"
                 on a signed total, "in dollars" on a field in cents, an exclusive
                 endpoint or other bounds than the window's): refused on every
                 plan (`unsupported:restatement`, span_restate)
- daily          the wording qualifies entities on one calendar day ("on the
                 same day", "on any one day") but the plan does
                 not group by entity and day together, groups by day without
                 entity (counting across all entities on a day), or, when
                 entities are counted, does not report distinct entities
- order          the wording orders events in time (after, before, following,
                 since, until, ...) but the plan compares no event day with a
                 computed day: the ordering would be dropped
- parent-once    a parent amount is summed over child rows instead of once per
                 parent (only a parent-grain plan sums it)
- unreadable     the question or plan cannot be read

Every obligation can only refuse. Where a predicate or grouping is
incomplete, the plan is refused rather than repaired.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_invariants, span_normal, span_reader, span_restate, span_scope, stage_path
from trial.compose_mentions import _daily
from trial.relation_path import _ERRORS
from trial.span_canon import _COMPARATIVE
from trial.stage_ground import DAY_WORDS, PUNCT
from trial.synth_check import OUTNUMBER
from trial.synth_ground import BELOW, EARLIER, EXCEEDS, LATER
from trial.synth_ground import FIRST as FIRST_WORDS
from trial.synth_ground import LAST as LAST_WORDS

_NUMBER = re.compile(r"[+-]?[0-9]+")
_VALUE = re.compile(r"@(?:[sar][0-9]+|d[0-9]+|flag)")
_CMP = frozenset({"gt", "lt", "ge", "le"})
# Words that order events in time; such wording needs a day compared with a computed anchor day.
# A sequence of two conditions ("at least 2 X and then a Y"): no released form states it here.
_SEQUENCE = frozenset({"then", "afterwards", "afterward", "subsequently"})
_ORDER = (
    frozenset("after before later earlier following subsequent prior preceding since until".split())
    | _SEQUENCE
)
_BOUNDED = frozenset({"gt", "lt", "ge", "le", "eq"})
_FLIP = {"gt": "lt", "lt": "gt", "ge": "le", "le": "ge", "eq": "eq"}
# Words before a day noun that make it one calendar day per group: "same day", "each day".
_ONE_DAY = frozenset({"same", "single", "one", "1", "any", "each", "per", "every", "given"})
# "a day with ...", "a day on which ...": an article and a clause that qualifies that day.
_ARTICLE = frozenset({"a", "an", "some"})
_QUALIFIES = frozenset({"with", "on", "in", "where", "when", "during", "that", "which", "having"})
# After a day word, a temporal relation: the day is a date anchor or a delay, not a group.
_DELAY = frozenset(
    "after before later earlier since until of apart following prior preceding ago from".split()
)


def _walk(node: object):
    yield node
    if isinstance(node, dict):
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _tag(node: object) -> str | None:
    """The operator of one plan node: its first element when that is a string, else None."""
    if isinstance(node, list) and node and isinstance(node[0], str):
        return node[0]
    return None


def _steps(plan: dict) -> list:
    """Every step of a plan. A step that is not a list headed by a string raises (fail closed)."""
    out = []
    for key in ("before", "steps"):
        steps = plan.get(key, [])
        if not isinstance(steps, list):
            raise ValueError("Malformed plan steps")
        for s in steps:
            if _tag(s) is None:
                raise ValueError("Malformed plan step")
            out.append(s)
    return out


def _keys(step: list) -> set[str]:
    """The grouping keys of a group or window step; a key that is not a field name raises."""
    if len(step) < 2 or not isinstance(step[1], list) or not all(isinstance(k, str) for k in step[1]):
        raise ValueError("Malformed grouping keys")
    return set(step[1])


def _outputs(plan: dict) -> set[str]:
    """Every computed measure name: rollups, group and window outputs, derived values."""
    rollup = plan.get("rollup", {}) or {}
    if not isinstance(rollup, dict):
        raise ValueError("Malformed rollup")
    out = {k for k in rollup if isinstance(k, str)}
    for s in _steps(plan):
        if _tag(s) in ("group", "window", "derive") and isinstance(s[-1], dict):
            out |= {k for k in s[-1] if isinstance(k, str)}
    return out


def _conjuncts(node: object) -> list:
    if _tag(node) == "and" and isinstance(node, list):
        return [x for y in node[1:] for x in _conjuncts(y)]
    return [node]


def _bounds(items: list) -> bool:
    """Whether integer bounds on one field leave no value: "cents < 0 and cents > 100".

    Every compared field (cents, units, days, budget, a computed count) holds
    integers, so "> n" is ">= n + 1" and "< n" is "<= n - 1". Only bounds against
    an integer literal are read; "!=" and comparisons of two fields never conflict.
    """
    low: dict[str, int] = {}
    high: dict[str, int] = {}
    for x in items:
        tag = _tag(x)
        if not (isinstance(x, list) and len(x) == 3 and isinstance(x[1], str) and type(x[2]) is int):
            continue
        field, value = x[1], x[2]
        if tag in ("gt", "ge", "eq"):
            low[field] = max(low.get(field, value), value + (1 if tag == "gt" else 0))
        if tag in ("lt", "le", "eq"):
            high[field] = min(high.get(field, value), value - (1 if tag == "lt" else 0))
        if field in low and field in high and low[field] > high[field]:
            return True
    return False


def _conflict(items: list) -> bool:
    """Whether one conjunction of row conditions can match no row."""
    seen: dict[str, str] = {}
    for x in items:
        if isinstance(x, list) and len(x) == 3 and _tag(x) == "eq" and isinstance(x[1], str):
            if isinstance(x[2], str) or type(x[2]) is int:
                continue  # two columns or measures; integers are read as bounds below
            value = json.dumps(x[2], sort_keys=True)
            if seen.setdefault(x[1], value) != value:
                return True
    return _bounds(items)


def _predicates(outputs: dict) -> list:
    """The row predicates of conditional aggregates: count_if(P), if(P, x, y)."""
    out = []
    for spec in outputs.values():
        for n in _walk(spec):
            if _tag(n) in ("count_if", "if") and isinstance(n, list) and len(n) > 1:
                out.append(n[1])
    return out


def _aggregated(kept: list, outputs: object) -> bool:
    """Whether a conditional aggregate can count no row that the row filters before it keep."""
    if not isinstance(outputs, dict):
        return False
    return any(_conflict([*kept, *_conjuncts(p)]) for p in _predicates(outputs))


def contradicts(plan: dict) -> bool:
    """Whether some row condition can match no row.

    Read in one conjunction, in successive row filters before a regrouping,
    and between those filters and each conditional aggregate computed on the
    rows they keep (a group, a window, or a parent rollup). A filter after a
    window is not applied to that window's aggregates. A group starts new rows.
    """
    for node in _walk(plan):
        if _tag(node) == "and" and _conflict(_conjuncts(node)):
            return True
    _steps(plan)  # malformed steps raise before they are read
    for key in ("before", "steps"):
        kept: list = []
        for s in plan.get(key, []):
            tag = _tag(s)
            if tag == "filter" and len(s) > 1:
                kept += _conjuncts(s[1])
                if _conflict(kept):
                    return True
            elif tag in ("group", "window"):
                if _aggregated(kept, s[-1]):
                    return True
                if tag == "group":
                    kept = []
        if key == "before" and _aggregated(kept, plan.get("rollup")):
            # Parent rollups are computed on the detail rows the "before" filters keep.
            return True
    return False


def _measured(plan: dict) -> tuple[bool, bool]:
    """(compares two measures, subtracts two measures)."""
    names = _outputs(plan) | {"budget"}

    def both(n: list) -> bool:
        return isinstance(n[1], str) and isinstance(n[2], str) and n[1] != n[2] and {n[1], n[2]} <= names

    # Only a node headed by a string is an operator; a step list or key list never is.
    nodes = [n for n in _walk(plan) if isinstance(n, list) and len(n) == 3 and _tag(n) is not None]
    return (
        any(_tag(n) in _CMP and both(n) for n in nodes),
        any(_tag(n) == "sub" and both(n) for n in nodes),
    )


def compared(tokens: Sequence[str]) -> bool:
    """Whether the wording compares two measures: a comparison cue with no number after it."""
    t = [str(w) for w in tokens]
    for k, w in enumerate(t):
        if any(_NUMBER.fullmatch(x) for x in t[k + 1 : k + 3]):
            continue
        # "later than" / "earlier than" order events in time; the order obligation reads them.
        if w == "than" and not (k and t[k - 1] in ("other", "rather", "later", "earlier", "sooner")):
            return True
        if w in EXCEEDS | BELOW | OUTNUMBER:
            return True
    return False


def _anchor(t: list[str], k: int) -> bool:
    """A day word used as a date anchor or a delay: "a day after", "the day of", "one day before",
    and the inclusive forms "3 days on or after", "1 day on or before"."""
    if k + 1 < len(t) and t[k + 1] in _DELAY:
        return True
    return t[k + 1 : k + 3] == ["on", "or"] and k + 3 < len(t) and t[k + 3] in _DELAY


def _distance_unit(t: list[str], k: int) -> bool:
    """A day word that is the unit of a distance to a temporal cue later in its clause: the
    "1 day" of "at least 1 day but at most 3 days after X", never a calendar-day group."""
    j = k - 1
    if j >= 1 and t[j] == "calendar":
        j -= 1
    if j < 0 or _count(t[j]) is None or t[j] in ("a", "an"):
        return False
    for m in range(k + 1, min(len(t), k + 9)):
        if t[m] in PUNCT:
            return False
        if t[m] in _DELAY and t[m] not in ("of", "from"):
            return True
    return False


def daily(tokens: Sequence[str]) -> bool:
    """Whether the wording asks for one calendar day per group. Any doubt reads as yes.

    One day per group: "on the same day", "on any one day", "per day", and a
    day introduced by an article that the clause then qualifies ("had a day
    with more than 2 ...", "a day on which ..."). A day word followed by a
    temporal relation ("a day after the first check", "the day of") anchors a
    date or a delay and is not a grouping.
    """
    t = [str(w) for w in tokens]
    days = [k for k, w in enumerate(t) if w in DAY_WORDS and k > 0]
    for k in days:
        if _anchor(t, k) or _distance_unit(t, k):
            continue
        before = t[k - 2] if t[k - 1] == "calendar" and k > 1 else t[k - 1]
        if before in _ONE_DAY:
            return True
        if before in _ARTICLE and k + 1 < len(t) and t[k + 1] in _QUALIFIES:
            return True
    if days and all(_anchor(t, k) for k in days):
        return False
    try:
        return bool(_daily(list(t), [False] * len(t)))
    except _ERRORS:
        return True


def asks_entities(tokens: Sequence[str]) -> bool:
    """Whether the first head cue counts entities: the one shared reading of every obligation
    (span_invariants.counts_entities), bare "Count stations ..." included."""
    return span_invariants.counts_entities(tokens)


def _daily_broken(t: list[str], plan: dict) -> bool:
    if "@entity" not in t or not daily(t):
        return False
    keyed = [_keys(s) for s in _steps(plan) if _tag(s) in ("group", "window")]
    if not any({"entity", "day"} <= k for k in keyed):
        return True
    if any("day" in k and "entity" not in k for k in keyed):
        return True
    return asks_entities(t) and plan.get("result") != ["distinct", "entity"]


def ordered(tokens: Sequence[str]) -> bool:
    """Whether the wording orders events in time: after, before, following, since, until, ..."""
    return any(str(w) in _ORDER for w in tokens)


# (earlier point, later point, low, high): integer bounds on later minus earlier, in days.
Relation = tuple[str, str, int | None, int | None]


def _point_kinds(plan: dict) -> dict[str, str]:
    """The provenance of every date point: an event day, a parent opening day, or a computed one.

    "day" is the event's own day and "opened" its parent's opening day. A computed output is a
    "first" or "last" anchor when it is the min or max of event days (possibly of matching rows
    only), and a "cohort" point when it is the min or max of parent opening days. No other output
    is a date point.
    """
    kinds = {"day": "event", "opened": "opened"}

    def kind(spec: object) -> str | None:
        tag = _tag(spec)
        if tag not in ("min", "max") or not isinstance(spec, list) or len(spec) < 2:
            return None
        x = spec[1]
        base = x[2] if isinstance(x, list) and _tag(x) == "if" and len(x) >= 3 else x
        if base == "day":
            return "first" if tag == "min" else "last"
        if base == "opened":
            return "cohort"
        return None

    outputs: list[dict] = []
    rollup = plan.get("rollup")
    if isinstance(rollup, dict):
        outputs.append(rollup)
    for s in _steps(plan):
        if _tag(s) in ("group", "window") and isinstance(s[-1], dict):
            outputs.append(s[-1])
    for found in outputs:
        for name, spec in found.items():
            k = kind(spec)
            if isinstance(name, str) and k is not None:
                kinds[name] = k
    return kinds


def _atom(n: object, kinds: dict[str, str]) -> Relation | None:
    """One comparison between two date points, as integer bounds on later minus earlier.

    ["days", start, end] is end minus start in days (the compiler's reading), compared with an
    integer; two points compared directly ("day > v0", "day >= opened") bound their difference by
    zero. Anything else (counts, amounts, calendar months) is not a date relation.
    """
    if not (isinstance(n, list) and len(n) == 3 and _tag(n) in _BOUNDED):
        return None
    op, x, y = n
    if _tag(x) == "days" and isinstance(x, list) and len(x) == 3 and type(y) is int:
        a, b, value = x[1], x[2], y
    elif _tag(y) == "days" and isinstance(y, list) and len(y) == 3 and type(x) is int:
        a, b, value, op = y[1], y[2], x, _FLIP[op]
    elif isinstance(x, str) and isinstance(y, str):
        a, b, value = y, x, 0  # x op y is x - y op 0
    else:
        return None
    if not (isinstance(a, str) and isinstance(b, str) and a in kinds and b in kinds):
        return None
    low = value + (1 if op == "gt" else 0) if op in ("gt", "ge", "eq") else None
    high = value - (1 if op == "lt" else 0) if op in ("lt", "le", "eq") else None
    return a, b, low, high


def _canonical(rel: Relation) -> Relation:
    """One orientation per pair of points, so bounds written either way combine."""
    a, b, low, high = rel
    if a <= b:
        return rel
    return b, a, (None if high is None else -high), (None if low is None else -low)


def _combine(atoms: list[Relation]) -> list[Relation]:
    """The bounds of one conjunction, intersected per pair of points only."""
    pairs: dict[tuple[str, str], tuple[int | None, int | None]] = {}
    for atom in map(_canonical, atoms):
        a, b, low, high = atom
        old_low, old_high = pairs.get((a, b), (None, None))
        lows = [x for x in (old_low, low) if x is not None]
        highs = [x for x in (old_high, high) if x is not None]
        pairs[(a, b)] = (max(lows) if lows else None, min(highs) if highs else None)
    return [(a, b, low, high) for (a, b), (low, high) in pairs.items()]


def relations(plan: dict) -> list[Relation]:
    """Every distinct date relation of a plan that involves an event day or an event-day anchor.

    Bounds combine only inside one conjunction: one "and", one conditional aggregate's
    predicate, or the successive row filters of one step list before a regrouping. Bounds of
    unrelated predicates never combine. A relation only between parent opening days (a cohort
    window) is not an event relation and is left to its own wording.
    """
    kinds = _point_kinds(plan)
    filtered: set[int] = set()
    scopes: list[list] = []
    for key in ("before", "steps"):
        kept: list = []
        for s in plan.get(key, []):
            tag = _tag(s)
            if tag == "filter" and len(s) > 1:
                filtered |= {id(n) for n in _walk(s[1])}
                kept += _conjuncts(s[1])
            elif tag == "group":
                scopes.append(kept)
                kept = []
        scopes.append(kept)
    for n in _walk(plan):
        if id(n) in filtered:
            continue
        if _tag(n) == "and":
            scopes.append(_conjuncts(n))
        elif _tag(n) in ("count_if", "if") and isinstance(n, list) and len(n) > 1 and _tag(n[1]) != "and":
            scopes.append([n[1]])
    out: list[Relation] = []
    for scope in scopes:
        atoms = [a for a in (_atom(x, kinds) for x in scope) if a is not None]
        for rel in _combine(atoms):
            if rel in out:
                continue
            sides = {kinds[rel[0]], kinds[rel[1]]}
            if sides & {"event", "first", "last"}:
                out.append(rel)
    return out


@dataclass(frozen=True)
class Cue:
    """What one temporal cue of the wording requires of a date relation."""

    direction: int  # +1 after, -1 before
    form: str  # plain, unclear, range, at-least, vague
    inclusive: bool = False
    low: int | None = None  # range / at-least: days in the cue's direction
    high: int | None = None
    loose: bool = False  # "within N": the lower end may be 0 or 1
    anchor: str = ""  # first, last, opened, or "" when the wording does not say
    target: str = ""  # first or last when the wording names an extreme of the target before the cue


_VAGUE = frozenset({"about", "around", "approximately", "roughly", "nearly", "almost", "some"})
_OPENING = frozenset({"@opened", "opening", "opened", "open"})
_ADJACENT = frozenset({"the", "next", "previous", "following", "preceding"})


def _count(w: str) -> int | None:
    if w in ("a", "an", "one"):
        return 1
    return abs(int(w)) if _NUMBER.fullmatch(w) else None


def _offset(t: list[str], k: int) -> tuple[str, int | None, int | None, bool] | None:
    """A day offset or interval written right before the cue, as (form, low, high, loose).

    The same readings as the earlier relation route: "the (next|previous) day (immediately)
    after|before" is exactly 1; a bare or "exactly" N days is exactly N; "within", "at most", "no
    more than", "in the (first) N days" are 1..N; "less|fewer than N days" is 1..N-1; "between M
    and N", "from M to|through N", "M to N", "at least M but|and at most N" are M..N inclusive;
    "at least N" and "N or more" are N and up, "more than N" N+1 and up; "about N" is vague.

    Only a day word directly before the cue starts an offset. A count of events before the cue
    ("at least 2 Leak checks after") is never one.
    """
    j = k - 1
    # "immediately", and an endpoint modifier written between the range and its cue ("between 2
    # and 4 days inclusive after"), restate the range and are skipped.
    while j >= 0 and t[j] in ("immediately", "inclusive", "inclusively"):
        j -= 1
    if j < 0 or t[j] not in DAY_WORDS:
        return None
    singular = t[j] in ("day", "date")
    j -= 1
    if j >= 0 and t[j] == "calendar":
        j -= 1
    if j < 0:
        return None
    w = t[j]
    if singular and w in _ADJACENT:
        return ("range", 1, 1, False)  # the adjacent calendar day
    if w == "more" and j >= 2 and t[j - 1] == "or" and _count(t[j - 2]) is not None:
        return ("at-least", _count(t[j - 2]), None, False)
    n = _count(w)
    if n is None:
        return None  # "on days after X": the event's own day restated, no offset
    p = j - 1
    if p >= 1 and t[p] in ("and", "through", "to") and _count(t[p - 1]) is not None:
        m = _count(t[p - 1])
        lead = t[p - 2] if p >= 2 else ""
        if m is None or m > n or (t[p] == "and" and lead != "between") or lead in _VAGUE:
            return ("vague", None, None, False)
        return ("range", m, n, False)
    last2, last3 = t[max(0, p - 1) : p + 1], t[max(0, p - 2) : p + 1]
    last = t[p] if p >= 0 else ""
    if last in _VAGUE:
        return ("vague", None, None, False)
    if last2 == ["at", "most"] or last3 == ["no", "more", "than"]:
        # "at least M [days] but|and at most|no more than N days": both written endpoints.
        q = p - (2 if last2 == ["at", "most"] else 3)
        if q >= 0 and t[q] in ("but", "and"):
            q -= 1
            if q >= 0 and t[q] in DAY_WORDS:
                q -= 1
            m = _count(t[q]) if q >= 2 and t[q - 2 : q] == ["at", "least"] else None
            if m is not None and m <= n:
                return ("range", m, n, False)
        return ("range", 1, n, True)
    if last == "within":
        return ("range", 1, n, True)
    if last2 in (["less", "than"], ["fewer", "than"]):
        return ("range", 1, n - 1, True) if n >= 2 else ("vague", None, None, False)
    if last2 == ["at", "least"]:
        return ("at-least", n, None, False)
    if last2 == ["more", "than"]:
        return ("at-least", n + 1, None, False)
    if last3[-2:] == ["the", "first"] and p >= 2 and t[p - 2] in ("in", "within", "during"):
        return ("range", 1, n, True)
    if last == "the" and p >= 1 and t[p - 1] in ("in", "within", "during"):
        return ("range", 1, n, True)
    # "exactly 2 days after", or a bare "2 days after": one exact day.
    return ("range", n, n, False)


def cues(tokens: Sequence[str]) -> list[Cue]:
    """Every temporal cue of the wording with its direction, strictness, offset and anchor.

    "then" between two conditions orders them in time; no released form here states such a
    sequence, so it is a cue that no relation fits and every plan for it is refused.
    """
    t = [str(w) for w in tokens]
    out: list[Cue] = []
    for k, w in enumerate(t):
        if w in _SEQUENCE:
            out.append(Cue(1, "vague"))
            continue
        if w not in LATER and w not in EARLIER and w not in ("since", "until"):
            continue
        direction = 1 if w in LATER or w == "since" else -1
        inclusive = t[max(0, k - 2) : k] == ["on", "or"]
        form = "unclear" if w in ("since", "until") else "plain"
        if w in ("later", "earlier") and t[k + 1 : k + 2] == ["than"] and k > 0 and t[k - 1] in ("no", "not"):
            # "no later than X" is on or before X; "no earlier than X" is on or after X.
            direction, inclusive = -direction, True
        # The distance of an inclusive cue is written before its "on or": "within 3 days on or
        # after X" is read exactly as "within 3 days after X", with the inclusive lower end.
        onor = t[max(0, k - 2) : k] == ["on", "or"]
        found = _offset(t, k - 2 if onor else k)
        low = high = None
        loose = False
        if found is not None:
            form, low, high, loose = found
        anchor = ""
        for j in range(k + 1, len(t)):
            if t[j] in PUNCT:
                break
            if t[j] in FIRST_WORDS:
                anchor = "first"
            elif t[j] in LAST_WORDS:
                anchor = "last"
            elif t[j] in _OPENING:
                anchor = "opened"
            if anchor:
                break
        # "their latest Completed operation was after ...": the target's own extreme, written in
        # the clause before the cue.
        target = ""
        for j in range(k - 1, -1, -1):
            if t[j] in PUNCT:
                break
            if t[j] in FIRST_WORDS:
                target = "first"
                break
            if t[j] in LAST_WORDS:
                target = "last"
                break
        out.append(Cue(direction, form, inclusive, low, high, loose, anchor, target))
    return out


def _required(cue: Cue, low: int | None, high: int | None) -> bool:
    """Whether bounds on d (event minus reference, in days) state exactly what the cue says.

    after: plain d >= 1, on or after d >= 0, a range M..N exactly M <= d <= N (the adjacent day
    is 1..1; "within N" may also start at 0), at least N d >= N; before mirrors each.
    "since"/"until" allow either strictness. A vague offset or a sequence states nothing exact.
    """
    if cue.direction < 0:
        low, high = (None if high is None else -high), (None if low is None else -low)
    if cue.form == "plain":
        return high is None and low == (0 if cue.inclusive else 1)
    if cue.form == "unclear":
        return high is None and low in (0, 1)
    if cue.form == "range":
        return high == cue.high and (low == cue.low or (cue.loose and low in (0, 1)))
    if cue.form == "at-least":
        return high is None and low == cue.low
    return False


def _fits(rel: Relation, cue: Cue, kinds: dict[str, str]) -> bool:
    """Whether one relation is the cue's: its reference is the cue's anchor, its bounds the cue's."""
    a, b, low, high = rel
    ka, kb = kinds.get(a, ""), kinds.get(b, "")
    if cue.anchor:
        if kb == cue.anchor and ka != cue.anchor:
            a, b, low, high = b, a, (None if high is None else -high), (None if low is None else -low)
            ka, kb = kb, ka
        if ka != cue.anchor:
            return False
    elif ka == "event" and kb != "event":
        # No anchor written: the reference is the computed or parent day, the event day is later.
        a, b, low, high = b, a, (None if high is None else -high), (None if low is None else -low)
        ka, kb = kb, ka
    if kb in ("first", "last") and ka != kb:
        # The target is not each row's own day but an extreme of the target's rows. It states the
        # cue only where the extreme is exact for existence: with no upper end in the cue's
        # direction the latest day (after) or the earliest day (before) has a matching row exactly
        # when some row does. A bounded window is never exact for either extreme (+2 and +7 defeat
        # the latest for "within 4 days after"; 0 and +2 defeat the earliest). An extreme the
        # wording names for the target ("their latest X was ...") is that extreme, and only it.
        if cue.target:
            if kb != cue.target:
                return False
        else:
            if cue.form not in ("plain", "at-least", "unclear"):
                return False
            if kb != ("last" if cue.direction > 0 else "first"):
                return False
    return _required(cue, low, high)


def _order_broken(t: list[str], plan: dict) -> bool:
    """Whether the plan's date relations are not exactly those the wording's cues state.

    Every cue needs one relation that fits it; every relation must fit a cue; and there may be no
    more distinct relations than cues (two different relations for one cue are ambiguous).
    """
    wanted = cues(t)
    if not wanted:
        return False
    kinds = _point_kinds(plan)
    found = relations(plan)
    if not found or len(found) > len(wanted):
        return True
    if not all(any(_fits(rel, cue, kinds) for cue in wanted) for rel in found):
        return True
    return not all(any(_fits(rel, cue, kinds) for rel in found) for cue in wanted)


_NEGATIONS = frozenset({"no", "without", "never", "none", "zero", "0", "not"})
_UNIVERSAL_Q = frozenset({"only", "exclusively", "solely"})
_QUANTIFIERS = frozenset({"a", "an", "any", "some", "each", "every", "one"})
# Auxiliaries and event verbs that may stand between a negation and the quantifier it negates.
_AUXILIARIES = frozenset(
    "had has have did do does was were is are be been being recorded logged saw received underwent "
    "registered made performed".split()
)
_AMOUNT_NOUNS = frozenset({"@cents", "@units", "@budget", "cents", "units"})
_AMOUNT_LEAD = frozenset(
    "costing cost costs costed of with totalling totaling totalled totaled worth amounting charged spent "
    "more than less fewer at least most over above below under exceeding is was were".split()
)
_OFFSET_WORDS = frozenset(
    "within exactly at least most no more than less fewer between from through to and the first in during "
    "about around approximately roughly nearly calendar immediately next previous following preceding".split()
)


def _offset_start(t: list[str], k: int) -> int:
    """Where a day offset or window written before cue k starts ("within 3 calendar days after")."""
    j = k - 1
    if t[max(0, k - 2) : k] == ["on", "or"]:
        return k - 2
    if j >= 0 and t[j] == "immediately":
        j -= 1
    if j < 0 or t[j] not in DAY_WORDS:
        return k
    j -= 1
    while j >= 0 and (t[j] in _OFFSET_WORDS or _count(t[j]) is not None):
        j -= 1
    while j + 1 < k and t[j + 1] in ("and", "to", "through"):
        j += 1  # never start inside a joiner
    start = j + 1
    if start > 0 and t[start - 1] == "on":
        start -= 1
    return start


def _amount_number(t: list[str], j: int) -> bool:
    """Whether the number at j bounds an amount ("costing more than 0 cents"), not a count of events."""
    k = j + 1
    while k < len(t) and _VALUE.fullmatch(t[k]):
        k += 1
    if k < len(t) and t[k] in _AMOUNT_NOUNS:
        return True
    i = j - 1
    while i >= 0 and t[i] in _AMOUNT_LEAD:
        i -= 1
    return i >= 0 and t[i] in _AMOUNT_NOUNS


def _admits_zero(t: list[str], j: int) -> bool:
    """Whether the event count at j admits zero: 0, at most N, no more than N, fewer than N, ..."""
    n = _count(t[j])
    if n == 0:
        return True
    before2, before3 = t[max(0, j - 2) : j], t[max(0, j - 3) : j]
    if before2 in (["at", "most"], ["fewer", "than"], ["less", "than"], ["up", "to"]):
        return True
    if before3 == ["no", "more", "than"] or t[j - 1 : j] in (["under"], ["below"]):
        return True
    return t[j + 1 : j + 3] in (["or", "fewer"], ["or", "less"])


def absence_over_order(tokens: Sequence[str]) -> bool:
    """Whether an absence, a universal or a zero-admitting count scopes a time-ordered relation.

    Read back from each temporal cue, after any day offset written before it, to the start of
    its clause or to the quantifier that opens its condition. Passive verbs ("were recorded"),
    alternatives ("Leak or Passed") and value conditions ("at Ridge") between the quantifier
    and the cue never end the condition. The condition is absent when:

    - a negation stands in it ("no", "without", "never", "zero", "none", "not" before a verb or
      quantifier), or a quantifier is negated across auxiliaries ("never had a", "did not have
      any");
    - a universal stands in it ("only");
    - its count admits zero ("at most 1", "fewer than 2", "0").

    A positive quantifier ("a", "at least 2") ends the scan without absence; a number that
    bounds an amount ("more than 0 cents") is not a count. "no later than" is a cue. Whether an
    entity with no anchor event at all qualifies is not written, so such wording is declined.
    """
    t = [str(w) for w in tokens]
    for k, w in enumerate(t):
        if w not in LATER and w not in EARLIER and w not in ("since", "until") and w not in _SEQUENCE:
            continue
        j = _offset_start(t, k) - 1
        if w in ("later", "earlier") and j >= 0 and t[j] in ("no", "not"):
            j -= 1  # "no later than": part of the cue
        while j >= 0 and t[j] not in PUNCT and t[j] != "@entity":
            x = t[j]
            nxt = t[j + 1] if j + 1 < len(t) else ""
            if _NUMBER.fullmatch(x) or x == "zero":
                if _amount_number(t, j):
                    j -= 1
                    continue
                if x == "zero" or _admits_zero(t, j):
                    return True
                break  # a positive count opens this condition
            if x in _UNIVERSAL_Q:
                return True
            if x in _NEGATIONS and x != "not":
                if nxt in ("more", "fewer", "less", "later", "earlier"):
                    j -= 1  # a comparator ("no more than") or a cue, not absence
                    continue
                return True
            if x == "not":
                if nxt in _AUXILIARIES or nxt in _QUANTIFIERS:
                    return True
                j -= 1  # "not at Ridge": a value negation inside the condition
                continue
            if x in _QUANTIFIERS:
                i = j - 1
                while i >= 0 and t[i] in _AUXILIARIES:
                    i -= 1
                if i >= 0 and t[i] in ("never", "not", "no", "without"):
                    return True
                break  # a positive quantifier opens this condition
            j -= 1
    return False


def _fans_out(plan: dict) -> bool:
    """Whether a parent amount is summed over child rows instead of once per parent."""
    if plan.get("grain") == "parent":
        return False
    for n in _walk(plan):
        if _tag(n) == "sum" and isinstance(n, list) and len(n) > 1:
            x = n[1]
            if x == "budget" or (isinstance(x, list) and _tag(x) == "if" and "budget" in x[2:]):
                return True
    return False


def scope_obligations(question: str, r: Release, typed: dict, t: list[str]) -> list[str]:
    """The scope and role obligations of one plan, from the one shared reading of the question.

    In order:
    1. a binding frame refusal refuses every plan (`unsupported:<reason>`);
    2. under a grouped frame with checked reference readings, the plan must be proven
       equivalent to one of them (each threshold with its aggregate, predicate, operator and
       value; the report with its predicate; grain and entity support);
    3. otherwise, for a question that qualifies a population (the frame raised, could not
       compose, or yields no reference), the plan must show every role obligation on its own
       normal form (span_reader.obligations): its grouping key, its report, and one condition
       per clause with that clause's own values and numbers. A per-entity grouping alone proves
       nothing, and neither does re-running a builder;
    4. a flat question keeps the frame's phase obligations or, without a frame, the weak rule.

    No specialist handler is exempt. Under daily wording step 3 proves every condition at entity
    and day grain and the report after that grouping; kept ties are a gap (no role is read for
    them), so a qualified question with ties is refused rather than passed unproven. The
    dedicated `daily` and `order` obligations still apply on top.
    """
    found = span_reader.reading(question, r)
    v = span_scope.verdict(question, r, found)
    refused = _scope_refusals(found, v, t)
    if refused:
        return refused
    basis = found.basis
    per_day = daily(t) or (basis is not None and basis.daily)
    # The question's own typed readings: the frame's for a grouped frame, the bounded parser's
    # for a qualified question the frame stops on. The same readings composition offers.
    read_by = (v.kind == "frame" and v.grouped) or (found.frame is None and found.qualified)
    proof = span_scope.proven(question, r, typed, found, per_day) if read_by else None
    if proof is True:
        return []
    if proof is False:
        return ["scope"]
    if found.qualified:
        # No typed reading can be stated in the program language (a parent's own day, a gap):
        # the role proof on the plan's own normal form. No specialist wording is exempt.
        return list(span_reader.obligations(found, typed, daily=per_day))
    if v.kind == "frame":
        return ["scope"] if span_scope.problems(v, typed) else []
    return ["scope"] if span_scope.unproven(t, typed) else []


def _scope_refusals(found: span_reader.Reading, v: span_scope.Verdict, t: list[str]) -> list[str]:
    """The plan-independent refusals of the shared reading: a binding frame refusal, a daily
    qualification with an all-events report, or a qualifying clause on another day set."""
    if v.kind == "unsupported":
        return ["unsupported:" + v.reason]
    basis = found.basis
    per_day = daily(t) or (basis is not None and basis.daily)
    if span_reader.two_grain(found, per_day):
        # A daily qualification with an all-events report: no released form states two grains.
        return ["unsupported:two-grain-report"]
    if span_reader.day_sets_differ(found, per_day):
        # A qualifying clause on another day set than the daily grouping's.
        return ["unsupported:day-sets"]
    return []


def _restated_refusal(question: str, r: Release) -> list[str]:
    """`unsupported:restatement` when a restatement contradicts the reading (span_restate): it is
    never dropped, and no plan of any wire states it."""
    try:
        refused = span_normal.lexical(question, r).refused
    except _ERRORS:
        return []
    return ["unsupported:restatement"] if span_restate.REFUSED in refused else []


def _lexical_tokens(question: str, r: Release, t: list[str]) -> list[str]:
    """The tokens of the question's own lexical normal form (the reading's tokens when unreadable)."""
    try:
        return stage_path._tokens(span_normal.lexical(question, r).text, r)
    except _ERRORS:
        return t


def _wording_refusals(t: list[str], lexical: list[str]) -> list[str]:
    """Plan-independent refusals read on the wording. They read the question's own lexical form
    as well as the text the reading uses (the chart's restatement when the chart reads the
    question), so neither text can hide them."""
    out: list[str] = []
    if span_invariants.universal_days(t) or span_invariants.universal_days(lexical):
        out.append("unsupported:universal-days")
    if span_invariants.separate_grain(t) or span_invariants.separate_grain(lexical):
        out.append("unsupported:separate-grain")
    if span_invariants.mixed_day_grain(t) or span_invariants.mixed_day_grain(lexical):
        out.append("unsupported:day-grain")
    if span_invariants.negated_daily(t) or span_invariants.negated_daily(lexical):
        out.append("unsupported:negated-day")
    if span_invariants.negated_conjunction(t) or span_invariants.negated_conjunction(lexical):
        out.append("unsupported:negated-conjunction")
    if span_invariants.signed_peak_scope(t) or span_invariants.signed_peak_scope(lexical):
        out.append("unsupported:signed-peak-scope")
    return out


def refusals(question: str, r: Release) -> tuple[str, ...]:
    """Every `unsupported:*` obligation of the question that holds for every plan of every wire.

    The same refusals `violations` names first for any plan: no program form states them, so a
    request for such a question offers no plan, choice or report at all. Empty when the wording
    cannot be read (each plan is then refused as unreadable on its own).
    """
    said = span_normal.wording(question, r)
    try:
        t = stage_path._tokens(said, r)
    except _ERRORS:
        return ()
    out = _wording_refusals(t, _lexical_tokens(question, r, t))
    out += _restated_refusal(question, r)
    try:
        found = span_reader.reading(question, r)
        out += _scope_refusals(found, span_scope.verdict(question, r, found), t)
    except _ERRORS:
        pass
    return tuple(out)


def violations(question: str, r: Release, typed: object) -> tuple[str, ...]:
    """The names of every obligation the exact plan breaks for this question; empty when none."""
    if not isinstance(typed, dict):
        return ("unreadable",)
    # Every obligation reads the span path's proven normal form of the wording (span_normal):
    # the same text the reading, composition and checks read. Identity stays the question's.
    said = span_normal.wording(question, r)
    try:
        t = stage_path._tokens(said, r)
    except _ERRORS:
        return ("unreadable",)
    # Plan-independent refusals first: no plan of any wire states these, so none is let through.
    lexical = _lexical_tokens(question, r, t)
    out: list[str] = _wording_refusals(t, lexical)
    out += _restated_refusal(question, r)
    if stage_path._violates(said, typed, r):
        out.append("wording")
    try:
        if contradicts(typed):
            out.append("contradiction")
        compares, subtracts = _measured(typed)
        if _COMPARATIVE.search(said) is not None:
            if not subtracts:
                out.append("difference")
        elif compared(t) and not compares:
            out.append("comparison")
        if _daily_broken(t, typed):
            out.append("daily")
        if ordered(t) and _order_broken(t, typed):
            out.append("order")
        if absence_over_order(t):
            out.append("absence-order")
        # Independent invariants over the lowered steps (span_invariants), read apart from any
        # shared interpretation: an absence needs a written absence, and a number written for
        # one event is never compared with a total of several.
        if span_invariants.zero_without_absence(t, typed, r) or (
            lexical != t and span_invariants.zero_without_absence(lexical, typed, r, nominal=True)
        ):
            # Also on the question's own spans: a shared mistake of the restatement and the plan
            # never licenses an absence the question does not write.
            out.append("polarity")
        if span_invariants.summed_per_event(t, typed):
            out.append("per-event")
        if span_invariants.peak_rows_broken(t, typed, r):
            out.append("peak-rows")
        if span_invariants.signed_peak_broken(t, typed, r):
            # The groups a peak of a signed total ranges over, read from the plan's own filters,
            # must be the wording's: every group, or exactly the written group condition.
            out.append("peak-eligibility")
        if span_invariants.coverage_lost(t, typed):
            out.append("coverage")
        out += scope_obligations(question, r, typed, t)
        if _fans_out(typed):
            out.append("parent-once")
    except _ERRORS:
        out.append("unreadable")
    return tuple(out)
