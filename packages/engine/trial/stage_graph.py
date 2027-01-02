"""Read the clause and operand graph of one grounded question into stage specifications.

The question is never matched as a whole. Local, composable cues fix each
part independently: the measure head, an anchored entity and its qualifying
clause, test groups inside that clause, a ranking cue with the filters inside
and after its noun, a subtraction, and the clause position of every other
value. Values of one kind coordinated by "or" form a membership test; "and"
pools reported events or, inside a qualifying clause, makes one test per
value. A disjunction across kinds, an unattached cue, a second head or an
unexplained word raises. Where the wording leaves exactly one structural
choice open (whether a trailing value restricts every row or only the
reported ones, whether a money threshold is per event or collective, which
side of a subtraction a trailing value belongs to) each reading is returned
for review, never chosen here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from itertools import product

from ontaix_engine.analytics.expressions import require
from trial.stage_ground import DAY_WORDS, PUNCT, Ground, Number

MAX_SPECS = 16

MEASURES = {
    "@event": "rows",
    "@entity": "entities",
    "@area": "areas",
    "@cents": "cents",
    "@units": "units",
    "@budget": "budget",
    **dict.fromkeys(DAY_WORDS, "days"),
}
_HINTS = {
    "@event": "events",
    "@entity": "entities",
    "@area": "areas",
    "@cents": "cents",
    "@units": "units",
    "@budget": "budget",
    **dict.fromkeys(DAY_WORDS, "days"),
}
_AMOUNTS = frozenset({"@cents", "@units", "@budget"})

# Function words, neutral verbs and modifiers that never change a calculation.
NEUTRAL = frozenset(
    """
    how many much what is are was were be been being the a an of in at on for from by to with across
    among over had has have having did do does done that which who whose where there their its it they
    them those these this and but either any also together altogether overall total sum summed net
    combined signed grand number count counted counting
    calendar value values amount amounts recorded record records logged log logs registered reported
    made performed carried out received receive contained contain containing hosted host involved
    occurred happened took take place listed entered filed saw see seen underwent undergo undergone got
    get experienced included belonging belong belongs belonged linked attached assigned associated give
    me us tell show find compute calculate report entries entry rows row ever up add added totalled
    totaled totalling totaling please exist exists existed appear appeared whole entire cost costs
    costing costed charged spent worth amounting came come
    """.split()
)
_NOUNS = frozenset({"@event", "@entity", "@area", "@region"})

# Tokens that may separate coordinated values of one kind.
_JOIN = frozenset({"or", "and", ",", "nor", "either", "the", "a", "an", "at", "in", "on", "from", "@event"})
_PURE = frozenset({"or", ",", "either"})
_NEGATIONS = frozenset({"not", "no", "without", "excluding", "except", "never", "non", "outside"})
_WEAK = frozenset({"not", "excluding", "except", "other than", "non", "outside"})
_STRONG = frozenset({"no", "without", "never"})
_OBJECT_NEGATIONS = frozenset({"excluding", "except", "other than"})
_BRIDGE = frozenset(
    """
    a an the any at in from on by with of @event have had has record recorded log logged include
    included receive received see saw single been be is was were are get got
    """.split()
)
_VERBS = frozenset(
    "have had has record recorded log logged include included receive received see saw get got".split()
)
# Words after an entity that open its qualifying clause. "lots without any
# movement at X" qualifies whole entities, never single rows.
_REL = frozenset(
    """
    that which who whose with where having had has have did logged recorded saw received underwent
    containing contained showing without
    """.split()
)
_SPLIT_VERBS = frozenset(
    {"had", "has", "have", "logged", "recorded", "saw", "received", "underwent", "were", "was"}
)
_DISTINCT = frozenset({"different", "distinct", "unique", "separate"})
_SINGLE = frozenset({"a", "an", "one", "single", "1"})
_OWNER = frozenset({"their", "its", "whose", "@entity"})


def rank_owned(tokens: list[str], k: int) -> bool:
    """Whether the ranking cue at k ranks within each entity ("their first", "each batch's last").

    Without such an owner, or with "overall", the ranking is global and is not
    a per-entity window.
    """
    return "overall" not in tokens and k > 0 and tokens[k - 1] in _OWNER


_NOUNISH = frozenset({"@event", "@cents", "@units", "@area"} | DAY_WORDS)
_SKIP = frozenset(
    """
    the of their its distinct different unique separate individual calendar total net combined signed
    overall qualifying these those each every any all in
    """.split()
)
_ADD = frozenset({"total", "sum", "net", "combined", "signed", "overall", "summed"})
_AGGREGATE = frozenset(
    """
    total totalling totaling totalled totaled combined sum summed altogether together collectively
    overall net signed
    """.split()
)
_ADJECTIVES = frozenset({"different", "distinct", "unique", "separate", "individual", "calendar", "total"})
_LEADING = frozenset(
    """
    of is was were are with had have has their its the a an total signed net combined whose that in
    cost costs costing totalling totaling totalled totaled amounting to came worth sum summed spent
    charged
    """.split()
)
_PICKS = {"first": True, "earliest": True, "last": False, "latest": False}
_PERIODS = frozenset({"month", "months", "week", "weeks", "year", "years", "quarter", "quarters"})
_ATTACH = frozenset(
    "at in on from was were is with that which took place happened occurred the a an been be".split()
)


def conj(*items: object) -> object:
    """A conjunction without duplicates, flattening nested conjunctions. None is true."""
    flat: list = []
    for item in items:
        if item is None:
            continue
        for part in item[1:] if isinstance(item, list) and item[:1] == ["and"] else [item]:
            if all(json.dumps(part) != json.dumps(x) for x in flat):
                flat.append(part)
    if not flat:
        return None
    require(len(flat) <= 8)
    return flat[0] if len(flat) == 1 else ["and", *flat]


@dataclass(frozen=True)
class Run:
    """Coordinated values of one kind, with at most one negation cue."""

    kind: str
    tests: tuple
    start: int
    end: int
    joiner: str = ""
    gaps: frozenset[str] = frozenset()
    cue: str = ""
    verb: bool = False

    def positive(self) -> object:
        unique: list = []
        for t in self.tests:
            if all(json.dumps(t) != json.dumps(u) for u in unique):
                unique.append(t)
        if len(unique) == 1:
            return unique[0]
        require(self.kind in ("state", "area", "region") and len(unique) <= 8)
        return ["or", *unique]

    def pred(self) -> object:
        return ["not", self.positive()] if self.cue else self.positive()

    @property
    def strong(self) -> bool:
        """A negation of having any matching event, not a condition on one event."""
        return self.cue in _STRONG or (self.cue == "not" and self.verb)


@dataclass(frozen=True)
class Test:
    """One per-entity collective condition: an aggregate of matching rows against a bound."""

    agg: str  # count, units, cents, days, areas, or compare (two counts)
    pred: object
    op: str
    value: object  # an integer, or the second predicate of a comparison


@dataclass(frozen=True)
class Rank:
    first: bool
    pre: object = None
    post: object = None


@dataclass(frozen=True)
class Spec:
    """One complete reading. Each stage is independent and lowered by the stage compiler."""

    measure: str  # rows, entities, areas, days, units, cents, budget
    row: object = None  # restricts every row before any stage
    focus: object = None  # restricts only the reported rows
    tests: tuple[Test, ...] = ()
    rank: Rank | None = None
    minus: object = None  # the subtracted side of a signed difference of the measure
    minus_budget: bool = False  # the measure less each parent's own amount
    parent: object = None  # a condition on each parent (region, amount)
    include_empty: bool = False


@dataclass
class _Parts:
    row: list = field(default_factory=list)
    focus: list = field(default_factory=list)
    right: list = field(default_factory=list)
    pre: list = field(default_factory=list)
    post: list = field(default_factory=list)
    parent: list = field(default_factory=list)
    tests: list = field(default_factory=list)

    def merged(self, other: _Parts) -> _Parts:
        return _Parts(*(getattr(self, k) + getattr(other, k) for k in self.__dataclass_fields__))


def _ordered(items: list) -> object:
    return conj(*(value for _, value in sorted(items, key=lambda x: x[0])))


class _Graph:
    def __init__(self, g: Ground, related: bool):
        self.g = g
        self.t = list(g.tokens)
        self.n = len(self.t)
        self.related = related
        self.used = [False] * self.n
        self.ops = {o.index: o for o in g.operands}
        for x in g.numbers:
            self.take(range(x.start, x.end))
        for o in g.operands:
            self.take([o.index])
        self.runs = self._runs()
        self.bare = self._negations()
        self.clause = self._clauses()
        self.qual = self._anchor()

    def take(self, positions) -> None:
        for k in positions:
            self.used[k] = True

    def _in_run(self, k: int) -> bool:
        return any(run.start < k < run.end for run in self.runs)

    def _runs(self) -> list[Run]:
        groups: list[list] = []
        for o in sorted(self.g.operands, key=lambda o: o.index):
            if groups:
                last = groups[-1][-1]
                between = self.t[last.index + 1 : o.index]
                if (
                    o.kind == last.kind
                    and between
                    and set(between) <= _JOIN
                    and set(between) & {"or", "and", "nor", ","}
                ):
                    groups[-1].append(o)
                    continue
            groups.append([o])
        runs = []
        for members in groups:
            gaps: list[str] = []
            for a, b in zip(members, members[1:], strict=False):
                gaps.extend(self.t[a.index + 1 : b.index])
                self.take(range(a.index + 1, b.index))
            joiners = set(gaps) & {"or", "and", "nor"}
            joiner = ""
            if len(members) > 1:
                require(joiners in ({"or"}, {"and"}))
                require(members[0].kind in ("state", "area", "region"))
                (joiner,) = joiners
            runs.append(
                Run(
                    kind=members[0].kind,
                    tests=tuple(m.test for m in members),
                    start=members[0].index,
                    end=members[-1].index,
                    joiner=joiner,
                    gaps=frozenset(gaps),
                )
            )
        for a, b in zip(runs, runs[1:], strict=False):
            require(not set(self.t[a.end + 1 : b.start]) & {"or", "nor"})
        return runs

    def _negations(self) -> list[tuple[int, str, int]]:
        """Bind each negation cue to the next run, or record a bare 'no events'."""
        bare = []
        starts = {run.start: k for k, run in enumerate(self.runs)}
        i = 0
        while i < self.n:
            if self.used[i]:
                i += 1
                continue
            if self.t[i : i + 2] == ["other", "than"]:
                cue, end = "other than", i + 2
            elif self.t[i] in _NEGATIONS:
                cue, end = self.t[i], i + 1
            else:
                i += 1
                continue
            self.take(range(i, end))
            j = end
            while j < self.n and self.t[j] in _BRIDGE and j not in self.ops:
                j += 1
            if j in starts:
                k = starts[j]
                require(not self.runs[k].cue)
                verb = bool(set(self.t[end:j]) & _VERBS)
                self.runs[k] = replace(self.runs[k], cue=cue, verb=verb)
            else:
                require(cue in _STRONG and "@event" in self.t[end:j])
                bare.append((i, cue, j))
            i = end
        return bare

    def _clauses(self) -> list[int]:
        out, c = [], 0
        for k, token in enumerate(self.t):
            out.append(c)
            if token in PUNCT and not self._in_run(k):
                c += 1
        return out

    def _anchor(self) -> tuple[int, int, int] | None:
        """The one entity whose following clause qualifies it, and that clause's span."""
        regions = {o.index for o in self.g.operands if o.kind == "region"}
        found = []
        for i, token in enumerate(self.t):
            if token != "@entity" or (i and self.t[i - 1] in ("their", "its")):
                continue
            j = i + 1
            while j < self.n and (
                self.t[j] in ("in", "from", "of", "the", "@region") or j in regions or self._in_run(j)
            ):
                j += 1
            if j < self.n and self.t[j] in _REL:
                found.append(i)
        require(len(found) <= 1)
        if not found:
            return None
        a = found[0]
        end = a + 1
        while end < self.n and not (self.t[end] in PUNCT and not self._in_run(end)):
            if self.t[end] in ("how", "what"):
                break
            end += 1
        return a, a + 1, end

    def in_qual(self, k: int) -> bool:
        return self.qual is not None and self.qual[1] <= k < self.qual[2]

    def _skippable(self, j: int) -> bool:
        """A modifier, value, coordination or cue inside a noun phrase, never a number."""
        if any(x.start <= j < x.end for x in self.g.numbers):
            return False
        return self.t[j] in _SKIP or j in self.ops or self.used[j]

    def _head(self) -> tuple[int, int, str]:
        """The one requested measure: its cue position, its noun position and its unit."""
        cues = []
        i = 0
        while i < self.n:
            pair = self.t[i : i + 2]
            if not self.in_qual(i):
                if pair == ["how", "many"]:
                    cues.append((i, i + 2, "how"))
                    i += 2
                    continue
                if pair in (["number", "of"], ["count", "of"]):
                    cues.append((i, i + 2, "number"))
                    i += 2
                    continue
                if self.t[i] == "count":
                    cues.append((i, i + 1, "count"))
            i += 1
        require(len(cues) <= 1)
        if cues:
            start, j, kind = cues[0]
            while j < self.n and self._skippable(j):
                self.take([j] if self.t[j] in _DISTINCT else [])
                j += 1
            require(j < self.n and self.t[j] in MEASURES)
            measure = MEASURES[self.t[j]]
            if measure in ("cents", "units", "budget"):
                require(kind == "how")
            return start, j, measure
        nouns: set[int] = set()
        first = -1
        for i, token in enumerate(self.t):
            if self.in_qual(i) or self.used[i]:
                continue
            pair = self.t[i : i + 2]
            if token in _ADD or pair in (["how", "much"], ["add", "up"]):
                j = i + (2 if pair in (["how", "much"], ["add", "up"]) else 1)
                hops = 0
                while j < self.n and hops < 5 and self.t[j] not in _AMOUNTS and self._skippable(j):
                    j += 1
                    hops += 1
                if j < self.n and self.t[j] in _AMOUNTS:
                    nouns.add(j)
                    first = i if first < 0 else first
        require(len(nouns) == 1)
        (j,) = nouns
        return first, j, MEASURES[self.t[j]]

    def _hint(self, x: Number) -> tuple[str, int]:
        """What a number counts or totals: the noun after it, else an amount just before it."""
        j = x.end
        while j < self.n and (
            self.t[j] in _ADJECTIVES or j in self.ops or (self.used[j] and self._in_run(j))
        ):
            self.take([j] if self.t[j] in _DISTINCT else [])
            j += 1
        if j < self.n and self.t[j] == "@event":
            # "at least 2 movements in different places" counts distinct places.
            tail = self.t[j + 1 : j + 4]
            if len(tail) == 3 and tail[0] in ("in", "at", "on", "across", "from") and tail[1] in _DISTINCT:
                if tail[2] in ("@area", *DAY_WORDS):
                    self.take([j, j + 2])
                    return _HINTS[tail[2]], j + 3
        if j < self.n and self.t[j] in _HINTS:
            return _HINTS[self.t[j]], j
        j = x.start - 1
        while j >= 0 and self.t[j] in _LEADING:
            j -= 1
        if j >= 0 and self.t[j] in _AMOUNTS:
            return _HINTS[self.t[j]], j
        return "", -1

    def _rank(self) -> tuple[int, int, bool, bool] | None:
        cues = [i for i, token in enumerate(self.t) if token in _PICKS and not self.used[i]]
        require(len(cues) <= 1)
        if not cues:
            return None
        k = cues[0]
        require(k + 1 < self.n and self.t[k + 1] not in _PERIODS)
        # Only a per-entity ranking is lowered. A global first day is refused.
        require(rank_owned(self.t, k))
        j = k + 2 if self.t[k + 1] == "calendar" else k + 1
        self.take(range(k, j))
        if j < self.n and self.t[j] in ("day", "date"):
            self.take([j])
            return k, j, True, _PICKS[self.t[k]]
        noun = next(
            (m for m in range(k + 1, self.n) if self.t[m] == "@event" and self.clause[m] == self.clause[k]),
            -1,
        )
        require(noun > k)
        self.take([noun])
        return k, noun, False, _PICKS[self.t[k]]

    def _group(self, lo: int, hi: int) -> list[tuple[Test, ...]]:
        """The alternative test sets of one test group in the qualifying clause."""
        runs = [r for r in self.runs if lo <= r.start < hi and r.kind != "region"]
        nums = [x for x in self.g.numbers if lo <= x.index < hi and x not in self.parent_numbers]
        bare = [b for b in self.bare if lo <= b[0] < hi]
        words = self.t[lo:hi]
        compare = [k for k in range(lo, hi) if self.t[k] in ("more", "fewer") and not self.used[k]]
        if not compare:
            # Two separate values of one kind would test one row twice.
            require(len({r.kind for r in runs}) == len(runs))
        if compare:
            require(len(compare) == 1 and not nums and not bare and len(runs) == 2)
            k = compare[0]
            than = [m for m in range(k + 1, hi) if self.t[m] == "than" and not self.used[m]]
            require(len(than) == 1)
            m = than[0]
            left, right = runs
            require(k < left.start < m < right.start)
            require(not left.cue and not right.cue and left.gaps <= _PURE and right.gaps <= _PURE)
            require("@event" in self.t[k:hi])
            self.take([k, m])
            op = "gt" if self.t[k] == "more" else "lt"
            return [(Test("compare", left.positive(), op, right.positive()),)]
        if nums:
            require(not bare)
            hints = []
            for x in nums:
                hint, at = self._hint(x)
                if at >= 0:
                    self.take([at])
                if not hint and "@event" in words and set(words) & {"number", "count"}:
                    hint = "events"
                hints.append(hint)
            for run in runs:
                require(run.gaps <= _PURE and run.joiner != "and" and run.cue in ("", *_WEAK))
            pred = conj(*(run.pred() for run in runs))
            # "a movement totaling over 100 cents" describes one movement, whatever the verb.
            single = self._single(lo, hi)
            if len(nums) > 1:
                # Several values of one described event are one test of that event.
                require(single and all(h in ("cents", "units") for h in hints))
                values = [[x.op, h, x.value] for x, h in zip(nums, hints, strict=True)]
                return [(Test("count", conj(pred, *values), "ge", 1),)]
            (x,), (hint,) = nums, hints
            if hint == "events":
                return [(Test("count", pred, x.op, x.value),)]
            if hint in ("days", "areas"):
                return [(Test(hint, pred, x.op, x.value),)]
            require(hint in ("cents", "units"))
            total = Test(hint, pred, x.op, x.value)
            each = Test("count", conj(pred, [x.op, hint, x.value]), "ge", 1)
            if single:
                return [(each,)]
            if set(words) & _AGGREGATE:
                return [(total,)]
            return [(total,), (each,)]
        if bare:
            require(len(bare) == 1 and not runs)
            return [(Test("count", None, "eq", 0),)]
        strong = [r for r in runs if r.strong]
        if strong:
            require(len(strong) == 1 and strong[0] is runs[0])
            require(all(not r.cue for r in runs[1:]) and runs[0].joiner != "and")
            return [(Test("count", conj(runs[0].positive(), *(r.pred() for r in runs[1:])), "eq", 0),)]
        if not runs:
            return [(Test("count", None, "ge", 1),)] if "@event" in words else [()]
        if len(runs) == 1 and runs[0].joiner == "and" and not runs[0].cue:
            both = [k for k in range(lo, runs[0].start) if self.t[k] == "both" and not self.used[k]]
            self.take(both)
            return [tuple(Test("count", t, "ge", 1) for t in runs[0].tests)]
        for run in runs:
            require(run.joiner != "and")
            if run.cue:
                require(run.cue in _WEAK and "@event" in words)
        return [(Test("count", conj(*(r.pred() for r in runs)), "ge", 1),)]

    def _single(self, lo: int, hi: int) -> bool:
        """Whether the group describes one event: "a", "an" or "single" before its noun."""
        for k in range(lo, hi):
            if self.t[k] not in _SINGLE or any(x.start <= k < x.end for x in self.g.numbers):
                continue
            m = k + 1
            while m < hi and (m in self.ops or (self.used[m] and self._in_run(m))):
                m += 1
            if m < hi and self.t[m] == "@event":
                return True
        return False

    def _continues(self, lo: int, hi: int) -> bool:
        """A conjunct with no noun, count or negation of its own still describes the same event."""
        if "@event" in self.t[lo:hi] or any(lo <= b[0] < hi for b in self.bare):
            return False
        if any(lo <= r.start < hi and r.strong for r in self.runs):
            return False
        if any(self.t[k] in ("more", "fewer") and not self.used[k] for k in range(lo, hi)):
            return False
        return all(self._hint(x)[0] in ("cents", "units") for x in self.g.numbers if lo <= x.index < hi)

    def _groups(self, lo: int, hi: int) -> list[tuple[int, int]]:
        out, joined, start = [], [], lo
        for k in range(lo, hi):
            if self.used[k]:
                continue
            if self.t[k] in ("and", "but"):
                out.append((start, k))
                joined.append(True)
                self.take([k])
                start = k + 1
            elif self.t[k] in _SPLIT_VERBS and k > start and self.t[k - 1] in _NOUNISH:
                out.append((start, k))
                joined.append(False)
                start = k
        out.append((start, hi))
        merged = [out[0]]
        for (a, b), conjunct in zip(out[1:], joined, strict=True):
            if conjunct and self._continues(a, b):
                merged[-1] = (merged[-1][0], b)
            else:
                merged.append((a, b))
        return [(a, b) for a, b in merged if a < b]

    def build(self) -> list[Spec]:
        g = self.g
        head, noun, measure = self._head()
        self.take([noun])
        hc = self.clause[head]
        rank = self._rank()
        require(not g.ties or rank is not None)
        require(not g.signed or measure in ("cents", "units"))

        # Explicit original rows: "all their treatments", "across all its checks".
        original = False
        for k, token in enumerate(self.t):
            if token == "all" and not self.used[k]:
                j = k + 1
                while j < self.n and self.t[j] in ("of", "their", "its", "the"):
                    j += 1
                require(j < self.n and self.t[j] == "@event" and self.clause[k] == hc and k > noun)
                self.take([k])
                original = True
        # "each batch" or "every batch" only introduces an anchored or ranked entity.
        each = False
        for k, token in enumerate(self.t):
            if token in ("each", "every") and not self.used[k]:
                require(k + 1 < self.n and self.t[k + 1] == "@entity")
                require(self.qual is not None or rank is not None)
                self.take([k])
                each = True

        # Parent conditions: released regions and each parent's own amount.
        base = _Parts()
        self.parent_numbers = []
        for run in self.runs:
            if run.kind == "region":
                require(run.cue in ("", *_WEAK) and run.joiner != "and")
                base.parent.append((run.start, run.pred()))
        for x in g.numbers:
            hint, at = self._hint(x)
            if hint == "budget":
                require(self.related)
                if at >= 0:
                    self.take([at])
                base.parent.append((x.index, [x.op, "budget", x.value]))
                self.parent_numbers.append(x)

        # Subtraction of a second side, or of each parent's own amount.
        minus_at, minus_budget = -1, False
        for k, token in enumerate(self.t):
            if token in ("minus", "less") and not self.used[k] and not self.in_qual(k):
                require(minus_at < 0 and self.clause[k] == hc and k > noun)
                require(measure in ("cents", "units") and rank is None)
                minus_at = k
                self.take([k])
                j = k + 1
                while j < self.n and self.t[j] in ("the", "their", "its", "total"):
                    j += 1
                if j < self.n and self.t[j] == "@budget":
                    require(self.related and measure == "cents")
                    self.take([j])
                    minus_budget = True
                for m in range(k + 1, self.n):
                    if self.t[m] == self.t[noun] and self.clause[m] == hc:
                        self.take([m])

        # Every value and per-event number outside the qualifying clause, by position.
        items: list[tuple[int, object, bool]] = []  # position, predicate, pooled by "and"
        sides: set[tuple[bool, str]] = set()
        for run in self.runs:
            if run.kind == "region" or self.in_qual(run.start):
                continue
            # Two separate values of one kind on one side would test one row twice.
            side = (minus_at >= 0 and self.clause[run.start] == hc and run.start > minus_at, run.kind)
            require(side not in sides)
            sides.add(side)
            if measure in ("entities", "areas", "days", "budget"):
                # Counting objects: "not at X" over a history would be a universal test.
                require(run.cue in ("", *_OBJECT_NEGATIONS))
            elif run.cue:
                require(run.cue in _WEAK or run.cue in ("no", "without"))
            items.append((run.start, run.pred(), run.joiner == "and"))
        for x in g.numbers:
            if x in self.parent_numbers or self.in_qual(x.index):
                continue
            hint, at = self._hint(x)
            require(hint in ("cents", "units"))
            if at >= 0:
                self.take([at])
            items.append((x.index, [x.op, hint, x.value], False))
        for _, _, pooled in items:
            require(not pooled or measure in ("rows", "units", "cents"))

        # Tests from the qualifying clause, group by group.
        choices: list[list[_Parts]] = []
        ranked_in_qual = False
        if self.qual is not None:
            for lo, hi in self._groups(self.qual[1], self.qual[2]):
                if rank is not None and lo <= rank[0] < hi:
                    ranked_in_qual = True
                    continue
                options = self._group(lo, hi)
                choices.append([_Parts(tests=[(lo, t) for t in option]) for option in options])
        has_tests = any(p.tests for c in choices for p in c)
        # A bare "no events" is only a test of an anchored entity.
        require(all(self.in_qual(b[0]) for b in self.bare))
        if ranked_in_qual:
            require(not has_tests and not self.bare)
            require(not [x for x in g.numbers if self.in_qual(x.index) and x not in self.parent_numbers])

        if rank is not None:
            k, rnoun, day, first = rank
            require(not has_tests and minus_at < 0)
            require(not day or not items)
            qual_runs = [r for r in self.runs if self.in_qual(r.start) and r.kind != "region"]
            require(ranked_in_qual or not qual_runs)
            for run in qual_runs:
                require(k < run.start and not run.cue and run.joiner != "and")
                if run.start < rnoun:
                    base.pre.append((run.start, run.pred()))
                else:
                    require(set(self._between(rnoun, run.start)) <= _ATTACH)
                    base.post.append((run.start, run.pred()))
            for pos, pred, _ in items:
                if k < pos < rnoun:
                    base.pre.append((pos, pred))
                elif (
                    pos > rnoun
                    and self.clause[pos] == self.clause[rnoun]
                    and set(self._between(rnoun, pos)) <= _ATTACH
                ):
                    base.post.append((pos, pred))
                elif self.clause[pos] < hc or (self.clause[pos] == hc and pos < head):
                    base.pre.append((pos, pred))
                else:
                    choices.append([_Parts(pre=[(pos, pred)]), _Parts(post=[(pos, pred)])])
        else:
            taken: set[int] = set()
            if minus_at >= 0 and not minus_budget:
                # The subtracted side owns the values up to its own noun. A value
                # after that noun restricts that side alone or both sides.
                right = [(p, v) for p, v, _ in items if self.clause[p] == hc and p > minus_at]
                require(bool(right))
                cut = next((m for m in range(right[0][0], self.n) if self.t[m] == "@event"), self.n)
                base.right += [(p, v) for p, v in right if p <= cut]
                later = [(p, v) for p, v in right if p > cut]
                if later:
                    choices.append([_Parts(right=later), _Parts(row=later)])
                taken = {p for p, _ in right}
            for pos, pred, _ in items:
                if pos in taken:
                    continue
                c = self.clause[pos]
                if c < hc or (c == hc and pos < head):
                    base.row.append((pos, pred))
                elif c == hc or not has_tests:
                    base.focus.append((pos, pred))
                else:
                    choices.append([_Parts(row=[(pos, pred)]), _Parts(focus=[(pos, pred)])])

        self._covered()
        count = 1
        for c in choices:
            count *= len(c)
        require(count <= MAX_SPECS)
        out: list[Spec] = []
        for combo in product(*choices):
            parts = base
            for p in combo:
                parts = parts.merged(p)
            out.append(self._spec(parts, measure, rank, original, each, minus_at >= 0, minus_budget))
        return out

    def _between(self, a: int, b: int) -> list[str]:
        return [self.t[m] for m in range(a + 1, b) if m not in self.ops]

    def _covered(self) -> None:
        for k, token in enumerate(self.t):
            if (
                self.used[k]
                or token in PUNCT
                or token in NEUTRAL
                or token in _NOUNS
                or token in self.g.labels
            ):
                continue
            raise ValueError("Ungrounded word")

    def _spec(self, p: _Parts, measure, rank, original, each, minus, minus_budget) -> Spec:
        tests = tuple(t for _, t in sorted(p.tests, key=lambda x: x[0]))
        row, focus = _ordered(p.row), _ordered(p.focus)
        if not tests and rank is None and not minus:
            # Without a qualification every condition restricts the same rows.
            row, focus = conj(row, focus), None
        if measure in ("entities", "budget") and focus is not None:
            tests, focus = (*tests, Test("count", focus, "ge", 1)), None
        require(not each or bool(tests) or rank is not None)
        # "all their treatments" reports every row of a qualifying entity.
        require(not original or focus is None)
        ranked = None
        if rank is not None:
            ranked = Rank(first=rank[3], pre=conj(row, _ordered(p.pre)), post=conj(_ordered(p.post), focus))
            row = focus = None
        right = _ordered(p.right)
        require(not minus or minus_budget or right is not None)
        return Spec(
            measure=measure,
            row=row,
            focus=focus,
            tests=tests,
            rank=ranked,
            minus=right,
            minus_budget=minus_budget,
            parent=_ordered(p.parent),
            include_empty=self.g.include_empty,
        )


def specs(g: Ground, related: bool) -> list[Spec]:
    """Every reading the wording leaves open, in a fixed order. Raises on any doubt."""
    found = _Graph(g, related).build()
    out: list[Spec] = []
    for spec in found:
        if spec not in out:
            out.append(spec)
    return out
