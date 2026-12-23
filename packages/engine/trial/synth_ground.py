"""Ground one question for program synthesis: numbered values, bounded numbers and side clauses.

Values come only from the release vocabulary. Each integer written in the
question keeps exactly one comparator from the wording and one unit, read from
the noun it counts or the amount it bounds; a number without a unit raises.
Side clauses that only restate released semantics (a purpose clause, zero on
empty input, parents with no visible children, kept ties, kept signs, one
calendar day) are removed as whole clauses, exactly as the stage path does.
Every remaining word must be a released name, a closed neutral word or a
closed operator cue that the program language can express and whose use the
checker enforces. Any other word may be an unreleased fact, so it raises.
Nothing here chooses an operation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import intent_path
from trial.compose_mentions import _AFTER, _BEFORE, _SIGNED, _daily, _marked, _phrase
from trial.compose_scope import foreign_place
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.stage_graph import NEUTRAL
from trial.stage_ground import (
    _NOT_LABELS,
    DAY_WORDS,
    KEEP_TIES,
    MAX_TOKENS,
    PUNCT,
    UNSUPPORTED,
    Number,
    _collapse,
    _labels,
    _numbers,
    _operands,
    _side,
    _tail_zero,
    context_hazard,
)

MAX_VALUES = 8
MAX_BOUNDS = 4

# Operator cues. Each set is closed; the checker ties every cue to an operator
# of the program and every operator to a cue (see synth_check).
FIRST = frozenset({"first", "earliest"})
LAST = frozenset({"last", "latest", "final"})
NEGATION = frozenset({"no", "not", "without", "never", "none", "excluding", "except", "outside", "non"})
ONLY = frozenset({"only", "exclusively", "solely"})
UNIVERSAL = ONLY | {"all", "every", "always", "entirely"}
OR = frozenset({"or", "either", "nor"})
DISTINCT = frozenset({"different", "distinct", "unique", "separate"})
MOST = frozenset({"most", "largest", "highest", "maximum", "peak", "busiest", "greatest", "biggest"})
FEWEST = frozenset({"fewest", "least", "smallest", "lowest", "minimum", "quietest"})
COMPARE = frozenset(
    """
    than exceed exceeds exceeded exceeding more fewer less greater higher lower larger smaller above below
    over under beyond outnumber outnumbered equal same
    """.split()
)
SUBTRACT = frozenset({"minus", "difference", "subtract", "subtracting", "subtracted", "deduct", "deducting"})
SUBTRACT_CUES = SUBTRACT | frozenset(
    "less exceed exceeds exceeded exceeding over above beyond excess remaining remain remains left".split()
)
# Directions of a qualitative comparison: "more A than B", "charges exceeded the amount".
GREATER = frozenset({"more", "greater", "higher", "larger"})
SMALLER = frozenset({"fewer", "less", "lower", "smaller"})
EXCEEDS = frozenset({"exceed", "exceeds", "exceeded", "exceeding", "above", "over", "beyond"})
BELOW = frozenset({"below", "under"})
# Strict temporal order. "on or after" and "on or before" are the inclusive forms.
LATER = frozenset({"after", "later", "following", "subsequent"})
EARLIER = frozenset({"before", "earlier", "prior", "preceding"})
# Either strict or inclusive depending on usage: never bound to a direction.
UNCLEAR_TIME = frozenset({"since", "until"})
AFTER = LATER | {"since"}
BEFORE = EARLIER | {"until"}
GROUPING = frozenset({"each", "every", "per"})
# Function words, connectives and neutral verbs beyond the stage path's closed list.
# None of them can carry a condition: every condition is a released value or number.
EXTRA = frozenset(
    """
    both than any all only same single just ever also either neither nor whose when while then once still
    other fell fall falls occur occurs happen happens landed show showed shows if whether so thus however
    though although additionally furthermore moreover likewise namely some ones return provide determine
    """.split()
)
NOUNS = frozenset({"@event", "@entity", "@area", "@region", "@cents", "@units", "@budget"})
CUES = (
    FIRST
    | LAST
    | NEGATION
    | UNIVERSAL
    | OR
    | DISTINCT
    | MOST
    | FEWEST
    | COMPARE
    | SUBTRACT_CUES
    | AFTER
    | BEFORE
    | GROUPING
)

# The unit a number or a head names when its noun follows it.
UNITS = {
    "@event": "rows",
    "@entity": "entities",
    "@area": "areas",
    "@cents": "cents",
    "@units": "units",
    "@budget": "budget",
    **dict.fromkeys(DAY_WORDS, "days"),
}
AMOUNTS = frozenset({"@cents", "@units", "@budget"})
_BETWEEN = frozenset(
    {"different", "distinct", "unique", "separate", "individual", "calendar", "total", "signed", "net"}
)
_LEADING = frozenset(
    """
    of is was were are with had have has their its the a an total signed net combined whose that in cost
    costs costing totalling totaling totalled totaled amounting to came worth sum summed spent charged
    """.split()
)
_HEAD_SKIP = frozenset(
    """
    the of their its distinct different unique separate individual calendar total net combined signed
    overall qualifying these those each every any all in
    """.split()
)
_ADD = frozenset({"total", "sum", "net", "combined", "signed", "overall", "summed"})
_SYMBOL = {"gt": ">", "ge": ">=", "lt": "<", "le": "<=", "eq": "=", "ne": "!="}


@dataclass(frozen=True)
class Value:
    """One released value the question names: pN."""

    key: str
    kind: str  # state, area, region, flag or weekday
    test: object  # the released row predicate
    label: str
    at: tuple[int, ...]


@dataclass(frozen=True)
class Bound:
    """One integer of the question with its comparator and unit: nN."""

    key: str
    op: str
    value: int
    unit: str  # rows, entities, areas, days, units, cents or budget
    label: str
    start: int
    end: int


@dataclass(frozen=True)
class Grounded:
    question: str
    text: str
    tokens: tuple[str, ...]
    free: tuple[bool, ...]  # not consumed by a value or a number
    values: tuple[Value, ...]
    bounds: tuple[Bound, ...]
    related: bool
    include_empty: bool = False
    empty_zero: bool = False
    ties: bool = False
    signed: bool = False
    daily: bool = False


def _human(name: str) -> str:
    return name.replace("_", " ")


def vocabulary(release: Release) -> frozenset[str]:
    """Every exact word that may remain unconsumed in a grounded question of this release."""
    return NEUTRAL | EXTRA | CUES | DAY_WORDS | NOUNS | PUNCT | _labels(_checked(release))


def _plurals(word: str) -> set[str]:
    """Singular forms of a regular plural noun."""
    out = set()
    if word.endswith("ies"):
        out.add(word[:-3] + "y")
    if word.endswith("es"):
        out.add(word[:-2])
    if word.endswith("s") and not word.endswith("ss"):
        out.add(word[:-1])
    return out


def _stems(word: str) -> frozenset[str]:
    """Candidate bases of a regular plural, third person, past or progressive form."""
    if not word.isalpha() or len(word) < 4:
        return frozenset()
    out = _plurals(word)
    if word.endswith("ied"):
        out.add(word[:-3] + "y")
    # The remaining root must itself have three letters: "seed" is not "see", "thing" not "the".
    if word.endswith("ed") and len(word) >= 5:
        out |= {word[:-2], word[:-1]}
    if word.endswith("ing") and len(word) >= 6:
        out |= {word[:-3], word[:-3] + "e"}
    for stem in list(out):
        # A doubled final consonant: "logged", "logging" from "log".
        if len(stem) > 3 and stem[-1] == stem[-2] and stem[-1] not in "aeiouls":
            out.add(stem[:-1])
    return frozenset(s for s in out if len(s) >= 3)


def _forms(words) -> frozenset[str]:
    return frozenset(w for word in words for w in ({word} | _stems(word)))


def _value_words(r: Release) -> frozenset[str]:
    """Words of released values, the note, the verified condition and closed cues.

    An inflection of one of them may name a condition that was not linked, so it
    is never accepted as harmless.
    """
    e = r.detail if isinstance(r, RelatedRelease) else r
    names = [name for name, _ in e.states] + list(e.areas) + [e.flag, e.fields[6], e.fields[8]]
    if isinstance(r, RelatedRelease):
        names += list(r.permitted_zones)
    words = {w for name in names for w in re.split(r"[_\s-]+", name.casefold()) if w.isalpha()}
    return frozenset(words | CUES | _NOT_LABELS)


def known(word: str, release: Release) -> bool:
    """Whether a word is closed vocabulary, or a harmless regular variant of it.

    A plural of a released field-name noun, or an inflection of a closed
    neutral word or verb, carries no condition of its own. A variant of a
    released value, the note, the verified condition or an operator cue is
    never accepted: it could be a condition that was not linked.
    """
    r = _checked(release)
    if word in vocabulary(r):
        return True
    if _forms([word]) & _forms(_value_words(r)):
        return False
    neutral = (NEUTRAL | EXTRA) - CUES
    labels = _labels(r) - _value_words(r)
    return bool(_plurals(word) & labels or _stems(word) & _forms(neutral))


def _zeros(tokens: list[str], at: set[int]) -> list[int]:
    """A bare zero before the event noun counts no events: "with zero Cancelled operations"."""
    out = []
    for i, token in enumerate(tokens):
        if token != "0" or _phrase(tokens, i, _BEFORE) is not None or tuple(tokens[i + 1 : i + 3]) in _AFTER:
            continue
        j = i + 1
        while j < len(tokens) and (tokens[j] in _BETWEEN or j in at):
            j += 1
        if j < len(tokens) and tokens[j] == "@event":
            out.append(i)
    return out


def _unit(tokens: list[str], start: int, end: int, at: set[int]) -> str:
    """What a number counts or bounds: the noun after it, else an amount just before it."""
    j = end
    while j < len(tokens) and (tokens[j] in _BETWEEN or j in at):
        j += 1
    if j < len(tokens) and tokens[j] == "@event":
        # "at least 2 movements in different places" counts places.
        tail = tokens[j + 1 : j + 4]
        if len(tail) == 3 and tail[0] in ("in", "at", "on", "across", "from") and tail[1] in DISTINCT:
            if tail[2] == "@area" or tail[2] in DAY_WORDS:
                return UNITS[tail[2]]
    if j < len(tokens) and tokens[j] in UNITS:
        return UNITS[tokens[j]]
    j = start - 1
    while j >= 0 and tokens[j] in _LEADING:
        j -= 1
    if j >= 0 and tokens[j] in AMOUNTS:
        return UNITS[tokens[j]]
    return ""


def _label(kind: str, label: str, r: Release) -> str:
    e = r.detail if isinstance(r, RelatedRelease) else r
    if kind == "state":
        return f"{_human(e.fields[3])} is {label}"
    if kind == "area":
        return f"{_human(e.fields[7])} is {label}"
    if kind == "region":
        if not isinstance(r, RelatedRelease):
            raise ValueError("No released regions")
        return f"parent {_human(r.parent_fields[3])} is {label}"
    if kind == "weekday":
        return f"day is {label}"
    require(kind == "flag")
    return f"{label} (true)"


def ground(question: str, release: Release) -> Grounded:
    r = _checked(release)
    require(foreign_place(question, r) is None and context_hazard(question) is None)
    q = intent_path._readable(question, r)
    q = re.sub(r"(?<!\S)−(?=[0-9])", "-", q)
    # A plural possessive ("treatments' cost") names the same noun. Admission sees the original.
    q = re.sub(r"(?<=[A-Za-z]s)['’](?=\s)", "", q)
    q = _normalized(q)
    text = link(q, r)
    raw = text.split()
    require(0 < len(raw) <= MAX_TOKENS)
    require(not set(raw) & UNSUPPORTED)
    used = [False] * len(raw)
    # "on the same day", "on any 1 day": one group per calendar day, never a threshold.
    daily = _daily(raw, used)
    ties = _marked(raw, used, KEEP_TIES)
    # Before signs are read, so "keep negative values" never becomes a filter.
    signed = _marked(raw, used, _SIGNED)
    keep, include_empty, empty_zero = _side(raw, used)
    core, tail = _tail_zero(_collapse([t for t, k in zip(raw, keep, strict=True) if k]))
    tokens = _collapse(core)
    require(bool(tokens) and any(t not in PUNCT for t in tokens))

    operands = sorted(_operands(tokens, r), key=lambda o: o.index)
    at = {o.index for o in operands}
    zeros = _zeros(tokens, at)
    # A counted zero is an equality; every other integer needs its comparator.
    masked = ["@zero" if i in zeros else t for i, t in enumerate(tokens)]
    numbers = _numbers(masked) + [Number(i, i, i + 1, "eq", 0, tokens[i]) for i in zeros]
    consumed = at | {k for x in numbers for k in range(x.start, x.end)}
    free = tuple(k not in consumed for k in range(len(tokens)))
    for k, token in enumerate(tokens):
        if free[k] and not known(token, r):
            raise ValueError("Ungrounded word")

    values: list[Value] = []
    for o in operands:
        same = next((i for i, v in enumerate(values) if v.test == o.test), None)
        if same is None:
            key = f"p{len(values) + 1}"
            values.append(Value(key, o.kind, o.test, _label(o.kind, o.label, r), (o.index,)))
        else:
            v = values[same]
            values[same] = Value(v.key, v.kind, v.test, v.label, (*v.at, o.index))
    bounds: list[Bound] = []
    for x in sorted(numbers, key=lambda x: x.start):
        unit = _unit(tokens, x.start, x.end, at)
        require(bool(unit))
        bounds.append(Bound(f"n{len(bounds) + 1}", x.op, x.value, unit, x.label, x.start, x.end))
    require(len(values) <= MAX_VALUES and len(bounds) <= MAX_BOUNDS)
    return Grounded(
        question=q,
        text=text,
        tokens=tuple(tokens),
        free=free,
        values=tuple(values),
        bounds=tuple(bounds),
        related=isinstance(r, RelatedRelease),
        include_empty=include_empty,
        empty_zero=empty_zero or tail,
        ties=ties,
        signed=signed,
        daily=daily,
    )


def head(g: Grounded) -> str:
    """The unit the question asks for, from its first head cue. Raises when there is none."""
    t = g.tokens
    at = {k for v in g.values for k in v.at}
    for i in range(len(t)):
        pair = list(t[i : i + 2])
        if pair in (["how", "many"], ["number", "of"], ["count", "of"]):
            j = i + 2
        elif t[i] == "count":
            j = i + 1
        else:
            j = -1
        if j >= 0:
            while j < len(t) and (t[j] in _HEAD_SKIP or j in at):
                j += 1
            require(j < len(t) and t[j] in UNITS)
            return UNITS[t[j]]
        if pair in (["how", "much"], ["add", "up"]) or t[i] in _ADD:
            j = i + (2 if pair in (["how", "much"], ["add", "up"]) else 1)
            hops = 0
            while j < len(t) and hops < 5 and t[j] not in AMOUNTS and (t[j] in _HEAD_SKIP or j in at):
                j += 1
                hops += 1
            if j < len(t) and t[j] in AMOUNTS:
                return UNITS[t[j]]
    raise ValueError("No requested measure")


def meanings(g: Grounded) -> list[str]:
    """One line per numbered meaning, in the order of the question."""
    lines = [f"{v.key}: {v.label}" for v in g.values]
    lines += [f"{b.key}: {_SYMBOL[b.op]} {b.value} ({b.unit})" for b in g.bounds]
    return lines


def fields(release: Release) -> list[str]:
    r = _checked(release)
    e = r.detail if isinstance(r, RelatedRelease) else r
    out = [
        f"rows: one {e.item} each",
        f"entity: {e.entity}",
        f"day: {_human(e.fields[2])}",
        f"area: {_human(e.fields[7])}",
        f"units: {_human(e.fields[4])}",
        f"cents: {_human(e.fields[5])}",
    ]
    if isinstance(r, RelatedRelease):
        out.append(f"budget: {_human(r.parent_fields[2])} of each {e.entity}")
    return out
