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
- daily          the wording qualifies entities on one calendar day ("on the
                 same day", "on any one day", "per day") but the plan does
                 not group by entity and day together, groups by day without
                 entity (counting across all entities on a day), or, when
                 entities are counted, does not report distinct entities
- unreadable     the question or plan cannot be read

Every obligation can only refuse. Where a predicate or grouping is
incomplete, the plan is refused rather than repaired.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence

from ontaix_engine.analytics.scoped_draft import Release
from trial import stage_path
from trial.compose_mentions import _daily
from trial.relation_path import _ERRORS
from trial.span_canon import _COMPARATIVE
from trial.stage_ground import DAY_WORDS
from trial.synth_check import OUTNUMBER
from trial.synth_ground import _HEAD_SKIP, BELOW, EXCEEDS

_NUMBER = re.compile(r"[+-]?[0-9]+")
_VALUE = re.compile(r"@(?:[sar][0-9]+|d[0-9]+|flag)")
_CMP = frozenset({"gt", "lt", "ge", "le"})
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
        if w == "than" and not (k and t[k - 1] in ("other", "rather")):
            return True
        if w in EXCEEDS | BELOW | OUTNUMBER:
            return True
    return False


def _anchor(t: list[str], k: int) -> bool:
    """A day word used as a date anchor or a delay: "a day after", "the day of", "one day before"."""
    return k + 1 < len(t) and t[k + 1] in _DELAY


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
        if _anchor(t, k):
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
    """Whether the first head cue counts entities."""
    t = [str(w) for w in tokens]
    for i in range(len(t)):
        pair = t[i : i + 2]
        if pair in (["how", "many"], ["number", "of"], ["count", "of"]):
            j = i + 2
        elif t[i] == "count":
            j = i + 1
        else:
            continue
        while j < len(t) and (t[j] in _HEAD_SKIP or _VALUE.fullmatch(t[j])):
            j += 1
        return j < len(t) and t[j] == "@entity"
    return False


def _daily_broken(t: list[str], plan: dict) -> bool:
    if "@entity" not in t or not daily(t):
        return False
    keyed = [_keys(s) for s in _steps(plan) if _tag(s) in ("group", "window")]
    if not any({"entity", "day"} <= k for k in keyed):
        return True
    if any("day" in k and "entity" not in k for k in keyed):
        return True
    return asks_entities(t) and plan.get("result") != ["distinct", "entity"]


def violations(question: str, r: Release, typed: object) -> tuple[str, ...]:
    """The names of every obligation the exact plan breaks for this question; empty when none."""
    if not isinstance(typed, dict):
        return ("unreadable",)
    try:
        t = stage_path._tokens(question, r)
    except _ERRORS:
        return ("unreadable",)
    out: list[str] = []
    if stage_path._violates(question, typed, r):
        out.append("wording")
    try:
        if contradicts(typed):
            out.append("contradiction")
        compares, subtracts = _measured(typed)
        if _COMPARATIVE.search(question) is not None:
            if not subtracts:
                out.append("difference")
        elif compared(t) and not compares:
            out.append("comparison")
        if _daily_broken(t, typed):
            out.append("daily")
    except _ERRORS:
        out.append("unreadable")
    return tuple(out)
