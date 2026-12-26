"""A typed semantic frame of whole business clauses over one grounded question.

The grounded tokens are partitioned into contiguous spans. Each span has
exactly one role from a closed set and the evidence that assigned it:

    head        the asked measure: wh-words, a peak word, the head cue, the
                measure noun and the measured operands (one, or two around
                "minus", with what follows the second operand)
    population  the qualified entity and its lead words ("for", "among",
                "of any"), or the counted entity itself
    scope       a parent region written directly after the entity
    condition   one qualifying clause of the entity: a count, distinct count,
                existence, absence, universal, total amount, parent amount or
                "more A than B" comparison
    punct       a clause mark

Coverage is complete and checked:

- every token is in exactly one span, and the spans tile the question;
- every released value and every written number is bound by exactly one
  span, and through it by exactly one part of one test or measure;
- every closed operator cue (negation, alternative, peak, subtraction,
  comparison, grouping, universal, distinct, first/last, temporal) and every
  measure noun is consumed by the role that uses it.

A closed neutral word may stand inside a span only as a connective: it was
accepted by grounding as carrying no condition, and the role of the span is
fixed by its cue words, not by it. Nothing else is called context. A token the
frame cannot explain raises, and so does any value bound twice or not at all,
so the question keeps its earlier path.

The frame never chooses between readings it cannot prove. Where the wording
allows two (an amount that may bound a total or one row; a modifier after
the second operand that may be its own or shared), both are kept as
alternatives and each is checked on its own. Where a reading is fixed by the
clause structure (a modifier after the second operand of the same kind as one
of the first is the second's own; a modifier after a finite verb applies to
both), only that reading is kept.

Nothing here writes a program language of its own: every test and measure is
text of synth_program, and synth_check decides admission.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import product

from ontaix_engine.analytics.expressions import require
from trial.span_canon import Canon
from trial.stage_ground import DAY_WORDS, PUNCT
from trial.synth_build import _measure, conj
from trial.synth_check import _side_unit
from trial.synth_ground import (
    _ADD,
    _HEAD_SKIP,
    AMOUNTS,
    CUES,
    DISTINCT,
    EARLIER,
    FEWEST,
    FIRST,
    GREATER,
    GROUPING,
    LAST,
    LATER,
    MOST,
    ONLY,
    OR,
    SMALLER,
    SUBTRACT,
    UNCLEAR_TIME,
    UNITS,
    Grounded,
    head,
)
from trial.synth_lower import admits_zero

ROLES = frozenset({"head", "population", "scope", "condition", "punct"})
MAX_TESTS = 6
MAX_TEXTS = 64
_TIME = LATER | EARLIER | UNCLEAR_TIME
# Prepositions of an ownership ending after an anchor noun: "first X of each station".
_OWN_PREP = frozenset({"of", "for", "at", "in", "within", "from"})


class Unsupported(ValueError):
    """A wording the frame reads but cannot express, with a machine-readable reason code."""

    def __init__(self, reason: str):
        super().__init__("Unsupported: " + reason)
        self.reason = reason


def _need(condition: bool, reason: str) -> None:
    if not condition:
        raise Unsupported(reason)


# Words before the qualified entity that only introduce it: "for", "among", "of any". "each",
# "every" and "per" are never leads: they may ask for one number per entity, which a frame never sums.
_LEADS = frozenset("for among across of in within from by any these those the all their".split())
# Words right after the entity that open its qualifying clause.
_OPENERS = frozenset(
    "that which who whose with having had has have did logged recorded saw received underwent without "
    "never".split()
)
# A finite verb after a completed noun phrase opens the next condition: "with 2 X had more Y than Z".
_SPLIT_VERBS = frozenset("had has have did saw received underwent".split())
# Words that may open a condition before its quantifier.
_CONNECT = frozenset(
    ", and but also ever both that which who whose with having had has have did logged recorded saw "
    "received underwent were was".split()
)
# "then" orders two conditions in time ("at least 2 X and then a Y"): never a neutral connective.
_SEQUENCE = frozenset({"then", "afterwards", "afterward", "subsequently"})
_ARTICLES = frozenset({"a", "an", "any", "some"})
_ABSENT = frozenset({"no", "without", "never", "not"})
# Negations that may stand inside a clause, directly before the values they negate.
_INNER_NOT = frozenset({"not", "excluding", "except", "outside", "non"})
_TOTALS = frozenset({"total", "combined", "net", "totalling", "totaling", "totalled", "totaled", "summed"})
_AMOUNT_NOUNS = frozenset({"@cents", "@units"})
_OWNERS = frozenset({"their", "its", "the", "a", "an"})
_FINITE = frozenset("were was is are had has have did happened occurred took".split())
_SCOPE_PREP = frozenset({"in", "at", "from", "within"})
_WHOLE = frozenset({"their", "its", "the", "@event"})
_SIDE = frozenset({"@event", "@cents", "@units"})
_EVENT = frozenset({"@event"})
_NOUNS = frozenset({"@event", "@cents", "@units", "@budget", "@area"}) | DAY_WORDS
_OPENS = _ARTICLES | _ABSENT | ONLY | _TOTALS | GREATER | SMALLER | {"their", "its", "@budget"}
_ROW_AMOUNTS = frozenset({"cents", "units"})
_KEY = {"days": "day", "areas": "area"}
# Closed words that may stand between a head's wh-word and its cue: "what is the", "which was the".
_AUX = frozenset({"is", "was", "were", "are"})
_HEAD_WORDS = frozenset({"what", "which", "the"}) | _AUX
# Words that ask: inside a population clause, one makes the head boundary ambiguous.
_ASKS = frozenset({"what", "how"})
# Clause marks that may separate a population clause from its head, or a head from a trailing one.
_MARKS = frozenset({",", ";"})
# Closed words that never stand as a clause's connective verb: prepositions (a place between the
# entity and its clause stays unread), articles, joiners, asking words, grouping words.
_NOT_CONNECTIVE = (
    _LEADS
    | _SCOPE_PREP
    | _ARTICLES
    | _ASKS
    | frozenset({"at", "on", "to", "during", "into", "than", "and", "or", "nor", "but", "the", "then"})
    | frozenset({"each", "every", "per", "same", "other"})
)


@dataclass(frozen=True)
class Span:
    """One contiguous span of grounded tokens, its role and the cue that assigned it."""

    start: int
    end: int
    role: str
    evidence: str


@dataclass(frozen=True)
class Test:
    """One qualifying condition of the population: its kind and its program test alternatives."""

    kind: str
    options: tuple[str, ...]


@dataclass(frozen=True)
class Shared:
    """A value written after the second operand: its row part and the readings the wording allows."""

    part: str
    modes: tuple[str, ...]  # "right" (the second operand's own) and/or "both"


@dataclass(frozen=True)
class Frame:
    unit: str
    grouped: bool
    report: str  # groups, budget, peak, measure or difference
    peak: str = ""  # max or min
    left: tuple[str, ...] = ()  # row parts of the measured (first) operand
    right: tuple[str, ...] = ()  # row parts of the subtracted operand
    shared: tuple[Shared, ...] = ()
    reverse: bool = False  # the second operand is the minuend
    keeps: tuple[str, ...] = ()
    tests: tuple[Test, ...] = ()
    spans: tuple[Span, ...] = ()


@dataclass(frozen=True)
class _Run:
    text: str
    kind: str
    start: int


def head_at(g: Grounded) -> tuple[int, int, int]:
    """(cue start, cue end, measure noun) of the first head cue, read exactly as synth_ground.head."""
    t = list(g.tokens)
    at = {k for v in g.values for k in v.at} | set(g.scoped)
    for i in range(len(t)):
        pair = list(t[i : i + 2])
        counted = pair in (["how", "many"], ["number", "of"], ["count", "of"])
        if counted or t[i] == "count":
            j = i + 2 if counted else i + 1
            end = j
            while j < len(t) and (t[j] in _HEAD_SKIP or j in at):
                j += 1
            require(j < len(t) and t[j] in UNITS)
            return i, end, j
        if pair in (["how", "much"], ["add", "up"]) or t[i] in _ADD:
            j = i + (2 if pair in (["how", "much"], ["add", "up"]) else 1)
            end, hops = j, 0
            while j < len(t) and hops < 5 and t[j] not in AMOUNTS and (t[j] in _HEAD_SKIP or j in at):
                j += 1
                hops += 1
            if j < len(t) and t[j] in AMOUNTS:
                return i, end, j
    raise ValueError("No requested measure")


class _Reader:
    def __init__(self, g: Grounded) -> None:
        self.g = g
        self.t = list(g.tokens)
        self.n = len(self.t)
        self.vpos = {k: i for i, v in enumerate(g.values, 1) for k in v.at}
        self.kinds = {i: v.kind for i, v in enumerate(g.values, 1)}
        self.bstart = {b.start: i for i, b in enumerate(g.bounds, 1)}
        self.binside = {k: i for i, b in enumerate(g.bounds, 1) for k in range(b.start, b.end)}
        self.values: set[int] = set()
        self.bounds: set[int] = set()
        self.spans: list[Span] = []

    # Positions and bookkeeping.

    def kind(self, k: int) -> str:
        return self.kinds[self.vpos[k]]

    def region(self, k: int) -> bool:
        return k in self.vpos and self.kind(k) == "region"

    def plain(self, k: int) -> bool:
        """A closed neutral word: no value, number, noun, cue or clause mark."""
        w = self.t[k]
        return not (
            k in self.vpos
            or k in self.binside
            or w.startswith("@")
            or w in CUES
            or w in DAY_WORDS
            or w in PUNCT
        )

    def use_value(self, k: int) -> None:
        require(k not in self.values)
        self.values.add(k)

    def use_bound(self, n: int) -> None:
        require(n not in self.bounds)
        self.bounds.add(n)

    def span(self, lo: int, hi: int, role: str, evidence: str) -> None:
        require(lo < hi and role in ROLES and bool(evidence))
        self.spans.append(Span(lo, hi, role, evidence))

    def unit(self, n: int) -> str:
        return self.g.bounds[n - 1].unit

    def words(self, lo: int, hi: int) -> str:
        return " ".join(self.t[lo:hi])

    def next_meaningful(self, j: int, hi: int, skip: frozenset[int]) -> int:
        while j < hi and (j in skip or self.plain(j)):
            j += 1
        return j if j < hi else -1

    # One clause body.

    def body(
        self,
        lo: int,
        hi: int,
        nouns: frozenset[str] = frozenset(),
        cues: frozenset[str] = frozenset(),
        skip: frozenset[int] = frozenset(),
        amounts: frozenset[str] = _ROW_AMOUNTS,
        anchors: bool = False,
    ) -> tuple[list[_Run], list[int], list[int]]:
        """The value runs, written numbers and nouns of one clause body.

        Values of one kind joined by "or" (commas may separate earlier
        members) form one run; "and" between values of one kind could pool
        them or ask for both, so it raises. A negation directly before a run
        negates that run. A written number here bounds single rows of the
        amount it names, and its amount noun may stand beside it. Every other
        token is a noun the caller allows, a cue the caller consumes, a
        skipped position, or a closed neutral connective; anything else raises.

        With `anchors`, a temporal cue ("after", "on or before", ...) ends the
        body and opens one anchor phrase ("after their first Drift check"),
        read by `dated` as one more row part. Without it, a temporal cue raises.
        """
        t = self.t
        temporal: _Run | None = None
        free = [k for k in range(lo, hi) if k not in skip and k not in self.vpos and k not in self.binside]
        _need(not any(t[k] in _SEQUENCE for k in free), "sequence-of-conditions")
        cue = next((k for k in free if t[k] in _TIME), -1)
        if cue >= 0:
            _need(t[cue] not in UNCLEAR_TIME, "temporal-unclear-strictness")
            _need(anchors, "temporal-position")
            inclusive = cue - 2 >= lo and t[cue - 2 : cue] == ["on", "or"]
            stop = cue - 2 if inclusive else cue
            window = self.binside.get(stop - 1, 0)
            if window and self.g.bounds[window - 1].window and self.g.bounds[window - 1].end == stop:
                # An opt-in day window written before its cue: "within 3 days after their first
                # X", or both endpoints of "between 2 and 4 days after their first X".
                limits = [window]
                b = self.g.bounds[window - 1]
                low = self.binside.get(b.start - 1, 0)
                if low and self.g.bounds[low - 1].window and self.g.bounds[low - 1].end == b.start:
                    limits = [low, window]
                    b = self.g.bounds[low - 1]
                _need(b.start >= lo, "anchor-day-offset")
                temporal = self.dated(cue, hi, inclusive, tuple(limits))
                for n in limits:
                    self.use_bound(n)
                hi = b.start
            else:
                temporal = self.dated(cue, hi, inclusive)
                hi = self.restated_day(lo, stop)
        values: list[int] = []
        joins: set[int] = set()
        negations: list[int] = []
        found: list[int] = []
        named: list[int] = []
        bounds: list[int] = []
        k = lo
        while k < hi:
            w = t[k]
            if k in skip:
                pass
            elif k in self.vpos:
                require(self.kind(k) != "region")
                values.append(k)
            elif k in self.binside:
                n = self.binside[k]
                b = self.g.bounds[n - 1]
                require(k == b.start and b.end <= hi and b.unit in amounts)
                bounds.append(n)
                k = b.end
                continue
            elif w in nouns:
                found.append(k)
            elif w in _AMOUNT_NOUNS:
                named.append(k)
            elif w in OR or w == ",":
                joins.add(k)
            elif w in _INNER_NOT:
                negations.append(k)
            elif not (w in cues or self.plain(k)):
                raise ValueError("A token the clause cannot explain")
            k += 1
        # An amount noun names the amount a written number of this clause bounds (a parent amount is cents).
        written = {self.unit(n) for n in bounds}
        require(all(UNITS[t[k]] in written or (t[k] == "@cents" and "budget" in written) for k in named))

        runs: list[list[int]] = []
        for k in values:
            if runs:
                last = runs[-1][-1]
                gap = list(range(last + 1, k))
                same = self.kind(k) == self.kind(last)
                if same and gap and all(j in joins or t[j] == "and" for j in gap):
                    require(all(j in joins for j in gap))
                    runs[-1].append(k)
                    continue
            runs.append([k])
        joined: set[int] = set()
        for run in runs:
            if len(run) > 1:
                gap = [j for a, b in zip(run, run[1:], strict=False) for j in range(a + 1, b)]
                require(any(t[j] == "or" for j in gap) and not any(t[j] == "nor" for j in gap))
                joined.update(gap)
        starts = {run[0]: run for run in runs}
        for j in sorted(joins - joined):
            # "either" opens the alternative after it; any other join outside a run is unexplained.
            nxt = self.next_meaningful(j + 1, hi, skip)
            require(t[j] == "either" and nxt in starts and len(starts[nxt]) > 1)
        negated: set[int] = set()
        for j in negations:
            nxt = self.next_meaningful(j + 1, hi, skip)
            require(nxt in starts and nxt not in negated)
            negated.add(nxt)

        out: list[_Run] = []
        for run in runs:
            for k in run:
                self.use_value(k)
            names = list(dict.fromkeys(f"p{self.vpos[k]}" for k in run))
            text = " or ".join(names)
            if run[0] in negated:
                text = "not " + (f"({text})" if len(names) > 1 else text)
            out.append(_Run(text, self.kind(run[0]), run[0]))
        for n in bounds:
            self.use_bound(n)
        if temporal is not None:
            out.append(temporal)
        return out, bounds, found

    def dated(self, cue: int, hi: int, inclusive: bool, window: tuple[int, ...] = ()) -> _Run:
        """A day comparison with each entity's first or last matching event.

        "after their first Drift check" is day > first(Drift); "on or before
        each station's last Leak check" is day <= last(Leak). The phrase is: the
        cue, owner words (their, its, each <entity>), one first/last word, the
        anchor's own values and amounts, and its event noun, which ends it. A
        value after that noun could belong to either side, so it raises. An
        entity with no matching anchor event has no anchor day, so none of its
        rows compares as later or earlier: it is never counted.
        """
        t = self.t
        op = (">" if t[cue] in LATER else "<") + ("=" if inclusive else "")
        j = cue + 1
        while j < hi and j not in self.vpos and j not in self.binside:
            owner = t[j] == "@entity" or (t[j] in GROUPING and j + 1 < hi and t[j + 1] == "@entity")
            # "after the day of their first X": the anchor event's own day.
            dayof = t[j] in DAY_WORDS and j + 1 < hi and t[j + 1] == "of"
            if not (owner or dayof or self.plain(j)):
                break
            j += 1
        within = (" within " + " to ".join(f"n{n}" for n in window)) if window else ""
        if j < hi and t[j] == "@opened" and j not in self.vpos:
            # Opt-in grounding: the anchor is the row's own parent's opening day ("after their
            # work order's request day"). Nothing but restating words may follow it.
            for k in range(j + 1, hi):
                _need(k not in self.vpos and k not in self.binside and self.plain(k), "anchor-trailing-value")
            return _Run(f"day{op}opened{within}", "parent-day", cue)
        _need(j < hi and t[j] in FIRST | LAST, "anchor-without-first-or-last")
        which = "first" if t[j] in FIRST else "last"
        noun = next((k for k in range(j + 1, hi) if t[k] == "@event"), -1)
        _need(noun > j, "anchor-noun")
        runs, bounds, nouns = self.body(j + 1, hi, _EVENT, skip=self.ending(noun + 1, hi))
        _need(len(nouns) == 1, "anchor-noun")
        _need(all(r.start < nouns[0] for r in runs), "anchor-trailing-value")
        inner = conj(self.rows(runs, bounds)) or ""
        return _Run(f"day{op}{which}({inner}){within}", "anchor", cue)

    def ending(self, lo: int, hi: int) -> frozenset[int]:
        """Positions after an anchor noun that restate only the anchor's day or its owner.

        "first Drift check date" names the anchor event's own day. "first Drift check of each
        station" / "per station" declares that each entity has its own anchor; the shared
        ownership check reads exactly such an "each/every/per <entity>". An ending with a
        pronoun owner ("of their station") or "same" is not read by that check, so it raises.
        """
        t = self.t
        out: set[int] = set()
        k = lo
        if k < hi and t[k] in DAY_WORDS:
            out.add(k)
            k += 1
        entities = [p for p in range(k, hi) if t[p] == "@entity"]
        if not entities:
            return frozenset(out)
        _need(not any(t[p] == "same" for p in range(k, hi)), "anchor-same-owner")
        e = entities[-1]
        _need(len(entities) == 1 and e == hi - 1, "anchor-owner-ending")
        _need(e - 1 >= k and t[e - 1] in GROUPING, "anchor-owner-not-each")
        out |= {e - 1, e}
        if t[e - 1] != "per":
            _need(e - 2 >= k and t[e - 2] in _OWN_PREP, "anchor-owner-ending")
            out.add(e - 2)
        return frozenset(out)

    def restated_day(self, lo: int, stop: int) -> int:
        """The end of the reported rows before a cue, without "on days" restating their own day.

        Only the plural is read: "on the day after X" or "a day after X" may name one day
        exactly after the anchor (an offset), so a singular day before a cue raises.
        """
        t = self.t
        p = stop - 1
        if p < lo or t[p] not in DAY_WORDS or p in self.vpos:
            return stop
        _need(t[p] in ("days", "dates"), "anchor-day-offset")
        q = p - 1
        _need(q >= lo and t[q] == "on", "anchor-day-offset")
        return q

    def rows(self, runs: list[_Run], bounds: list[int]) -> list[str]:
        return [r.text for r in runs] + [f"n{n}({self.unit(n)})" for n in bounds]

    # The qualified entity.

    def anchor(self) -> tuple[int, int, list[int], bool] | None:
        """(entity, opener, parent region positions, negated) of the first qualified entity."""
        t = self.t
        for a, w in enumerate(t):
            if w != "@entity":
                continue
            k, negated = a + 1, False
            if k < self.n and t[k] == "outside":
                k, negated = k + 1, True
            elif k + 1 < self.n and t[k] == "not" and t[k + 1] in _SCOPE_PREP:
                k, negated = k + 2, True
            elif k < self.n and t[k] in _SCOPE_PREP:
                k += 1
            first = k
            while k < self.n and (self.region(k) or (k > first and t[k] in ("or", ","))):
                k += 1
            while k - 1 >= first and t[k - 1] in ("or", ","):
                k -= 1
            regions = [p for p in range(first, k) if self.region(p)]
            if not regions:
                k, negated = a + 1, False
            if k < self.n and k not in self.vpos and (t[k] in _OPENERS or self.connective(k)):
                return a, k, regions, negated
        return None

    def scope(self, lo: int, hi: int, regions: list[int], negated: bool) -> tuple[list[Test], list[str]]:
        """A parent region after the entity: one region is a parent test, several are one kept set."""
        t = self.t
        for k in range(lo, hi):
            require(k in regions or t[k] in _SCOPE_PREP | {"or", ",", "outside", "not"})
        if len(regions) > 1:
            gaps = {t[k] for k in range(regions[0] + 1, regions[-1]) if k not in regions}
            require("or" in gaps)
        for k in regions:
            self.use_value(k)
        names = [f"p{self.vpos[k]}" for k in regions]
        self.span(lo, hi, "scope", ("outside " if negated else "in ") + "parent region")
        if len(names) == 1:
            return [Test("region", (("not " if negated else "") + names[0],))], []
        text = " or ".join(names)
        return [], [f"not ({text})" if negated else text]

    # Conditions of the entity.

    def opens(self, j: int, hi: int) -> bool:
        """Whether a new condition starts at j: a quantifier, a number, a value or a comparative."""
        t = self.t
        while j < hi and j not in self.vpos and t[j] == "also":
            j += 1
        if j < hi and j not in self.vpos and t[j] in _SPLIT_VERBS | {"logged", "recorded"}:
            j += 1
        elif j < hi and j not in self.vpos and j not in self.binside and self.connective(j, opening=False):
            # Another closed neutral verb opening the next condition: "… and showed a Leak check".
            j += 1
        while j < hi and j not in self.vpos and t[j] in ("also", "ever"):
            j += 1
        if j >= hi:
            return False
        return j in self.bstart or j in self.vpos or (j not in self.binside and t[j] in _OPENS)

    def conditions(self, lo: int, hi: int) -> list[Test]:
        """Split the qualifying clause into conditions at a joiner or verb after a completed noun phrase."""
        t = self.t
        starts = [lo]
        noun = False
        for k in range(lo, hi):
            w = t[k]
            free = k not in self.vpos and k not in self.binside
            if free and noun and k > starts[-1]:
                if w in (",", "and", "but") and self.opens(k + 1, hi):
                    starts.append(k)
                    noun = False
                    continue
                if w in _SPLIT_VERBS and self.opens(k + 1, hi):
                    starts.append(k)
                    noun = False
                    continue
            if w in _NOUNS:
                noun = True
        out = []
        for a, b in zip(starts, [*starts[1:], hi], strict=True):
            test = self.condition(a, b)
            self.span(a, b, "condition", f"{test.kind}: " + " | ".join(test.options))
            out.append(test)
        return out

    def lead(self, j: int) -> bool:
        if j in self.vpos or j in self.binside:
            return False
        return self.t[j] in _CONNECT or self.connective(j, opening=False)

    def connective(self, k: int, opening: bool = True) -> bool:
        """A closed neutral verb that grounding accepted, standing as a clause's connective.

        "stations reporting at least 2 X", "orders showing a Y": the verb carries no condition
        (grounding admits it only as closed vocabulary or a regular variant of it) and the role
        is fixed by what follows. After the entity it must open a condition directly (a written
        number, a value, a quantifier or a comparative). Prepositions, articles, joiners, asking
        and grouping words are never connectives, and neither is any cue.
        """
        w = self.t[k]
        if not (w.isalpha() and self.plain(k)) or w in _NOT_CONNECTIVE or w in _OPENS:
            return False
        return not opening or self.opens(k + 1, self.n)

    def condition(self, lo: int, hi: int) -> Test:
        t = self.t
        sequenced = any(t[k] in _SEQUENCE for k in range(lo, hi) if k not in self.vpos)
        _need(not sequenced, "sequence-of-conditions")
        j = lo
        while j < hi and self.lead(j):
            j += 1
        require(j < hi)
        w = t[j]
        nxt = t[j + 1] if j + 1 < hi else ""
        if j in self.bstart:
            return self.counted(j, hi)
        if j in self.binside:
            raise ValueError("A number inside a condition opener")
        if w in GREATER | SMALLER:
            return self.compared(j, hi)
        if w in _ABSENT:
            return self.quantified("absent", "none", j + 1, hi)
        if w in ONLY:
            return self.quantified("universal", "all", j + 1, hi)
        if w == "@budget" or (w in _OWNERS and nxt == "@budget"):
            return self.budget(j, hi)
        if w in _TOTALS | _AMOUNT_NOUNS or (w in _ARTICLES and nxt in _TOTALS | _AMOUNT_NOUNS):
            return self.amount(j, hi)
        # A total word later in the clause with an amount bound ("whose Leak checks totalled more
        # than 500 cents") bounds the entity's total, never one row: read as an amount.
        totalled = any(t[k] in _TOTALS and k not in self.vpos for k in range(j, hi))
        amounted = any(self.unit(n) in ("cents", "units") for k, n in self.bstart.items() if j <= k < hi)
        if totalled and amounted:
            return self.amount(j, hi)
        if w in _ARTICLES:
            return self.quantified("exists", "any", j + 1, hi)
        if j in self.vpos:
            return self.quantified("exists", "any", j, hi)
        raise ValueError("A condition without a closed quantifier")

    def quantified(self, label: str, test: str, lo: int, hi: int) -> Test:
        """any/none/all over the rows one noun phrase describes.

        An anchored existence ("a Leak check after their first Drift check") is read; an
        absence or a universal over an anchor is not, because whether an entity without any
        anchor event qualifies is not written.
        """
        if test != "any":
            timed = any(self.t[k] in _TIME for k in range(lo, hi) if k not in self.vpos)
            _need(not timed, "anchor-under-absence")
        runs, bounds, nouns = self.body(lo, hi, _EVENT, anchors=test == "any")
        require(len(nouns) == 1 and bool(runs))
        row = conj(self.rows(runs, bounds))
        return Test(label, (f"{test}({row})",))

    def counted(self, j: int, hi: int) -> Test:
        """A written count of rows, or of distinct days or places, over the rows a noun phrase describes."""
        n = self.bstart[j]
        b = self.g.bounds[n - 1]
        _need(not b.window, "anchor-day-offset")  # a day window is never a count
        self.use_bound(n)
        if b.unit == "rows":
            runs, bounds, nouns = self.body(b.end, hi, _EVENT, anchors=True)
            require(len(nouns) == 1)
            if any(x.kind in ("anchor", "parent-day") for x in runs):
                # "zero / at most 2 Leak checks after their first Drift check" would admit entities
                # with no anchor event at all: whether they qualify is not written.
                _need(not admits_zero(b.op, b.value), "anchor-under-absence")
            row = conj(self.rows(runs, bounds))
            return Test("count", (f"n{n}(rows({row}))" if row else f"n{n}(rows)",))
        if b.unit in _KEY:
            field = _KEY[b.unit]
            named = frozenset({"@area"}) if field == "area" else DAY_WORDS
            runs, bounds, nouns = self.body(b.end, hi, _EVENT | named, cues=DISTINCT)
            require(any(self.t[k] in named for k in nouns))
            row = conj(self.rows(runs, bounds))
            return Test(
                "distinct", (f"n{n}(distinct({field},{row}))" if row else f"n{n}(distinct({field}))",)
            )
        raise ValueError("A written number that this clause cannot count")

    def compared(self, j: int, hi: int) -> Test:
        """ "more A than B": A and B are measured in the unit the wording names, per entity."""
        t = self.t
        op = ">" if t[j] in GREATER else "<"
        thans = [k for k in range(j + 1, hi) if t[k] == "than"]
        require(len(thans) == 1)
        m = thans[0]
        rnoun = next((k for k in range(m + 1, hi) if t[k] in _SIDE), -1)
        require(rnoun > m)
        left, lb, ln = self.body(j + 1, m, _SIDE)
        right, rb, rn = self.body(m + 1, rnoun + 1, _SIDE)
        require(not lb and not rb and bool(ln) and bool(rn))
        unit = _side_unit(t[j + 1 : m]) or _side_unit(t[m + 1 : rnoun + 1])
        require(unit in ("rows", "cents", "units"))
        tail, tb, tn = self.body(rnoun + 1, hi)
        require(not tb and not tn)
        lparts = [r.text for r in left]
        rparts = [r.text for r in right]
        kinds = {r.kind for r in left}
        for r in tail:
            # "more A at X than B at Y": B's modifier of a kind A also has is B's own.
            if r.kind not in kinds:
                lparts.append(r.text)
            rparts.append(r.text)
        a, b = _measure(unit, conj(lparts)), _measure(unit, conj(rparts))
        require(bool(a) and bool(b))
        return Test("compare", (f"{a}{op}{b}",))

    def amount(self, j: int, hi: int) -> Test:
        """A total amount per entity, or, without a total word, possibly one described row."""
        t = self.t
        runs, bounds, nouns = self.body(j, hi, _EVENT | _AMOUNT_NOUNS)
        require(len(bounds) == 1)
        n = bounds[0]
        b = self.g.bounds[n - 1]
        amounts = [k for k in nouns if t[k] in _AMOUNT_NOUNS]
        events = [k for k in nouns if t[k] == "@event"]
        # "a total adjustment above 500 cents": the unit word right after the number restates
        # the number's own unit; it is the same amount, never a second one.
        require(all(UNITS[t[k]] == b.unit for k in amounts))
        named = [k for k in amounts if k != b.end] or amounts
        require(len(named) == 1 and len(events) <= 1)
        parts = [r.text for r in runs]
        focus = conj(parts)
        total = f"n{n}(sum({b.unit}" + ("," + focus if focus else "") + "))"
        row = f"any({conj([*parts, f'n{n}({b.unit})'])})"
        if b.each:
            return Test("row amount", (row,))
        if any(t[k] in _TOTALS for k in range(j, hi)):
            return Test("total amount", (total,))
        return Test("amount", (total, row))

    def budget(self, j: int, hi: int) -> Test:
        """The parent amount of each entity against a written number."""
        runs, bounds, nouns = self.body(j, hi, frozenset({"@budget"}), amounts=frozenset({"budget"}))
        require(not runs and len(bounds) == 1 and len(nouns) == 1)
        return Test("parent amount", (f"n{bounds[0]}(budget)",))

    # The asked measure.

    def head(
        self, lo: int, hi: int, c0: int, c1: int, noun: int | None, echo: bool
    ) -> tuple[str, list[str], list[str], list[Shared], bool]:
        """(peak, first operand, second operand, shared modifiers, difference) of the head span."""
        t = self.t
        require(lo <= c0 < c1 <= hi)
        peak = ""
        for k in range(lo, c0):
            if k not in self.vpos and t[k] in MOST | FEWEST and not peak:
                peak = "max" if t[k] in MOST else "min"
            else:
                require(self.plain(k))
        skip: set[int] = set() if noun is None else {noun}
        for k in range(c1, hi):
            if t[k] == "@entity":
                nxt = self.next_meaningful(k + 1, hi, frozenset())
                if nxt >= 0 and t[nxt] in FIRST | LAST:
                    # The owner of an anchor ("after each station's first X"): read by `dated`.
                    continue
                if any(t[p] in _TIME for p in range(c1, k)):
                    # Inside an anchor phrase ("... first X of each station"): `dated` reads it
                    # and raises, with its reason, unless it is exactly an ownership ending.
                    continue
                # The qualified entity restated after the measure: "of these fabric batches".
                # A grouping word before it ("of each batch") stays unexplained and raises.
                require(echo)
                skip.add(k)
            elif t[k] == "all" and k + 1 < hi and t[k + 1] in _WHOLE:
                # "all their treatments": the whole population, no condition.
                skip.add(k)
        frozen = frozenset(skip)
        minus = [k for k in range(c1, hi) if t[k] in SUBTRACT and k not in frozen]
        require(len(minus) <= 1)
        if not minus:
            runs, bounds, nouns = self.body(c1, hi, _EVENT, skip=frozen, anchors=True)
            require(len(nouns) <= 1)
            self.row_level(bounds, c1)
            return peak, self.rows(runs, bounds), [], [], False
        m = minus[0]
        left, lb, ln = self.body(c1, m, _EVENT, skip=frozen)
        require(len(ln) <= 1)
        self.row_level(lb, c1)
        # "A were recorded at X minus B": whether X restricts A only or both is not written.
        lnoun = ln[0] if ln else (noun if noun is not None and c1 <= noun < m else -1)
        if lnoun >= 0:
            verbs = [k for k in range(lnoun + 1, m) if t[k] in _FINITE]
            require(not (verbs and any(x.start > verbs[0] for x in left)))
        rnoun = next((k for k in range(m + 1, hi) if t[k] == "@event" and k not in frozen), -1)
        require(rnoun > m)
        restated = _EVENT | ({t[noun]} if noun is not None and t[noun] in AMOUNTS else set())
        right, rb, rn = self.body(m + 1, rnoun + 1, frozenset(restated), skip=frozen)
        require(sum(t[k] == "@event" for k in rn) == 1)
        self.row_level(rb, m + 1)
        tail, tb, tn = self.body(rnoun + 1, hi, skip=frozen)
        require(not tb and not tn)
        kinds = {r.kind for r in left}
        shared = []
        for r in tail:
            if r.kind in kinds:
                modes: tuple[str, ...] = ("right",)
            elif any(t[k] in _FINITE for k in range(rnoun + 1, r.start)):
                modes = ("both",)
            else:
                modes = ("right", "both")
            shared.append(Shared(r.text, modes))
        return peak, self.rows(left, lb), self.rows(right, rb), shared, True

    def boundary(self, lo: int, c0: int) -> tuple[int, int, str]:
        """(head start, separating comma or -1, evidence) of a head after a population clause.

        Punctuation is never required and never trusted alone. The head starts at the nearest
        wh-word before its cue over closed head words only ("what is the", "which was the",
        a peak word), or at the cue itself when it opens the head ("how many", "count"). A clause
        mark (comma or semicolon) followed only by closed neutral words up to the cue ("..., tell
        me the total") starts the head after it, as before. A wh-word or "how" inside the clause
        region, or a cue with no opening word, leaves the boundary unproven and raises
        clause-boundary.
        """
        t = self.t

        def neutral(k: int) -> bool:
            return k not in self.vpos and (self.plain(k) or t[k] in MOST | FEWEST)

        marks = [k for k in range(lo, c0) if t[k] in _MARKS]
        if marks and all(neutral(k) for k in range(marks[-1] + 1, c0)):
            _need(not any(t[k] in _ASKS for k in range(lo, marks[-1])), "clause-boundary")
            return marks[-1] + 1, marks[-1], f"after '{t[marks[-1]]}'"
        start = -1
        j = c0 - 1
        while j >= lo and neutral(j) and (t[j] in _HEAD_WORDS or t[j] in MOST | FEWEST):
            if t[j] == "what" or (t[j] == "which" and j + 1 < c0 and t[j + 1] in _AUX):
                start = j
                break
            j -= 1
        if start < 0 and t[c0] in ("how", "count"):
            start = c0
        _need(start > lo, "clause-boundary")
        _need(not any(t[k] in _ASKS for k in range(lo, start)), "clause-boundary")
        return start, -1, f"from '{t[start]}' without a clause mark"

    def row_level(self, bounds: list[int], start: int) -> None:
        """A number in a measured operand bounds single rows: written "each", or after the row noun."""
        for n in bounds:
            b = self.g.bounds[n - 1]
            require(b.each or any(self.t[k] == "@event" for k in range(start, b.start)))

    # Coverage.

    def covered(self) -> tuple[Span, ...]:
        spans = sorted(self.spans, key=lambda s: s.start)
        at = 0
        for s in spans:
            require(s.start == at)
            at = s.end
        require(at == self.n)
        require(self.values == set(self.vpos))
        require(self.bounds == set(range(1, len(self.g.bounds) + 1)))
        return tuple(spans)


def read(g: Grounded, canon: Canon | None = None) -> Frame:
    """The typed frame of one grounded question, or ValueError when any token is unexplained."""
    canon = canon or Canon(g.question)
    # Ranking and calendar-day grouping keep the earlier readers.
    _need(not g.ties, "ranking-ties")
    _need(not g.daily, "daily-grouping")
    x = _Reader(g)
    t, n = x.t, x.n
    require(n > 0)
    last = n - 1 if t[-1] in PUNCT else n
    c0, c1, noun = head_at(g)
    unit = head(g)
    require(UNITS[t[noun]] == unit)
    cue = x.words(c0, c1) + " " + t[noun]
    found = x.anchor()
    tests: list[Test] = []
    keeps: list[str] = []
    grouped = found is not None
    if found is None:
        # One clause: a measure of rows (possibly anchored per entity) or a difference of two.
        # An entity may appear only as the owner of a first/last anchor; head() refuses any other.
        _need(not any(t[k] in PUNCT for k in range(last)), "flat-clauses")
        peak, left, right, shared, minus = x.head(0, last, c0, c1, noun, echo=False)
        x.span(0, last, "head", f"asks {unit} by '{cue}'" + ("; minus" if minus else ""))
    else:
        a, opener, regions, negated = found

        def qualify(lo: int, hi: int) -> None:
            if opener > a + 1:
                more, kept = x.scope(a + 1, opener, regions, negated)
                tests.extend(more)
                keeps.extend(kept)
            tests.extend(x.conditions(lo, hi))

        if noun == a:
            # "how many fabric batches with ...": the counted entity is the qualified one.
            require(not any(t[k] in PUNCT for k in range(a)))
            peak, left, right, shared, minus = x.head(0, a, c0, c1, None, echo=False)
            require(not left and not minus and not peak)
            x.span(0, a, "head", f"asks {unit} by '{x.words(c0, c1)}'")
            x.span(a, a + 1, "population", "the counted entity")
            qualify(opener, last)
        elif c0 > a:
            # "For fabric batches with ..., what is ...": the population clause comes first. The
            # clause ends at the head's own start, proven from the head cue, with or without a
            # comma; the same conditions are read either way.
            for k in range(a):
                require(x.plain(k))
            x.span(0, a + 1, "population", "entity introduced by '" + (x.words(0, a) or "-") + "'")
            hs, sep, evidence = x.boundary(opener, c0)
            # A second asking word after the cue opens another head: which clause it closes is
            # not written.
            _need(not any(t[k] in _ASKS for k in range(c1, last)), "clause-boundary")
            end = hs if sep < 0 else sep
            require(not any(t[k] in PUNCT and t[k] != "," for k in range(opener, end)))
            require(not any(t[k] in PUNCT for k in range(hs, last)))
            qualify(opener, end)
            if sep >= 0:
                x.span(sep, hs, "punct", "ends the population clause")
            peak, left, right, shared, minus = x.head(hs, last, c0, c1, noun, echo=True)
            x.span(hs, last, "head", f"asks {unit} by '{cue}'; {evidence}" + ("; minus" if minus else ""))
        else:
            # "What is the total ... of any fabric batch that ...": the measure comes first. A
            # comma before the lead words only ends the head.
            ls = a
            while ls - 1 > noun and t[ls - 1] in _LEADS and (ls - 1) not in x.vpos:
                ls -= 1
            require(ls < a)
            he = ls - 1 if ls - 1 > noun and t[ls - 1] in _MARKS else ls
            require(not any(t[k] in PUNCT for k in range(he)))
            peak, left, right, shared, minus = x.head(0, he, c0, c1, noun, echo=False)
            x.span(0, he, "head", f"asks {unit} by '{cue}'" + ("; minus" if minus else ""))
            if he < ls:
                x.span(he, ls, "punct", "ends the head")
            x.span(ls, a + 1, "population", f"entity introduced by '{x.words(ls, a)}'")
            qualify(opener, last)
        require(1 <= len(tests) + len(keeps) and len(tests) <= MAX_TESTS)
        # A qualifying condition relative to the parent's own day is lowered only at detail grain
        # for flat questions; at parent grain the day is not a row field of the rollup. The
        # earlier reason is kept, and the role proof decides inherited plans.
        _need(
            not any("opened" in o for x in tests for o in x.options),
            "unsupported-field:parent-day",
        )
    if last < n:
        x.span(last, n, "punct", "ends the question")
    spans = x.covered()

    if grouped and found is not None and noun == found[0]:
        require(unit == "entities")
        report = "groups"
    elif grouped:
        if peak:
            require(not minus)
            report = "peak"
        elif minus:
            report = "difference"
        elif unit == "budget":
            require(not left)
            report = "budget"
        else:
            report = "measure"
        require(report == "budget" or unit in ("rows", "cents", "units"))
    else:
        _need(not peak, "peak-without-groups")
        _need(unit in ("rows", "cents", "units"), "flat-unit")
        report = "difference" if minus else "measure"
    # A canonical difference is read as a difference, and only it may reverse the operands. A
    # canonical count comparison is read as exactly one comparison test, never as a difference.
    if canon.rule == "comparative":
        require(report == "difference")
    elif canon.rule == "counts":
        require(report != "difference" and not canon.reverse)
        require(sum(x.kind == "compare" for x in tests) == 1)
    else:
        require(not canon.rule and not canon.reverse)
    return Frame(
        unit=unit,
        grouped=grouped,
        report=report,
        peak=peak,
        left=tuple(left),
        right=tuple(right),
        shared=tuple(shared),
        reverse=canon.reverse,
        keeps=tuple(keeps),
        tests=tuple(tests),
        spans=spans,
    )


def render(frame: Frame) -> str:
    """One deterministic line that names every role of the frame."""
    out = [f"asks {frame.unit}", "report " + frame.report + (f" {frame.peak}" if frame.peak else "")]
    if frame.left:
        out.append("of " + " and ".join(frame.left))
    if frame.report == "difference":
        out.append(("subtracted from " if frame.reverse else "minus ") + (" and ".join(frame.right) or "all"))
    out += [f"after it {s.part} as {'/'.join(s.modes)}" for s in frame.shared]
    if frame.grouped:
        out.append("per entity")
    out += ["keep " + k for k in frame.keeps]
    out += [f"{x.kind} {' | '.join(x.options)}" for x in frame.tests]
    return "; ".join(out)


def _report(frame: Frame, modes: tuple[str, ...]) -> str:
    unit = frame.unit
    if frame.report == "groups":
        return "groups"
    if frame.report == "budget":
        return "budget"
    focus = conj(list(frame.left))
    if frame.report == "peak":
        m = _measure(unit, focus)
        require(bool(m))
        return f"{frame.peak}({m})"
    if frame.report == "measure":
        m = _measure(unit, focus)
        require(bool(m))
        return m
    require(frame.report == "difference" and len(modes) == len(frame.shared))
    both = [s.part for s, mode in zip(frame.shared, modes, strict=True) if mode == "both"]
    a = _measure(unit, conj([*frame.left, *both]))
    b = _measure(unit, conj([*frame.right, *(s.part for s in frame.shared)]))
    require(bool(a) and bool(b))
    return f"{b}-{a}" if frame.reverse else f"{a}-{b}"


def programs(frame: Frame) -> list[str]:
    """Every program text the frame allows, in a fixed order. Raises above MAX_TEXTS."""
    out: list[str] = []
    tests = [x.options for x in frame.tests]
    shared = [s.modes for s in frame.shared]
    for combo in product(*tests):
        for modes in product(*shared):
            stages = [f"keep {conj(list(frame.keeps))}"] if frame.keeps else []
            if frame.grouped:
                stages.append("group entity")
                if combo:
                    stages.append("qualify " + " and ".join(combo))
            stages.append("report " + _report(frame, modes))
            text = "; ".join(stages)
            if text not in out:
                out.append(text)
                require(len(out) <= MAX_TEXTS)
    return out


def restated(g: Grounded, frame: Frame) -> Grounded:
    """The grounding the checker reads, with a once-per-parent restatement resolved by the frame.

    Grounding removes "count each <entity> once" and asks the checker for a report counted in
    entities. With a parent amount summed per qualifying entity, the parent-grain plan already
    sums each parent's amount exactly once, so the phrase restates that and nothing else. Only
    then is the entity requirement lifted; any other report keeps it, and the checker refuses.
    """
    if g.dedup == "entities" and frame.grouped and frame.report == "budget":
        return replace(g, dedup="")
    return g
