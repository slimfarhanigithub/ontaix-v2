"""The content of a question as evidence items, read without sentence patterns.

The main content of a question (everything that is no clarification) is scanned for what it
contains, wherever it stands:

    conditions   a state or a choice of states, a place, a parent region, the flag, a weekday, a
                 day or a window of days; each with its own negation word when it has one
    bounds       a number with its comparison words and what it measures: a field, a unit, a
                 count of rows or of days, or a total named before
    heads        what is counted or summed: "how many checks", "the net cost", "count the checks"
    cues         a grouping ("for each station", "per network"), an extreme, a difference, a first
                 and a last day

Only three things are local: a comparison stands directly beside its number, a negation word
stands directly before what it negates, and a condition written inside a bound ("at least one
Leak check") belongs to that bound. Everything else is found anywhere in its sentence.

Every word must be accounted for. A word is evidence, or it stands in the closed list of general
words below, or it is residual. One residual word refuses the question: the reader never skips a
word it does not know. That list is where safety lives, so it holds only words that cannot change
a calculation: articles, prepositions, forms of "be", "have" and "do", polite instruction verbs,
and verbs that only say that a row exists ("made", "recorded", "logged"). Words of order, time,
repetition, comparison, quantification, negation or arithmetic are never in it; each is either a
cue that a plan must use, or it is residual ("consecutive", "median", "same", "both", "within").
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_evidence_notes import MAX, MIN
from trial.span_evidence_terms import ROWID, WDAY, WINDOW, P
from trial.span_staged_terms import (
    AREA,
    AREAN,
    BAD,
    BUDGET,
    CENTS,
    DATE,
    DAY,
    ENT,
    FLAG,
    FLAGADJ,
    GROUPADJ,
    ITEM,
    NUM,
    OPENED,
    REGIONN,
    ROW,
    STATE,
    STATUS,
    UNITS,
    UNITW,
    WORD,
    ZONE,
    Terms,
    Tok,
)

GENERAL = frozenset(
    """
    the a an of in at on for to by with from as is are was were be been being am has have had
    having do does did done it its they them their there this that these those whose
    what while and but so then also please me us we our i you your give tell show
    report return find compute calculate determine work out take consider look looking using use
    given let answer result figure value data dataset set table across over among amongst during
    throughout any single individual whole entire full complete made performed carried recorded
    logged dated booked took taken place happened occurred occur occurring fell fall falls falling
    make makes making record records recording log logs logging perform performs performing happen
    happens happening
    registered covered covering involving involved carry carries carrying bear bears bearing values
    went go goes going found finding showed noted listed reported identified revealed
    marked tagged labelled labeled end ends ended ending
    coded classed classified showing shows calendar day days date dates kept keep keeping
    qualifying remaining number count counting counted counts total up
    """.split()
)
_STAGE = frozenset(
    "first firstly second secondly third thirdly fourth then next finally lastly afterwards".split()
)
_NOT = frozenset(
    "not non except excluding exclude excluded besides ignoring ignore isn't aren't wasn't weren't".split()
)
_NONE = frozenset("no without zero".split())
_FLAG_NOT = _NOT | _NONE | frozenset({"lacking", "lacks", "lack"})
_BACK = frozenset("the a an any as of with in at on those these its their such is are was were".split())
_SUMS = frozenset(
    """
    total totals totalling totaling sum sums summed summing net combined altogether overall
    cumulative aggregate together add adds added adding
    """.split()
)
_REFS = frozenset("total totals sum count number tally balance figure amount result net".split())
_FIRST = frozenset("first earliest oldest initial".split())
_LAST = frozenset("last latest final newest".split())
_DIFF = frozenset("difference gap spread range apart minus".split())
_SPAN_WORDS = frozenset(
    "between span spans period interval stretch duration length elapsed passed lie lies".split()
)
_DISTINCT = frozenset("different distinct separate unique".split())
_ALL_AFTER = frozenset("where when whose which that if have has had are were is was with".split())
_ONLY_AFTER = frozenset(
    """
    have has had with contain contains containing having are is were was received got include
    includes
    """.split()
)
_ASK_SKIP = frozenset(
    """
    of the those these such kept remaining qualifying whole calendar separate distinct different
    unique individual total more in all full complete
    """.split()
)
_EACH_SKIP = frozenset("of the single individual one all distinct separate those these".split())
_PRE = sorted(
    {
        ("at", "least"): "ge",
        ("no", "fewer", "than"): "ge",
        ("no", "less", "than"): "ge",
        ("not", "fewer", "than"): "ge",
        ("not", "less", "than"): "ge",
        ("a", "minimum", "of"): "ge",
        ("minimum", "of"): "ge",
        ("not", "below"): "ge",
        ("not", "under"): "ge",
        ("greater", "than", "or", "equal", "to"): "ge",
        ("more", "than", "or", "equal", "to"): "ge",
        ("equal", "to", "or", "greater", "than"): "ge",
        ("equal", "to", "or", "more", "than"): "ge",
        ("at", "or", "above"): "ge",
        ("at", "or", "over"): "ge",
        ("no", "lower", "than"): "ge",
        ("not", "lower", "than"): "ge",
        ("no", "smaller", "than"): "ge",
        ("no", "shorter", "than"): "ge",
        (">=",): "ge",
        ("more", "than"): "gt",
        ("greater", "than"): "gt",
        ("higher", "than"): "gt",
        ("larger", "than"): "gt",
        ("bigger", "than"): "gt",
        ("longer", "than"): "gt",
        ("over",): "gt",
        ("above",): "gt",
        ("exceeding",): "gt",
        ("exceeds",): "gt",
        ("exceed",): "gt",
        ("exceeded",): "gt",
        ("beyond",): "gt",
        ("in", "excess", "of"): "gt",
        (">",): "gt",
        ("at", "most"): "le",
        ("no", "more", "than"): "le",
        ("not", "more", "than"): "le",
        ("up", "to"): "le",
        ("a", "maximum", "of"): "le",
        ("maximum", "of"): "le",
        ("no", "greater", "than"): "le",
        ("no", "higher", "than"): "le",
        ("not", "exceeding"): "le",
        ("not", "above"): "le",
        ("not", "over"): "le",
        ("less", "than", "or", "equal", "to"): "le",
        ("fewer", "than", "or", "equal", "to"): "le",
        ("equal", "to", "or", "less", "than"): "le",
        ("equal", "to", "or", "fewer", "than"): "le",
        ("at", "or", "below"): "le",
        ("at", "or", "under"): "le",
        ("no", "longer", "than"): "le",
        ("no", "larger", "than"): "le",
        ("no", "bigger", "than"): "le",
        ("<=",): "le",
        ("fewer", "than"): "lt",
        ("less", "than"): "lt",
        ("lower", "than"): "lt",
        ("smaller", "than"): "lt",
        ("shorter", "than"): "lt",
        ("below",): "lt",
        ("under",): "lt",
        ("<",): "lt",
        ("exactly",): "eq",
        ("precisely",): "eq",
        ("equal", "to"): "eq",
        ("equals",): "eq",
        ("=",): "eq",
    }.items(),
    key=lambda kv: -len(kv[0]),
)
_POST = {
    ("or", "more"): "ge",
    ("or", "above"): "ge",
    ("or", "greater"): "ge",
    ("or", "higher"): "ge",
    ("or", "over"): "ge",
    ("or", "longer"): "ge",
    ("and", "above"): "ge",
    ("and", "over"): "ge",
    ("or", "larger"): "ge",
    ("or", "bigger"): "ge",
    ("and", "more"): "ge",
    ("and", "higher"): "ge",
    ("or", "smaller"): "le",
    ("and", "below"): "le",
    ("and", "under"): "le",
    ("and", "fewer"): "le",
    ("or", "fewer"): "le",
    ("or", "less"): "le",
    ("or", "below"): "le",
    ("or", "under"): "le",
    ("or", "lower"): "le",
    ("or", "shorter"): "le",
}
_DATE_PRE = sorted(
    {
        ("on", "or", "after"): ("ge", False),
        ("on", "or", "before"): ("le", False),
        ("no", "later", "than"): ("le", False),
        ("not", "later", "than"): ("le", False),
        ("no", "earlier", "than"): ("ge", False),
        ("not", "earlier", "than"): ("ge", False),
        ("up", "to", "and", "including"): ("le", False),
        ("later", "than"): ("gt", False),
        ("earlier", "than"): ("lt", False),
        ("prior", "to"): ("lt", False),
        ("after",): ("gt", False),
        ("before",): ("lt", False),
        ("on",): ("eq", False),
        ("through",): ("le", False),
        ("since",): ("ge", True),
        ("from",): ("ge", True),
        ("until",): ("le", True),
        ("till",): ("le", True),
        ("by",): ("le", True),
    }.items(),
    key=lambda kv: -len(kv[0]),
)
_FIELDS = {UNITS: "units", CENTS: "cents", BUDGET: "budget"}
# A value written as a word of sign: the comparison with zero it states.
_SIGNED = {
    "negative": "lt",
    "positive": "gt",
    "non-negative": "ge",
    "nonnegative": "ge",
    "non-positive": "le",
    "nonpositive": "le",
    "non-zero": "ne",
    "nonzero": "ne",
}
_TOTALS = frozenset("total totals sum net balance".split())
_BEING = frozenset("is are was were be being comes come stays stay remains remain turns".split())
# A noun that names a bound stated once and pointed back to: "under this limit".
_ANCHORS = frozenset("limit threshold cutoff cut-off cap ceiling bar mark benchmark level".split())
_SET_AS = frozenset("is are was were of at to as set marked being equals equal with value".split())
_YES = frozenset("yes true y checked ticked".split())
_NO = frozenset("no false n unchecked".split())
_SAID = frozenset(
    """
    marked flagged tagged labelled labeled set recorded listed classed coded shown noted reported
    """.split()
)
# Verbs of having between a negation and the marker it negates: "does not carry the marker".
_BORNE = frozenset("carry carries carrying carried bear bears bearing have has had having".split())
_HAD = frozenset(
    """
    had has have been got received recorded logged shown seen reached single one even ever at any time
    """.split()
)
_NEXT = frozenset("consecutive successive adjacent neighbouring neighboring".split())
# Verbs that open a stage after "first" or "then": the word before them is no cue of order.
_STAGE_VERBS = frozenset(
    """
    count take find for keep work compute calculate determine add look consider identify get group
    restrict select pick choose tally list
    """.split()
)
_OWN = frozenset("their its the own respective his her that".split())
_ROW_WORDS = frozenset("ones one results result outcomes outcome rows row".split())
_PERIODS = frozenset("year month quarter period window".split())
# The comparatives of a choice between two: "which has the higher total, A or B".
_COMPARED = frozenset("higher larger greater bigger more lower smaller fewer less".split())
# Words between the parent's own day and the conditions on it: "requested on a Saturday or a
# Sunday between 1 January and 31 March", "whose request day falls in March 2025".
_TO_DAY = frozenset(
    """
    on in during between from within a an the and or calendar of is was were are been being falls
    fell fall
    """.split()
)


def stem(word: str) -> str:
    """A word without its ending of a verb or a plural: "requested" and "requests" give "request"."""
    for ending in ("ing", "ed", "es", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 4:
            return word[: -len(ending)]
    return word


def parent_stem(r: Release) -> str:
    """The stem of the first word of the parent's day field ("request" of request_day), or "" on
    a release without a parent."""
    if not isinstance(r, RelatedRelease):
        return ""
    return stem(r.parent_fields[1].casefold().split("_")[0])


@dataclass
class Cond:
    """One row condition and where it stands. `owner` is the bound it is written inside."""

    kind: str  # states, no_states, areas, zones, flag, weekdays, days, pdays, pweekdays
    value: object
    sentence: int
    owner: int | None = None
    joined: bool = False  # states joined by "and"
    open: bool = False  # a day bound whose end is not stated to count or not
    at: int = -1  # the position of its first token


@dataclass
class Bound:
    """A number with its comparison and what it measures."""

    op: str
    n: int
    target: str  # rows, days, units, cents, budget, ref or entities
    unit: str | None
    summed: bool
    refers: bool
    sentence: int


@dataclass
class Versus:
    """Two quantities of one entity compared with each other. A side is ("rows", index of its
    condition), ("sum", field), ("ref",) for the quantity defined before, or ("budget",)."""

    op: str
    left: tuple
    right: tuple
    sentence: int
    conds: list[int] = field(default_factory=list)  # conditions written for both sides


@dataclass
class Head:
    """What is counted or summed."""

    kind: str  # rows, entities, days, sum, areas or regions
    field: str | None
    sentence: int
    asked: bool
    kept: bool = False
    refers: bool = False
    stated: bool = True  # a sum: a word of totalling or a unit names it, not a bare field name
    at: int = -1  # the position of its first token
    unit: bool = False  # a sum named by its unit alone: "how many cents"


@dataclass
class Items:
    conds: list[Cond] = field(default_factory=list)
    bounds: list[Bound] = field(default_factory=list)
    heads: list[Head] = field(default_factory=list)
    each: set[str] = field(default_factory=set)
    extremes: set[str] = field(default_factory=set)
    diff: bool = False
    first: bool = False
    last: bool = False
    nouns: set[str] = field(default_factory=set)
    cued: set[int] = field(default_factory=set)  # sentences that hold a head, a bound or a cue
    units: set[str] = field(default_factory=set)  # a unit the answer is asked in: "in cents"
    residual: list[str] = field(default_factory=list)
    next: bool = False  # days that follow one another: "between consecutive check days"
    top: str | None = None  # the group one extreme selects: "the wing with the most", "that wing"
    top_at: tuple[int, int] = (0, 0)  # the clause of that extreme
    residual_at: list[int] = field(default_factory=list)  # positions of the residual words
    its: bool = False  # the asked rows are those "of its", of a group chosen before
    versus: list[Versus] = field(default_factory=list)
    lead: bool = False  # the largest over the second largest: "its lead over the second"


def scan(toks: list[tuple[Tok, int]], r: Release) -> Items:
    """The evidence items of the main content: tokens with their sentence numbers."""
    return _Scan(toks, r).run()


class _Scan:
    def __init__(self, toks: list[tuple[Tok, int]], r: Release):
        self.t = [t for t, _ in toks]
        self.s = [s for _, s in toks]
        self.n = len(self.t)
        self.used = [False] * self.n
        self.cond_at: dict[int, int] = {}
        self.out = Items()
        self.terms = Terms(r)
        self.areas = len(self.terms.event.permitted_areas)
        self.zones = len(r.permitted_zones) if isinstance(r, RelatedRelease) else 0
        self.all_areas = frozenset(self.terms.event.permitted_areas)
        self.extreme_at: list[int] = []
        self.parent = parent_stem(r)

    def w(self, i: int, *texts: str) -> bool:
        return 0 <= i < self.n and self.t[i].kind == WORD and self.t[i].text in texts

    def text(self, i: int) -> str | None:
        if not 0 <= i < self.n or self.t[i].kind not in (WORD, P):
            return None
        return self.t[i].text

    def phrase(self, i: int, words: tuple[str, ...]) -> bool:
        return all(self.text(i + k) == x for k, x in enumerate(words))

    def number(self, i: int) -> int | None:
        if not 0 <= i < self.n:
            return None
        t = self.t[i]
        if t.kind == NUM and isinstance(t.value, int):
            return t.value
        if t.kind == WORD and isinstance(t.value, int):
            return t.value
        return None

    def take(self, *indices: int) -> None:
        for i in indices:
            self.used[i] = True

    def clause(self, i: int) -> tuple[int, int]:
        a = i
        while a > 0 and self.t[a - 1].kind != P and self.s[a - 1] == self.s[i]:
            a -= 1
        b = i
        while b + 1 < self.n and self.t[b + 1].kind != P and self.s[b + 1] == self.s[i]:
            b += 1
        return a, b + 1

    def sentence(self, i: int) -> range:
        a = i
        while a > 0 and self.s[a - 1] == self.s[i]:
            a -= 1
        b = i
        while b + 1 < self.n and self.s[b + 1] == self.s[i]:
            b += 1
        return range(a, b + 1)

    def negation(self, i: int, words: frozenset[str]) -> int | None:
        """The index of a negation word that stands directly before position i, if any."""
        k = i - 1
        steps = 0
        while k >= 0 and steps < 4 and self.s[k] == self.s[i] and self.t[k].kind != P:
            t = self.t[k]
            if t.kind == WORD and t.text in words and not self.used[k]:
                return k
            if t.kind == WORD and t.text == "than" and self.w(k - 1, "other"):
                return k
            if t.kind == WORD and t.text == "from" and self.w(k - 1, "apart"):
                return k
            if not ((t.kind == WORD and t.text in _BACK) or t.kind in (STATUS, AREAN, REGIONN, DAY, FLAGADJ)):
                return None
            k -= 1
            steps += 1
        return None

    def add_cond(self, cond: Cond, *indices: int) -> int:
        cond.at = min(indices)
        self.out.conds.append(cond)
        for i in indices:
            self.cond_at[i] = len(self.out.conds) - 1
        self.take(*indices)
        return len(self.out.conds) - 1

    def run(self) -> Items:
        self.stages()
        self.values()
        self.flags()
        self.dates()
        self.which()
        self.parented()
        self.anchored()
        self.bounds()
        self.signed()
        self.versus()
        self.again()
        self.cues()
        self.chosen()
        self.rest()
        return self.out

    def stages(self) -> None:
        for i in range(self.n):
            opens = i == 0 or self.s[i - 1] != self.s[i]
            # A clause opening inside a sentence: "For each work order, first add up ...".
            inside = not opens and self.t[i - 1].kind == P and self.t[i - 1].text in ",:;"
            if not opens and not inside:
                continue
            after = self.t[i + 1] if i + 1 < self.n and self.s[i + 1] == self.s[i] else None
            if opens and self.w(i, *_STAGE) and after is not None and after.kind == P and after.text in ",:":
                self.take(i)
            elif self.w(i, *_STAGE) and self.w(i + 1, *_SUMS, *_STAGE_VERBS):
                self.take(i)  # "First total the ...": the word opens a stage
            elif self.w(i, "step") and after is not None and after.kind == NUM:
                self.take(i, i + 1)

    def values(self) -> None:
        i = 0
        while i < self.n:
            t = self.t[i]
            if t.kind not in (STATE, AREA, ZONE, WDAY) or self.used[i]:
                i += 1
                continue
            members, joined, j = [i], False, i
            while True:
                k = j + 1
                seps: list[int] = []
                while (
                    k < self.n
                    and self.s[k] == self.s[i]
                    and (
                        (self.t[k].kind == P and self.t[k].text == ",") or self.w(k, "or", "and", "a", "the")
                    )
                ):
                    seps.append(k)
                    k += 1
                if seps and k < self.n and self.s[k] == self.s[i] and self.t[k].kind == t.kind:
                    if all(self.w(x, "a", "the") for x in seps):
                        break
                    joined = joined or any(self.w(x, "and") for x in seps)
                    self.take(*seps)
                    members.append(k)
                    j = k
                else:
                    break
            self.value(members, joined)
            i = j + 1

    def value(self, members: list[int], joined: bool) -> None:
        i = members[0]
        kind = self.t[i].kind
        s = self.s[i]
        if kind == WDAY:
            days: frozenset[int] = frozenset().union(*(self.t[m].value for m in members))  # type: ignore[arg-type]
            neg = self.negation(i, _NOT)
            if neg is not None:
                self.take(neg)
                days = frozenset(range(1, 8)) - days
            self.add_cond(Cond("weekdays", days, s), *members)
            return
        found = frozenset(str(self.t[m].value) for m in members)
        none = self.negation(i, _NONE)
        if none is not None and self.follows_item(members[-1]):
            # "no Fixed treatments": the entity has none of them.
            cond = self.add_cond(Cond("states" if kind == STATE else self.place(kind), found, s), *members)
            self.take(none)
            self.pronoun(members[-1])
            self.absent(cond, s)
            return
        never = self.never(i)
        if never is not None and kind == STATE:
            # "never had a Returned movement", "never Held": the entity has none of them.
            cond = self.add_cond(Cond("states", found, s), *members)
            self.take(*range(never, i))
            self.pronoun(members[-1])
            self.absent(cond, s)
            return
        self.pronoun(members[-1])
        neg = self.negation(i, _NOT)
        if neg is not None:
            self.take(neg)
            if self.w(neg, "than") or self.w(neg, "from"):
                self.take(neg - 1)
        if kind == STATE:
            self.add_cond(
                Cond("no_states" if neg is not None else "states", found, s, joined=joined), *members
            )
        elif kind == AREA:
            if neg is not None:
                found = self.all_areas - found
            if found == self.all_areas and neg is None:
                self.take(*members)  # every permitted place: the whole population
            else:
                self.add_cond(Cond("areas", found, s), *members)
        else:
            if neg is not None:
                self.out.residual.append("not")
            if len(found) == self.zones:
                self.take(*members)
            else:
                self.add_cond(Cond("zones", found, s), *members)

    @staticmethod
    def place(kind: str) -> str:
        return "areas" if kind == AREA else "zones"

    def follows_item(self, i: int) -> bool:
        k = i + 1
        while k < self.n and self.s[k] == self.s[i] and (self.w(k, "such") or self.t[k].kind == FLAGADJ):
            k += 1
        if k < self.n and self.s[k] == self.s[i] and self.w(k, "one", "ones"):
            return True
        return k < self.n and self.s[k] == self.s[i] and self.t[k].kind in (ITEM, ROW)

    def pronoun(self, i: int) -> None:
        """ "a Returned one": "one" directly after a state stands for the row noun."""
        if self.w(i + 1, "one", "ones") and self.s[i + 1] == self.s[i]:
            self.take(i + 1)
            self.out.nouns.add(ITEM)

    def never(self, i: int) -> int | None:
        """The index of "never" where it stands before position i over words of having only."""
        k = i - 1
        steps = 0
        while k >= 0 and steps < 6 and self.s[k] == self.s[i] and self.t[k].kind == WORD:
            text = self.t[k].text
            if text == "never" and not self.used[k]:
                return k
            if text not in _BACK and text not in _HAD:
                return None
            k -= 1
            steps += 1
        return None

    def absent(self, cond: int | None, s: int) -> None:
        """A bound of no row at all: "no Fixed treatments", "without any operations"."""
        self.out.bounds.append(Bound("eq", 0, "rows", None, False, False, s))
        if cond is not None:
            self.out.conds[cond].owner = len(self.out.bounds) - 1
        self.out.nouns.add(ITEM)
        self.out.cued.add(s)

    def flags(self) -> None:
        for i, t in enumerate(self.t):
            if t.kind not in (FLAG, FLAGADJ) or self.used[i]:
                continue
            none = self.negation(i, _NONE)
            if t.kind == FLAGADJ and none is not None and self.follows_item(i):
                self.take(none)
                self.absent(self.add_cond(Cond("flag", True, self.s[i]), i), self.s[i])
                continue
            neg = self.negation(i, _FLAG_NOT)
            if neg is None:
                neg = self.said_not(i)
            if neg is not None:
                self.take(neg)
            self.add_cond(Cond("flag", (neg is None) == self.flag_value(i), self.s[i]), i)
        for i in range(self.n):
            if self.used[i] or not self.w(i, *_NONE):
                continue
            k = i + 1
            while self.w(k, "any", "such", "of", "its", "their"):
                k += 1
            if k < self.n and self.s[k] == self.s[i] and self.t[k].kind in (ITEM, ROW) and not self.used[k]:
                self.take(*range(i, k + 1))
                self.absent(None, self.s[i])

    def said_not(self, i: int) -> int | None:
        """A negation word before a flag over a participle or a verb of having: "not marked as
        unverified", "does not carry the exact hold marker"."""
        k = i - 1
        steps = 0
        while k >= 0 and steps < 5 and self.s[k] == self.s[i] and self.t[k].kind == WORD:
            text = self.t[k].text
            if text in _FLAG_NOT and not self.used[k]:
                return k
            if text not in _BACK and text not in _SAID and text not in _BORNE:
                return None
            k -= 1
            steps += 1
        return None

    def flag_value(self, i: int) -> bool:
        """The value written after a flag: "recheck needed set to yes", "unverified = false".
        True when none is written."""
        k = i + 1
        while k < self.n and self.s[k] == self.s[i] and (self.w(k, *_SET_AS) or self.text(k) == "="):
            k += 1
        if k < self.n and self.s[k] == self.s[i] and self.w(k, *_YES, *_NO):
            value = self.t[k].text in _YES
            self.take(*range(i + 1, k + 1))
            return value
        return True

    def joins(self, before: int, start: int) -> bool:
        """Whether only "and" or "but" stands between a day and the next comparison."""
        between = range(before + 1, start)
        return (
            self.s[before] == self.s[start]
            and len(between) >= 1
            and all(self.w(k, "and", "but") for k in between)
            and self.cond_at.get(before) == len(self.out.conds) - 1
        )

    def dates(self) -> None:
        singles: list[int] = []
        for i, t in enumerate(self.t):
            if self.used[i]:
                continue
            if t.kind == WINDOW:
                if not isinstance(t.value, tuple):
                    self.out.residual.append(t.text)
                    continue
                a, b = t.value
                same = (("ge", a), ("le", b))
                if t.text == "year-of" and any(c.kind == "days" and c.value == same for c in self.out.conds):
                    # "its 2025 treatments" beside "in 2025": the year of the question, named again.
                    self.take(i)
                    continue
                self.add_cond(Cond("days", (("ge", a), ("le", b)), self.s[i]), i)
                continue
            if t.kind != DATE:
                continue
            j = None
            link = i + 1
            if self.w(link, "to", "through", "until", "till", "and") or self.text(link) == "-":
                j = link + 1
            elif self.phrase(link, ("up", "to", "and", "including")):
                j = link + 4
            elif self.phrase(link, ("up", "to")):
                j = link + 2
            if j is not None and j < self.n and self.t[j].kind == DATE and self.s[j] == self.s[i]:
                between = self.w(i - 1, "between")
                if self.w(i - 1, "from", "between"):
                    self.take(i - 1)
                if between != self.w(link, "and"):
                    self.out.residual.append("and")
                ops = (("ge", str(t.value)), ("le", str(self.t[j].value)))
                self.add_cond(Cond("days", ops, self.s[i], open=between), *range(i, j + 1))
                continue
            for words, (op, loose) in _DATE_PRE:
                if self.phrase(i - len(words), words):
                    start = i - len(words)
                    self.take(*range(start, i))
                    if op in ("gt", "lt") and self.w(start - 1, "strictly"):
                        self.take(start - 1)
                    one = ((op, str(t.value)),)
                    last = self.out.conds[-1] if self.out.conds else None
                    if singles and last is not None and self.joins(singles[-1], start) and last.owner is None:
                        # "on or after D and before E": one window.
                        last.value = (*last.value, *one)  # type: ignore[misc]
                        last.open = last.open or loose
                        self.cond_at[i] = len(self.out.conds) - 1
                        self.take(i)
                    else:
                        self.add_cond(Cond("days", one, self.s[i], open=loose), i)
                    singles.append(i)
                    break
            else:
                self.out.residual.append("a day without a comparison")
                self.take(i)

    def which(self) -> None:
        """Two places offered as the two sides of one comparison: "which dye house has the higher
        total, Amber or Madder?". The choice of two becomes two conditions, the sides of a
        difference; "which" and the comparative are taken. What number is asked comes from the
        rest of the question."""
        for i in range(self.n):
            if self.used[i] or not self.w(i, "which"):
                continue
            span = [k for k in self.sentence(i) if k > i]
            word = next((k for k in span if self.w(k, *_COMPARED) and not self.used[k]), None)
            if word is None:
                continue
            index = next(
                (
                    self.cond_at[k]
                    for k in span
                    if k > word
                    and k in self.cond_at
                    and self.out.conds[self.cond_at[k]].kind in ("areas", "zones")
                    and self.out.conds[self.cond_at[k]].owner is None
                ),
                None,
            )
            if index is None:
                continue
            cond = self.out.conds[index]
            members = [k for k in span if self.cond_at.get(k) == index and self.t[k].kind in (AREA, ZONE)]
            values = [str(self.t[k].value) for k in members]
            if cond.joined or len(members) != 2 or len(set(values)) != 2:
                continue
            first, second = members
            cond.value = frozenset({values[0]})
            self.out.conds.append(Cond(cond.kind, frozenset({values[1]}), cond.sentence, at=second))
            self.cond_at[second] = len(self.out.conds) - 1
            self.take(i, word)

    def parented(self) -> None:
        """The conditions on a day that directly follow the parent's own day are conditions on
        that day, not on the row day: "work orders requested on a Saturday between 1 January and
        31 March", "with a request day in March 2025". The word of the parent's day is taken."""
        if not self.parent or len(self.parent) < 3:
            return
        for i, t in enumerate(self.t):
            if self.used[i]:
                continue
            if not (t.kind == OPENED or (t.kind == WORD and stem(t.text) == self.parent)):
                continue
            found: list[int] = []
            k = i + 1
            while k < self.n and self.s[k] == self.s[i]:
                index = self.cond_at.get(k)
                if index is not None:
                    cond = self.out.conds[index]
                    if cond.kind not in ("days", "weekdays") or cond.owner is not None:
                        break
                    if index not in found:
                        found.append(index)
                elif not self.w(k, *_TO_DAY):
                    break
                k += 1
            if not found:
                continue
            for index in found:
                cond = self.out.conds[index]
                cond.kind = "pdays" if cond.kind == "days" else "pweekdays"
            self.take(i)

    def bounds(self) -> None:
        for i in range(self.n):
            n = self.number(i)
            if n is None or self.used[i]:
                continue
            found = None
            start = i
            before = i
            if self.w(i - 1, "of") and self.w(i - 2, *_ANCHORS):
                # "under a limit of 500": the noun only names the bound.
                before = i - 3 if self.w(i - 3, "a", "the", "this", "that") else i - 2
            for words, op in _PRE:
                first = before - len(words)
                if self.phrase(first, words) and not any(self.used[first:i]):
                    found, start = op, first
                    break
            end = i + 1
            unit_at = None
            if (
                end < self.n
                and self.t[end].kind in (UNITW, UNITS, CENTS, BUDGET)
                and self.s[end] == self.s[i]
            ):
                unit_at = end
                end += 1
            post = None
            post_at = -1
            for k in (i + 1, end):
                words2 = (self.text(k), self.text(k + 1))
                if words2 in _POST and self.s[k] == self.s[i]:
                    post, post_at = _POST[words2], k  # type: ignore[index]
                    break
            if found is None and post is None:
                continue
            if found is not None and post is not None:
                self.out.residual.append("two comparisons on one number")
                continue
            op = found or post
            assert op is not None
            self.take(*range(start, i + 1))
            if self.w(start - 1, "strictly"):
                self.take(start - 1)
            if post is not None:
                self.take(post_at, post_at + 1)
                if post_at == i + 1:
                    end = i + 3
                    if (
                        end < self.n
                        and self.t[end].kind in (UNITW, UNITS, CENTS, BUDGET)
                        and self.s[end] == self.s[i]
                    ):
                        unit_at = end
                        end += 1
                else:
                    end = post_at + 2
            self.bound(i, op, n, start, end, unit_at)

    def bound(self, i: int, op: str, n: int, start: int, end: int, unit_at: int | None) -> None:
        s = self.s[i]
        a, b = self.clause(i)
        summed = any(self.w(k, *_SUMS) for k in range(a, b))
        index = len(self.out.bounds)
        unit = None
        target = None
        refers = False
        if unit_at is not None:
            u = self.t[unit_at]
            unit = str(u.value) if u.kind == UNITW else _FIELDS[u.kind]
            target = unit
            self.take(unit_at)
        else:
            # A count of rows or of days: the noun follows the number, with its own conditions.
            k = end
            inner: list[int] = []
            while k < self.n and self.s[k] == s:
                if k in self.cond_at:
                    inner.append(self.cond_at[k])
                elif self.w(k, "such", "those", "these"):
                    refers = True
                elif not (self.w(k, *_DISTINCT, "calendar", "of", "its", "their", "the", "whole", "full")):
                    break
                k += 1
            if k < self.n and self.s[k] == s and self.t[k].kind in (ITEM, ROW):
                target = "rows"
                self.take(*range(end, k + 1))
                self.out.nouns.add(ITEM)
                m = k + 1
                while m < self.n and self.s[m] == s and self.t[m].kind != P and self.number(m) is None:
                    if m in self.cond_at:
                        inner.append(self.cond_at[m])
                    m += 1
                for c in inner:
                    if self.out.conds[c].owner is None:
                        self.out.conds[c].owner = index
            elif k < self.n and self.s[k] == s and (self.w(k, "days", "day") or self.t[k].kind == DAY):
                target = "days"
                self.take(*range(end, k + 1))
            elif k < self.n and self.s[k] == s and self.t[k].kind == ENT:
                target = "entities"
                refers = False
            else:
                refers = False
        if target is None or (unit_at is not None and self.t[unit_at].kind == UNITW):
            # What the number measures stands before the comparison: a field, or a total.
            named = None
            ref = False
            low = a
            if a >= 2 and self.t[a - 1].kind == P and self.t[a - 1].text == "(" and self.s[a - 2] == s:
                low = self.clause(a - 2)[0]  # the clause a bracketed remark was cut out of
            for k in range(start - 1, low - 1, -1):
                if self.number(k) is not None and self.used[k]:
                    break
                if self.t[k].kind in _FIELDS and not self.used[k]:
                    named = k
                    break
                if self.w(k, *_REFS):
                    ref = True
            if named is not None:
                target = _FIELDS[self.t[named].kind]
                self.take(named)
                for k in range(named + 1, start):
                    # A condition between a field and its comparison belongs to that bound.
                    inside = self.cond_at.get(k)
                    if inside is not None and self.out.conds[inside].owner is None:
                        self.out.conds[inside].owner = index
            elif ref:
                target = "ref"
            if target == "cents" and unit == "cents" and named is None and not ref and self.zones:
                target = None  # a cents unit alone may be the detail amount or the parent amount
        if target is None:
            self.out.residual.append(f"{n} without what it measures")
            self.out.residual_at.append(i)
            return
        if (
            unit is not None
            and target in _FIELDS.values()
            and unit != ("cents" if target == "budget" else target)
        ):
            self.out.residual.append(f"{n} in another unit")
            return
        self.out.bounds.append(Bound(op, n, target, unit, summed or target == "ref", refers, s))
        self.out.cued.add(s)

    def versus(self) -> None:
        """Two quantities of one entity compared: "more Abnormal results than Normal results",
        "a total greater than their own annual fee"."""
        out = self.out
        for i in range(self.n):
            if self.used[i] or not self.w(i, "more", "fewer") or self.w(i - 1, "many", "much"):
                continue
            first = self.state_at(i + 1)
            if first is None:
                continue
            k = self.past_rows(first[1])
            if not self.w(k, "than"):
                continue
            second = self.state_at(k + 1)
            if second is None:
                continue
            end = self.past_rows(second[1])
            self.take(i, k, *range(first[1], k), *range(second[1], end))
            for index, _ in (first, second):
                out.conds[index].owner = -1
            op = "gt" if self.w(i, "more") else "lt"
            out.versus.append(Versus(op, ("rows", first[0]), ("rows", second[0]), self.s[i]))
            out.nouns.add(ITEM)
            out.cued.add(self.s[i])
        for k in range(self.n):
            if self.t[k].kind != BUDGET or self.used[k]:
                continue
            j = k - 1
            while self.w(j, *_OWN):
                j -= 1
            a, _ = self.clause(k)
            for words, op in _PRE:
                start = j + 1 - len(words)
                if start < a or not self.phrase(start, words) or any(self.used[start : j + 1]):
                    continue
                left = None
                named = None
                for x in range(start - 1, a - 1, -1):
                    if self.t[x].kind in (UNITS, CENTS) and not self.used[x]:
                        left, named = ("sum", _FIELDS[self.t[x].kind]), x
                        break
                    if self.w(x, *_REFS):
                        left = ("ref",)
                        break
                if left is None:
                    break
                self.take(*range(start, k + 1))
                if named is not None:
                    self.take(named)
                if self.w(start - 1, "strictly"):
                    self.take(start - 1)
                out.versus.append(Versus(op, left, ("budget",), self.s[k]))
                out.cued.add(self.s[k])
                break

    def state_at(self, k: int) -> tuple[int, int] | None:
        """The condition of one state that starts at k, free of any bound, and where it ends."""
        index = self.cond_at.get(k)
        if index is None:
            return None
        cond = self.out.conds[index]
        single = isinstance(cond.value, frozenset) and len(cond.value) == 1
        if cond.kind != "states" or cond.owner is not None or not single:
            return None
        end = k
        while self.cond_at.get(end) == index:
            end += 1
        return index, end

    def past_rows(self, k: int) -> int:
        """The position behind the words that name the rows of a state: "results", "ones"."""
        while k < self.n and (self.t[k].kind in (ITEM, ROW, STATUS) or self.w(k, *_ROW_WORDS)):
            k += 1
        return k

    def cues(self) -> None:
        out = self.out
        for i, t in enumerate(self.t):
            if self.used[i]:
                continue
            s = self.s[i]
            if t.kind == GROUPADJ:
                out.each.add(str(t.value))
                out.cued.add(s)
                self.take(i)
                continue
            if t.kind != WORD:
                continue
            low = t.text
            if low == "how" and self.w(i + 1, "many", "much"):
                self.asked(i)
            elif low in ("number", "count", "counting", "tally") and not self.used[i]:
                self.counted(i)
            elif low in _SUMS:
                self.summed(i)
            elif low in ("single", "one", "any", "given") and (
                self.w(i + 1, "day") or (self.w(i + 1, "calendar") and self.w(i + 2, "day"))
            ):
                self.each(i)
            elif low in ("each", "every", "per") or (
                low == "by" and i + 1 < self.n and self.t[i + 1].kind in (AREAN, REGIONN)
            ):
                self.each(i)
            elif low == "second" and (self.w(i + 1, *MAX, "place", "placed") or self.w(i + 1, "-")):
                # "the network with the second most", "the dye house in second place".
                out.lead = True
                out.cued.add(s)
                self.take(i)
                if self.w(i + 1, "place", "placed"):
                    self.take(i + 1)
                for k in self.sentence(i):
                    if self.w(k, "lead") and not self.used[k]:
                        self.take(k)
            elif low == "most" and self.w(i + 1, "recent"):
                out.last = True
                out.cued.add(s)
                self.take(i, i + 1)
            elif low in MAX or low in MIN:
                out.extremes.add("max" if low in MAX else "min")
                out.cued.add(s)
                self.take(i)
                self.extreme_at.append(i)
                skip = frozenset({"such"}) | _DISTINCT
                counted = self.noun(i + 1, skip) if low in ("most", "fewest") else None
                if counted is not None and self.t[counted[0]].kind in (ITEM, ROW):
                    # "the most Drift checks": the rows are what the extreme is taken of.
                    out.heads.append(Head("rows", None, s, False, at=i))
                    out.nouns.add(ITEM)
                    self.take(*(k for k in range(i + 1, counted[0]) if self.w(k, *skip)))
            elif low in _NEXT or (low == "next" and self.w(i - 1, "the")):
                out.next = True
                out.cued.add(s)
                self.take(i)
                if self.w(i - 1, "two"):
                    self.take(i - 1)
                if self.w(i + 1, *_DISTINCT):
                    self.take(i + 1)
            elif low in _FIRST or low in _LAST:
                if low in _FIRST:
                    out.first = True
                else:
                    out.last = True
                out.cued.add(s)
                self.take(i)
            elif low in _DIFF:
                out.diff = True
                out.cued.add(s)
                self.take(i)
            elif low in ("exceed", "exceeds", "exceeded"):
                out.diff = True
                out.cued.add(s)
                self.take(i)
            elif low in ("higher", "greater", "larger", "bigger") and self.raised(i):
                out.diff = True
                out.cued.add(s)
            elif low in ("separate", "separates", "separated", "separating"):
                after = self.t[i + 1] if i + 1 < self.n else None
                adjective = after is not None and (
                    after.kind in (ITEM, ROW, ENT, DAY) or self.w(i + 1, "calendar", "days", "day")
                )
                if not adjective:
                    out.diff = True
                    out.cued.add(s)
                    self.take(i)
        # A field that is asked for without a word of totalling: "what was the dye cost of ...".
        for i, t in enumerate(self.t):
            if self.used[i] or t.kind not in _FIELDS:
                continue
            if any(
                self.w(k, "what") or (self.w(k, "how") and self.w(k + 1, "much")) for k in self.sentence(i)
            ):
                out.heads.append(Head("sum", _FIELDS[t.kind], self.s[i], True, stated=False, at=i))
                out.cued.add(self.s[i])
                self.take(i)

    def again(self) -> None:
        """ "that year", "the same period": the one window of days of the question, named again
        in another sentence."""
        windows = [c for c in self.out.conds if c.kind == "days"]
        if len(windows) != 1:
            return
        for i in range(self.n - 1):
            if self.used[i] or self.used[i + 1]:
                continue
            if not (self.w(i, "that", "same") and self.w(i + 1, *_PERIODS)):
                continue
            start = i - 1 if self.w(i - 1, "in", "during", "for", "within", "the") else i
            if start < i and self.w(start, "the") and self.w(start - 1, "in", "during", "for", "within"):
                start -= 1
            self.take(*range(start, i + 2))
            if self.s[i] != windows[0].sentence or windows[0].owner is not None:
                index = self.add_cond(Cond("days", windows[0].value, self.s[i], open=windows[0].open), i)
                beside = [v for v in self.out.versus if v.sentence == self.s[i]]
                if len(beside) == 1:
                    # Directly behind two compared quantities: the window of both.
                    self.out.conds[index].owner = -1
                    beside[0].conds.append(index)

    def anchored(self) -> None:
        """A bound stated once and pointed back to: "The limit is 500 cents." and later "under
        this limit". A stated bound that nothing points back to is residual."""
        found: dict[str, tuple[int, int | None]] = {}
        pointed: set[str] = set()
        for i in range(self.n):
            if self.used[i] or not self.w(i, *_ANCHORS):
                continue
            k = i + 1
            while self.w(k, "is", "of", "at", "was", "being", "set", "to", "equals") or self.text(k) in (
                "=",
                ":",
            ):
                k += 1
            n = self.number(k)
            if n is None or k == i + 1 or self.s[k] != self.s[i] or self.used[k]:
                continue
            unit = k + 1 if k + 1 < self.n and self.s[k + 1] == self.s[i] else None
            if unit is not None and self.t[unit].kind not in (UNITW, UNITS, CENTS, BUDGET):
                unit = None
            noun = self.t[i].text
            if noun in found:
                self.out.residual.append(noun)
                continue
            found[noun] = (k, unit)
            self.take(*range(i, k + 1))
            if unit is not None:
                self.take(unit)
        for i in range(self.n):
            if (
                self.used[i]
                or not self.w(i, *found)
                or not self.w(i - 1, "this", "that", "the", "said", "same")
            ):
                continue
            for words, op in _PRE:
                start = i - 1 - len(words)
                if start >= 0 and self.phrase(start, words) and not any(self.used[start : i - 1]):
                    at, unit = found[self.t[i].text]
                    n = self.number(at)
                    assert n is not None
                    self.take(*range(start, i + 1))
                    if self.w(start - 1, "strictly"):
                        self.take(start - 1)
                    self.pointed(i, op, n, start, unit)
                    pointed.add(self.t[i].text)
                    break
        self.out.residual += sorted(set(found) - pointed)

    def pointed(self, i: int, op: str, n: int, start: int, unit_at: int | None) -> None:
        """The bound of a number stated elsewhere: what it measures stands beside the comparison,
        or is the unit the number was stated in."""
        unit = None
        if unit_at is not None:
            u = self.t[unit_at]
            unit = str(u.value) if u.kind == UNITW else _FIELDS[u.kind]
        before, count = len(self.out.residual), len(self.out.bounds)
        self.bound(i, op, n, start, i + 1, None)
        if len(self.out.bounds) > count:
            made = self.out.bounds[-1]
            if unit is None:
                return
            measured = "cents" if made.target == "budget" else made.target
            if made.target == "ref":
                made.unit = unit
            elif unit != measured:
                self.out.bounds.pop()
                self.out.residual.append(f"{n} in another unit")
            return
        if unit is None:
            return
        del self.out.residual[before:]
        a, b = self.clause(i)
        summed = any(self.w(k, *_SUMS) for k in range(a, b))
        self.out.bounds.append(Bound(op, n, unit, unit, summed, False, self.s[i]))
        self.out.cued.add(self.s[i])

    def signed(self) -> None:
        """A word of sign that states a bound against zero: "whose total is negative", "a
        positive net cost". Any other use of such a word is residual."""
        for i in range(self.n):
            if self.used[i] or not self.w(i, *_SIGNED):
                continue
            a, b = self.clause(i)
            target = None
            named = None
            k = i + 1
            while k < b and self.w(k, "net", "overall", "combined"):
                k += 1
            if self.w(i - 1, "a", "an", "the", "any", "with", "has", "have", "had", "having") and k < b:
                if self.t[k].kind in _FIELDS and not self.used[k]:
                    target, named = _FIELDS[self.t[k].kind], k
                elif self.w(k, *_TOTALS):
                    target = "ref"
            j = i - 1
            if self.w(j, "strictly"):
                j -= 1
            if target is None and self.w(j, *_BEING):
                for k in range(j - 1, a - 1, -1):
                    if self.number(k) is not None and self.used[k]:
                        break
                    if self.t[k].kind in _FIELDS and not self.used[k]:
                        target, named = _FIELDS[self.t[k].kind], k
                        break
                    if self.w(k, *_TOTALS):
                        target = "ref"
                        break
            if target is None:
                continue
            self.take(*range(j + 1, i + 1))
            if named is not None:
                self.take(named)
            summed = target == "ref" or any(self.w(k, *_SUMS) for k in range(a, b))
            self.out.bounds.append(Bound(_SIGNED[self.t[i].text], 0, target, None, summed, False, self.s[i]))
            self.out.cued.add(self.s[i])

    def raised(self, i: int) -> bool:
        """ "How many cents higher is A than B": the comparative directly after the unit that
        "how many" asks for, with its "than" later in the sentence. Both words are taken."""
        if not (i >= 3 and self.w(i - 3, "how") and self.w(i - 2, "many") and self.t[i - 1].kind == UNITW):
            return False
        than = next((k for k in self.sentence(i) if k > i and self.w(k, "than") and not self.used[k]), None)
        if than is None:
            return False
        self.take(i, than)
        return True

    def chosen(self) -> None:
        """One extreme that selects a group, whose own quantity is then asked for: "the wing with
        the most Major issue inspections", and later "in that wing". The clause of the extreme
        holds the quantity the groups are ranked by."""
        out = self.out
        if out.next:
            for i in range(self.n - 1):
                if self.w(i, "same") and self.t[i + 1].kind == ENT and not self.used[i]:
                    self.take(i)
        if len(self.extreme_at) != 1:
            return
        e = self.extreme_at[0]
        a, b = self.clause(e)
        kinds = {AREAN: "area", ENT: "entity"}
        ranked = [h for h in out.heads if not h.asked and a <= h.at < b and h.at >= e]
        asked = [h for h in out.heads if h not in ranked]
        if len(ranked) != 1 or len(asked) != 1:
            return
        chosen = None
        for k in range(e - 1, a - 1, -1):
            if self.t[k].kind in kinds:
                between = range(k + 1, e)
                links = ("with", "that", "which", "has", "had", "have", "having", "the", "whose")
                if len(between) >= 1 and all(self.w(x, *links) for x in between):
                    chosen = kinds[self.t[k].kind]
                break
        for i in range(self.n - 1):
            if i >= b or i < a:
                if self.w(i, "that", "this", "same", "said") and self.t[i + 1].kind in kinds:
                    kind = kinds[self.t[i + 1].kind]
                    if any(self.t[k].kind == self.t[i + 1].kind for k in self.sentence(e)):
                        if chosen not in (None, kind):
                            return
                        chosen = kind
                        if not self.used[i]:
                            self.take(i)
        if chosen is None:
            return
        out.top = chosen
        out.top_at = (a, b)

    def noun(self, k: int, skip: frozenset[str]) -> tuple[int, set[str]] | None:
        """The first noun at or after k in the sentence, over conditions and the given words."""
        seen: set[str] = set()
        s = self.s[k - 1]
        while k < self.n and self.s[k] == s:
            t = self.t[k]
            if t.kind in (ITEM, ROW, ENT, UNITW, UNITS, CENTS, BUDGET, DAY):
                return k, seen
            if t.kind in (AREAN, REGIONN):
                if k - 1 in self.cond_at:
                    k += 1
                    continue
                return k, seen
            if t.kind == WORD and t.text in ("days", "day"):
                return k, seen
            if k in self.cond_at or t.kind in (STATUS, NUM) or (self.used[k] and t.kind in (WORD, P)):
                k += 1
                continue
            if t.kind == WORD and (t.text in skip or isinstance(t.value, int)):
                seen.add(t.text)
                k += 1
                continue
            return None
        return None

    def head(self, i: int, k: int, seen: set[str], asked: bool) -> bool:
        t = self.t[k]
        s = self.s[i]
        kept = bool(seen & {"kept", "remaining", "qualifying", "those", "these"})
        refers = bool(seen & {"such", "those", "these"})
        if t.kind in (ITEM, ROW):
            self.out.heads.append(Head("rows", None, s, asked, refers=refers, at=i))
            self.out.nouns.add(ITEM)
        elif t.kind == ENT:
            self.out.heads.append(Head("entities", None, s, asked, kept=kept, at=i))
            self.out.nouns.add(ENT)
        elif t.kind == UNITW:
            self.out.heads.append(Head("sum", str(t.value), s, asked, at=i, unit=True))
        elif t.kind in _FIELDS:
            self.out.heads.append(Head("sum", _FIELDS[t.kind], s, asked, at=i))
        elif t.kind == DAY or (t.kind == WORD and t.text in ("days", "day")):
            self.out.heads.append(Head("days", None, s, asked, at=i))
        elif t.kind in (AREAN, REGIONN):
            self.out.heads.append(Head("areas" if t.kind == AREAN else "regions", None, s, asked, at=i))
            self.out.nouns.add(t.kind)
        else:
            return False
        self.out.cued.add(s)
        self.take(*(x for x in range(i, k + 1) if x not in self.cond_at))
        return True

    def partitive(self, i: int) -> tuple[int, set[str]] | None:
        """The one counted noun before "how many" in a sentence that opens with "of" or "among":
        "Of the Drift checks, how many have ..."."""
        first = min(self.sentence(i))
        while first < i and (self.used[first] or self.t[first].kind == P):
            first += 1
        if not self.w(first, "of", "among", "amongst"):
            return None
        found = self.noun(first + 1, frozenset("the those these all such".split()))
        if found is None or found[0] >= i or self.t[found[0]].kind not in (ITEM, ROW, ENT):
            return None
        self.take(first, i, i + 1)
        return found[0], set()

    def asked(self, i: int) -> None:
        if self.w(i + 2, "of") and self.w(i + 3, "its", "their"):
            # "how many of its checks": the rows of the group or the entity chosen before.
            self.out.its = True
            self.take(i + 3)
        found = self.noun(i + 2, _ASK_SKIP) or self.partitive(i)
        if found is None or not self.head(i, found[0], found[1], True):
            self.out.residual.append("how many")
            self.take(i, i + 1)
            return
        after = found[0] + 1
        if "more" not in found[1] and self.w(after, "more", "fewer", "less") and not self.used[after]:
            # "how many cents more is A than B": the comparative behind the unit asked for.
            than = next(
                (k for k in self.sentence(i) if k > after and self.w(k, "than") and not self.used[k]), None
            )
            if than is not None:
                self.out.diff = True
                self.take(after, than)
        if "more" in found[1]:
            # "how many more ... than ...": a difference between two quantities.
            than = next(
                (k for k in self.sentence(i) if k > i and self.w(k, "than") and not self.used[k]), None
            )
            if than is None:
                self.out.residual.append("more")
            else:
                self.out.diff = True
                self.take(than)

    def counted(self, i: int) -> None:
        k = i + 1
        while self.w(k, "of", "up", "the", "all", "only", "how", "many"):
            k += 1
        if k >= self.n or self.s[k] != self.s[i]:
            return
        found = self.noun(k, _ASK_SKIP)
        if found is None or self.t[found[0]].kind in (UNITW, *_FIELDS):
            return
        self.head(i, found[0], found[1], False)

    def summed(self, i: int) -> None:
        a, b = self.clause(i)
        order = [*range(i + 1, b), *range(i - 1, a - 1, -1)]
        for k in order:
            t = self.t[k]
            if self.used[k]:
                continue
            if t.kind in _FIELDS or t.kind == UNITW:
                name = _FIELDS.get(t.kind) or str(t.value)
                self.out.heads.append(Head("sum", name, self.s[i], False, at=i))
                self.out.cued.add(self.s[i])
                self.take(i, k)
                return
        self.take(i)  # a total named before: "the largest total"

    def each(self, i: int) -> None:
        k = i + 1
        count = None
        while k < self.n and self.s[k] == self.s[i]:
            if self.w(k, *_EACH_SKIP) or self.t[k].kind == NUM or isinstance(self.t[k].value, int):
                if self.number(k) is not None and not self.w(k, "one"):
                    count = self.number(k)
                k += 1
                continue
            break
        if k < self.n and self.s[k] == self.s[i] and self.w(k, "calendar"):
            k += 1
        if k < self.n and self.s[k] == self.s[i] and self.w(k, "day"):
            self.out.each.add("day")
            self.out.cued.add(self.s[i])
            self.take(*range(i, k + 1))
            return
        if k >= self.n or self.s[k] != self.s[i] or self.t[k].kind not in (ENT, AREAN, REGIONN):
            return
        kind = self.t[k].kind
        if count is not None and count != (
            self.areas if kind == AREAN else self.zones if kind == REGIONN else -1
        ):
            self.out.residual.append(str(count))
        self.out.each.add({ENT: "entity", AREAN: "area", REGIONN: "region"}[kind])
        self.out.nouns.add(kind)
        self.out.cued.add(self.s[i])
        self.take(*range(i, k + 1))

    def exists(self, word: str) -> bool:
        """Whether a word is the verb of the row noun itself: "treat" beside "dye treatment",
        "inspected" beside "room inspection". It only says that a row exists."""
        stem = word
        for ending in ("ing", "ed", "s"):
            if stem.endswith(ending) and len(stem) - len(ending) >= 5:
                stem = stem[: -len(ending)]
                break
        noun = self.terms.event.item.split()[-1].lower()
        return len(stem) >= 5 and noun.startswith(stem) and noun != stem

    def rest(self) -> None:
        out = self.out
        for i, t in enumerate(self.t):
            if self.used[i] or t.kind == P:
                continue
            before_token = len(out.residual)
            self.leftover(i, t)
            if len(out.residual) > before_token:
                out.residual_at.append(i)

    def leftover(self, i: int, t: Tok) -> None:
        """One token no item has used: a noun of the release, a general word, or residual."""
        out = self.out
        if t.kind in (ENT, ITEM, ROW, AREAN, REGIONN, STATUS, DAY, OPENED, ROWID):
            out.nouns.add(ITEM if t.kind == ROW else t.kind)
            return
        if t.kind == UNITW and (self.w(i - 1, "in") or (self.w(i - 1, "whole") and self.w(i - 2, "in"))):
            out.units.add(str(t.value))
            return
        if t.text in ("marker", "markers", "flag") and i and self.t[i - 1].kind in (FLAG, FLAGADJ):
            return  # the noun of the marker, behind its name
        if t.text == "'s" and i and self.t[i - 1].kind in (ENT, ITEM, ROW, AREAN, REGIONN):
            return  # a possessive: the rows or the quantity of that entity or place
        if t.kind == BAD or t.kind != WORD and t.kind != NUM:
            out.residual.append(t.text.strip("\x00") or "a day")
            return
        n = self.number(i)
        if n is not None:
            after = self.t[i + 1] if i + 1 < self.n and self.s[i + 1] == self.s[i] else None
            if self.w(i, "one") and (
                self.w(i - 1, "the", "any")
                or (
                    after is not None
                    and (after.kind in (ENT, ITEM, ROW, AREAN, REGIONN) or self.w(i + 1, "single"))
                )
            ):
                return
            if after is not None and after.kind in (AREAN, REGIONN):
                if n != (self.areas if after.kind == AREAN else self.zones):
                    out.residual.append(t.text)
                return
            out.residual.append(t.text)
            return
        low = t.text
        before = self.t[i - 1].text if i and self.t[i - 1].kind == WORD and self.s[i - 1] == self.s[i] else ""
        if low == "all":
            if before in _ALL_AFTER:
                out.residual.append(low)
        elif low == "only":
            if before in _ONLY_AFTER:
                out.residual.append(low)
        elif low == "signed":
            if not (i + 1 < self.n and self.t[i + 1].kind in _FIELDS):
                out.residual.append(low)
        elif low in ("which", "who", "when", "where"):
            opens = i == 0 or self.s[i - 1] != self.s[i] or self.t[i - 1].kind == P
            nouns = (ENT, ITEM, ROW, AREAN, REGIONN)
            after_noun = not opens and self.t[i - 1].kind in nouns and low in ("where", "which", "who")
            # ", where the diagnosis was Drift": a condition on the rows spoken of before the comma.
            joins = low == "where" and i > 0 and self.s[i - 1] == self.s[i] and self.t[i - 1].kind == P
            joins = joins and self.w(i + 1, "the", "its", "their") and i + 2 < self.n
            joins = joins and self.t[i + 2].kind in (STATUS, UNITS, CENTS, DAY, AREAN, FLAG)
            asked = low == "when" and self.w(i + 1, "you", "we")
            if not before and not after_noun and not joins and not asked:
                out.residual.append(low)
        elif low in ("amount", "amounts"):
            beside = [self.t[k].kind for k in (i - 1, i + 1) if 0 <= k < self.n and self.s[k] == self.s[i]]
            if CENTS not in beside and BUDGET not in beside:
                out.residual.append(low)
        elif low == "within":
            after = self.t[i + 1] if i + 1 < self.n and self.s[i + 1] == self.s[i] else None
            named = after is not None and after.kind in (AREA, AREAN, ZONE, REGIONN, WINDOW)
            if not named and not self.w(i + 1, "that", "this", "the", "each", "its", "their", "a"):
                out.residual.append(low)
        elif low == "through":
            after = self.t[i + 1] if i + 1 < self.n and self.s[i + 1] == self.s[i] else None
            if after is None or not (after.kind in (AREA, AREAN) or self.w(i + 1, "the", "a", "each")):
                out.residual.append(low)
        elif low in _SPAN_WORDS:
            if not (out.first and out.last) and not (low == "between" and out.diff) and not out.next:
                out.residual.append(low)
        elif low == "such":
            if not self.w(i + 1, *_REFS, *_SPAN_WORDS, "value", "values"):
                out.residual.append(low)
        elif low not in GENERAL and not self.exists(low):
            out.residual.append(low)
