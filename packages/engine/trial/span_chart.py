"""A typed chart reader for the span path: it starts from the question's own tokens.

The span path's other readers start from the synthesis grounding, so they inherit its
omissions: a question the grounder refuses ("exactly two Drifts": a state named as a countable
noun, with no event noun) or one the frame and the bounded parser both stop on composes nothing.
This reader does not depend on that grounding.

1. **Lexemes.** The original tokens are matched, longest first, against a lexicon derived only
   from the checked release (semantic_terms._lexicon: labels, plurals, verb forms of states,
   the day field and the place field; relation_terms nominal forms of states; the day field
   with its other day word). Each lexeme keeps its exact character range. A phrase with two
   release roles, or a release form that is also a closed grammar word, is ambiguous and stops
   the reader. Hyphens and possessive marks are covered as such.
2. **Constituents.** A closed grammar of typed constituents covers every lexeme: a head (an
   entity count, an event count, or a peak), predicates (a quantity, an event reference, a
   place, a per-event amount, a multiplier, under a polarity), an existential day modifier and
   peak grains. An event reference is a state with or without the event noun: a released state
   is the status of one event, so a countable state mention ("two Drifts", "no Leaks") refers to
   events of that status with the event noun implicit, when the state names exactly one
   release value. Quantities are independent per predicate; "never", "did not", "without" and
   "no" negate their own predicate only, and a negated bound is its complement. Any word the
   grammar does not consume stops the reader: nothing unresolved is dropped.
3. **Obligations.** The reading is a typed structure: per predicate the row atoms (state, place,
   per-event amount) and the closed interval of matching events per group; the grain (entity,
   entity and day, or the peak's keys); the report.
4. **Lowering.** The structure is written twice from the same types: as program texts of the
   synthesis program language, and as a restatement in the plain forms the span path's own
   reader reads. The restatement is the text the grounding, the frame, the parser and every
   guard read (span_normal.wording), so all obligations are checked on it, while identity,
   request, hazards, gaps and admission keep the original question.
5. **Cross-check** (span_compose). Each program is verified by the unchanged opt-in chain
   (synth_check.verify, lowering, compile, admission), its plan must meet the structure's own
   obligations (`met`, read from the plan's steps independently of any reader), every guard
   must pass, and where the span path's reader composes from the restatement, only plans both
   produce are offered.

Shared state: completed readings and decisions are kept in bounded, lock-protected maps of
immutable results (`_Results`); nothing provisional is ever published. While a question's
decision is computed, only the deciding context (`deciding`: a context variable per thread)
reads the question as its lexical form; every other caller computes or reads the completed
result, so identical requests give identical answers in any order or interleaving.

It runs only where the span path does not compose the question from its lexical normal form
(`active`): the grounder refuses it, or the frame and the parser read nothing, or every reading
they offer is rejected; and no binding refusal is named. Anything outside the grammar keeps its
earlier outcome.
"""

from __future__ import annotations

import json
import re
import threading
from collections import OrderedDict
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.compose_scope import foreign_place
from trial.relation_path import _ERRORS
from trial.relation_terms import _nouns
from trial.semantic_terms import _NUMBERS, _lexicon, _name, atom
from trial.span_normal import (
    _AFTER,
    _AT_LEAST_ONCE,
    _BEFORE,
    _MULTIPLIERS,
    _TOTAL_AFTER,
    _WRITTEN,
    COLLECTIVES,
    EXISTENTIAL_DAY,
    LIST_STOP,
    OCCURRENCE_BASE,
    OCCURRENCE_EVENT,
    OCCURRENCE_EVENT_PHRASES,
    OCCURRENCE_ING,
    OCCURRENCE_PAST,
    OCCURRENCE_PHRASES,
    OCCURRENCE_PRESENT,
    Edit,
)
from trial.stage_ground import context_hazard

MAX_PREDICATES = 4
_CACHE_SIZE = 512

# Closed grammar words. Each is consumed by one rule below; any other word stops the reader.
# The verbs of occurrence ("held", "ran", "conducted", "took place") are connectors like
# "recorded": they link an entity to its events and name no fact of their own.
_PAST = (
    frozenset("recorded had logged saw showed got experienced registered reported received underwent".split())
    | OCCURRENCE_PAST
)
_BASE = (
    frozenset("record have log see show get experience register report receive undergo".split())
    | OCCURRENCE_BASE
)
_ING = (
    frozenset(
        "recording having logging seeing showing getting experiencing registering reporting receiving "
        "undergoing".split()
    )
    | OCCURRENCE_ING
)
_PRESENT = (
    frozenset("has have records logs sees shows gets registers reports receives".split()) | OCCURRENCE_PRESENT
)
_RELATIVE = frozenset({"that", "which", "who"})
_AUX = frozenset({"did", "do", "does"})
_BE = frozenset({"were", "was"})
_PLACE_PREP = frozenset({"at", "in", "from"})
_DAY_PREP = frozenset({"on", "in", "during", "within"})
_EXISTENTIAL_DAY = EXISTENTIAL_DAY
# A past participle after "were" / "was": the past forms, and "run".
_PARTICIPLE = _PAST | frozenset({"run"})
# A verb of occurrence that is also a release term ("Held" as a status) is read as that term.
_OCCURRENCE_WORDS = OCCURRENCE_PAST | OCCURRENCE_BASE | OCCURRENCE_ING | OCCURRENCE_PRESENT
# The tense a two-word verb of occurrence must have where a set of verb forms is expected.
_TENSE_FORMS = {
    "past": OCCURRENCE_PAST,
    "base": OCCURRENCE_BASE,
    "ing": OCCURRENCE_ING,
    "present": OCCURRENCE_PRESENT,
}
_UNIVERSAL = frozenset({"each", "every", "all", "per", "daily"})
_MAX_WORDS = frozenset("highest largest greatest maximum biggest peak".split())
_MIN_WORDS = frozenset("lowest smallest fewest minimum".split())
_GROUP_DET = (("a", "single"), ("any", "one"), ("one", "single"), ("one",), ("a",), ("an",), ("any",))
_GRAIN_PREP = frozenset({"by", "for", "in", "at", "across"})
_AMOUNT_LEAD = frozenset({"costing", "worth", "charged"})
_CLOSED = (
    _PAST
    | _BASE
    | _ING
    | _PRESENT
    | _RELATIVE
    | _AUX
    | _BE
    | _PLACE_PREP
    | _DAY_PREP
    | _UNIVERSAL
    | _MAX_WORDS
    | _MIN_WORDS
    | _GRAIN_PREP
    | _AMOUNT_LEAD
    | frozenset(
        "how many count the number of what is a an any some no zero not never without with and but or "
        "multiple same single least most more fewer less than exactly once twice thrice times time "
        "occasion occasions calendar there".split()
    )
)
_PUNCT = frozenset({",", ";", ".", "?"})
_END = frozenset({".", "?"})
# Whole-population modifiers (`_Parser.whole`; the lexical stage reads the same closed form).
_WHOLE_PREP = frozenset({"across", "over", "throughout", "among", "from", "for", "in"})
_WHOLE_TAIL = frozenset({"combined", "together", "altogether"})
_WHOLE_BLOCK = frozenset({"that", "which", "who", "whose", "with", "having", "where", "without"})
_SCOPE_WORDS = frozenset({"visible", "permitted"})


class _Refuse(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Lex:
    """One lexeme: a release term, a number, a closed word or punctuation, with its source."""

    kind: str  # entity, event, state, area, place, day, cents, number, word, punct, other, ambiguous
    arg: int  # state or area index, or the number's value; -1 otherwise
    text: str  # casefolded surface
    start: int  # character offsets into the question
    end: int


@dataclass(frozen=True)
class Pred:
    """One predicate over the events of a group, with the closed interval of their count."""

    state: int  # -1 when none
    area: int  # -1 when none
    amount: tuple[str, int] | None  # a per-event bound on the amount field: (op, value)
    lo: int
    hi: int | None  # None: unbounded
    start: int  # lexeme range of the predicate, for its evidence
    end: int
    written: tuple[str, int] | None = None  # the comparator as written, when not negated
    multiplied: bool = False  # the count was written after its phrase ("at least twice")
    clause: int = 0  # the clause (connector) the predicate belongs to
    negated: bool = False  # read under a negative connector (its interval is the complement)


@dataclass(frozen=True)
class Chart:
    """The typed reading of one question, its restatement and its program texts."""

    question: str
    head: str  # entities, rows, peak or report
    preds: tuple[Pred, ...]
    daily: bool  # entities qualified on one calendar day (existential)
    keys: tuple[str, ...]  # a peak's grouping keys
    text: str  # the restatement every reader and guard reads
    programs: tuple[str, ...]
    edits: tuple[Edit, ...]
    report: Pred | None = None  # a qualified population's reported events (head "report")
    # rows: a count of events; cents: the signed total of the amount field; units: the total of
    # the unsigned quantity field.
    measure: str = "rows"
    field: str = ""  # the released field a total reads, as typed evidence
    # Whole-population modifiers read and restated away: (source text, unit kind).
    wholes: tuple[tuple[str, str], ...] = ()


# --- Lexicon -------------------------------------------------------------------------------------


def _role(role: str) -> tuple[str, int]:
    fixed = {
        "@event": "event",
        "@entity": "entity",
        "day": "day",
        "@area": "place",
        "@cents": "cents",
        "@units": "units",
    }
    if role in fixed:
        return fixed[role], -1
    m = re.fullmatch(r"@([sa])([0-9]+)", role)
    if m is not None:
        return ("state" if m[1] == "s" else "area"), int(m[2])
    return "other", -1


def _index(r: Release) -> tuple[dict[str, set[tuple[str, int]]], int]:
    e = r.detail if isinstance(r, RelatedRelease) else r
    index: dict[str, set[tuple[str, int]]] = {}
    for phrase, roles in _lexicon(r).items():
        for role in roles:
            index.setdefault(phrase, set()).add(_role(role))
    # Nominal forms of states ("Cancellation" of "Cancelled"), as the release linker reads them.
    for n, (label, _) in enumerate(e.states):
        for word in _nouns(_name(label)):
            index.setdefault(word, set()).add(("state", n))
    # The day field with its other day word ("check dates" for "check_day"), and bare day words.
    words = _name(e.fields[2]).split()
    if len(words) > 1 and words[-1] in ("day", "date"):
        for ending in ("day", "days", "date", "dates"):
            index.setdefault(" ".join([*words[:-1], ending]), set()).add(("day", -1))
    for word in ("day", "days", "date", "dates"):
        index.setdefault(word, set()).add(("day", -1))
    if isinstance(r, RelatedRelease):
        # The parent's opening day is a field this reader does not lower.
        opened = _name(r.parent_fields[1])
        index.setdefault(opened, set()).add(("other", -1))
    width = max(len(k.split()) for k in index)
    return index, width


def _tokens(question: str) -> list[tuple[str, int, int]]:
    """(surface, start, end) of every word, number and mark, possessives and hyphens covered."""
    raw = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"[A-Za-z]+|[0-9]+|\S", question)]
    out: list[tuple[str, int, int]] = []
    k = 0
    while k < len(raw):
        text, start, end = raw[k]
        if text in ("'", "’"):
            prev = raw[k - 1] if k > 0 else None
            nxt = raw[k + 1] if k + 1 < len(raw) else None
            if prev and prev[0].isalpha() and prev[2] == start:
                if nxt and nxt[0].casefold() == "s" and nxt[1] == end:
                    k += 2  # "station's": the possessive names the same noun
                    continue
                if prev[0].casefold().endswith("s"):
                    k += 1  # "stations'": the plural possessive names the same noun
                    continue
            raise _Refuse("punctuation")
        if text == "-":
            prev = raw[k - 1] if k > 0 else None
            nxt = raw[k + 1] if k + 1 < len(raw) else None
            if prev and nxt and prev[0].isalpha() and nxt[0].isalpha() and prev[2] == start == nxt[1] - 1:
                k += 1  # a hyphenated label: its words as written
                continue
            raise _Refuse("punctuation")
        if not (text.isalnum() or text in _PUNCT):
            raise _Refuse("punctuation")
        out.append((text, start, end))
        k += 1
    return out


def lexemes(question: str, r: Release) -> list[Lex]:
    """The question's lexemes, longest release phrase first. Raises _Refuse."""
    index, width = _index(r)
    toks = _tokens(question)
    out: list[Lex] = []
    i = 0
    while i < len(toks):
        text, start, _ = toks[i]
        low = text.casefold()
        if text in _PUNCT:
            out.append(Lex("punct", -1, text, start, toks[i][2]))
            i += 1
            continue
        if low.isdigit():
            out.append(Lex("number", int(low), low, start, toks[i][2]))
            i += 1
            continue
        found = None
        for j in range(min(len(toks), i + width), i, -1):
            if not all(t[0].isalpha() for t in toks[i:j]):
                continue
            phrase = " ".join(t[0].casefold() for t in toks[i:j])
            roles = index.get(phrase)
            if roles:
                if len(roles) > 1 or (j == i + 1 and phrase in _CLOSED - _OCCURRENCE_WORDS):
                    found = Lex("ambiguous", -1, phrase, start, toks[j - 1][2])
                else:
                    ((kind, arg),) = roles
                    found = Lex(kind, arg, phrase, start, toks[j - 1][2])
                i = j
                break
        if found is not None:
            out.append(found)
            continue
        if low in _NUMBERS:
            out.append(Lex("number", int(_NUMBERS[low]), low, start, toks[i][2]))
        else:
            out.append(Lex("word", -1, low, start, toks[i][2]))
        i += 1
    return out


# --- Grammar ---------------------------------------------------------------------------------------


def _interval(op: str, n: int) -> tuple[int, int | None]:
    if op == "ge":
        return n, None
    if op == "gt":
        return n + 1, None
    if op == "le":
        return 0, n
    if op == "lt":
        if n < 1:
            raise _Refuse("empty-bound")
        return 0, n - 1
    if op == "eq":
        return n, n
    raise _Refuse("comparator")


def _complement(lo: int, hi: int | None) -> tuple[int, int | None]:
    """The complement of a count interval, when it is one interval."""
    if hi is None and lo >= 1:
        return 0, lo - 1
    if lo == 0 and hi is not None:
        return hi + 1, None
    raise _Refuse("negated-exact-count")


class _Parser:
    def __init__(self, lx: list[Lex]):
        self.lx = lx
        self.i = 0
        self.wholes: list[tuple[int, int, str]] = []  # whole-population modifiers read

    def whole(self) -> bool:
        """A modifier quantifying over the whole authorized population of a released unit:
        "across all networks", "over every weather station", "throughout all of the permitted
        networks", "in all networks combined". It names no grouping key and restricts nothing,
        so it is restated away, with its evidence. Never read: a determiner other than "all" /
        "every" ("by any network", "in each network": a key or a grouping), a unit followed by
        a qualifier ("across all stations with a Drift check": a population), a value before or
        after the unit, or the day ("every day" is a universal condition).

        A coordinated list of distinct released unit nouns is one modifier ("across all networks
        and weather stations", "across all checks, networks, and weather stations combined").
        The event noun names every event only inside such a list, and not right after a value
        or an event, which may own it as a condition. A value, another term or a grouping word
        after a separator ("and Ridge stations", "and each station") is never read."""
        keep = self.i
        before = self.at(-1) if self.i > 0 else None
        if self._restated_whole():
            return True
        if not self.one(_WHOLE_PREP):
            return False
        if self.low() == "the" and self.low(1) in ("whole", "entire"):
            self.i += 2
            if self._collective() and self._free():
                self.wholes.append((keep, self.i, "whole"))
                return True
            self.i = keep
            return False
        self.one({"the"})
        if not self.one({"all", "every"}):
            self.i = keep
            return False
        self.seq(("of", "the"))
        while self.one(_SCOPE_WORDS):
            pass
        units = self._units()
        if units is None:
            self.i = keep
            return False
        if "event" in units and (
            len(units) < 2 or (before is not None and before.kind in ("state", "event"))
        ):
            self.i = keep
            return False
        self.one(_WHOLE_TAIL)
        nxt = self.low()
        opened = nxt in _WHOLE_BLOCK or (nxt.isalpha() and len(nxt) >= 6 and nxt.endswith("ing"))
        if opened or self.kind() in ("state", "area", "event"):
            self.i = keep
            return False
        self.wholes.append((keep, self.i, "+".join(units)))
        return True

    def _collective(self) -> bool:
        """One singular noun naming the whole population, consumed: the release's entity or place
        noun, or a closed collective that is not a release term (span_normal.COLLECTIVES)."""
        x = self.at()
        if x is None or not (x.kind in ("entity", "place") or (x.kind == "word" and x.text in COLLECTIVES)):
            return False
        self.i += 1
        return True

    def _free(self) -> bool:
        """Whether nothing after a whole-population restatement makes it something else."""
        nxt = self.low()
        if nxt in _WHOLE_BLOCK or nxt == "of" or (nxt.isalpha() and len(nxt) >= 6 and nxt.endswith("ing")):
            return False
        return self.kind() not in ("state", "area", "event", "entity", "place")

    def _restated_whole(self) -> bool:
        """A unit noun before "wide" ("network-wide"), or "overall", "in all" or "across the board"
        at the end of a clause. After a comma, only at the end of the question."""
        keep = self.i
        comma = self.punct(frozenset({","}))
        after = keep + int(comma)

        def ends() -> bool:
            x = self.at()
            return x is None or (x.kind == "punct" and x.text in (_END if comma else _END | {","}))

        if self._collective() and self.low() == "wide":
            self.i += 1
            if self._free() and (not comma or ends()):
                self.wholes.append((keep, self.i, "wide"))
                return True
        self.i = after
        for words in (("overall",), ("in", "all"), ("across", "the", "board")):
            if self.seq(words):
                if ends():
                    self.wholes.append((keep, self.i, " ".join(words)))
                    return True
                self.i = after
        self.i = keep
        return False

    def _units(self) -> list[str] | None:
        """The distinct unit nouns of a whole-population list, consumed; None when it is not one."""
        units: list[str] = []
        while True:
            x = self.at()
            if x is None or x.kind not in ("entity", "place", "event") or x.kind in units:
                return None
            units.append(x.kind)
            self.i += 1
            mark = self.i
            comma = self.punct(frozenset({","}))
            joined = bool(self.one({"and"}))
            if not (comma or joined):
                return units
            self.one({"all", "every"})
            if self.kind() in ("entity", "place", "event"):
                continue
            if self.kind() in ("state", "area", "day") or self.low() in LIST_STOP:
                return None
            self.i = mark  # the separator belongs to what follows
            return units

    def at(self, k: int = 0) -> Lex | None:
        j = self.i + k
        return self.lx[j] if j < len(self.lx) else None

    def low(self, k: int = 0) -> str:
        x = self.at(k)
        return x.text if x is not None and x.kind in ("word", "number") else ""

    def kind(self, k: int = 0) -> str:
        x = self.at(k)
        return x.kind if x is not None else ""

    def seq(self, words: tuple[str, ...]) -> bool:
        if all(self.low(k) == w for k, w in enumerate(words)):
            self.i += len(words)
            return True
        return False

    def one(self, words: frozenset[str] | set[str]) -> str:
        w = self.low()
        if w and w in words:
            self.i += 1
            return w
        return ""

    def verb(self, forms: frozenset[str]) -> str:
        """One connector verb of these forms, or a two-word verb of occurrence of the same tense
        ("took place", "carried out")."""
        w = self.one(forms)
        if w:
            return w
        tense = OCCURRENCE_PHRASES.get((self.low(), self.low(1)))
        if tense is not None and _TENSE_FORMS[tense] <= forms:
            self.i += 2
            return "occurrence"
        return ""

    def event_verb(self) -> str:
        """The verb after an event reference: a past participle of a connector ("recorded",
        "held"), or an intransitive verb of occurrence ("occurred", "took place")."""
        w = self.verb(_PARTICIPLE) or self.one(OCCURRENCE_EVENT)
        if w:
            return w
        if (self.low(), self.low(1)) in OCCURRENCE_EVENT_PHRASES:
            self.i += 2
            return "occurrence"
        return ""

    def take(self, kind: str) -> Lex | None:
        x = self.at()
        if x is not None and x.kind == kind:
            self.i += 1
            return x
        return None

    def number(self) -> int | None:
        x = self.take("number")
        return None if x is None else x.arg

    def comparator(self) -> tuple[str, int] | None:
        """A comparator and its number: "at least 2", "no more than three", "2 or more"."""
        keep = self.i
        for words, op in _BEFORE:
            if self.seq(words):
                n = self.number()
                if n is None:
                    self.i = keep
                    return None
                if self.low() == "or" and self._after() is not None:
                    raise _Refuse("two-comparators")
                return op, n
        if self.kind() == "number" and self.low(1) == "or":
            n = self.lx[self.i].arg
            self.i += 1
            op = self._after()
            if op is not None:
                return op, n
            self.i = keep
        return None

    def _after(self) -> str | None:
        for words, op in _AFTER:
            if self.seq(words):
                return op
        return None

    def multiplier(self) -> tuple[str, int] | None:
        """A count written after its event phrase: "at least twice", "two or more times", "on at
        least two occasions". A bare multiplier is refused (exact or at least?)."""
        keep = self.i
        before = None
        for words, op in _BEFORE:
            if self.seq(words):
                before = op
                break
        n = None
        inside = None
        w = self.low()
        if w in _MULTIPLIERS:
            n = _MULTIPLIERS[w]
            self.i += 1
        elif self.kind() == "number" and self.low(1) in ("times", "time"):
            n = self.lx[self.i].arg
            if (n == 1) != (self.low(1) == "time"):
                raise _Refuse("multiplier-form")
            self.i += 2
        elif self.kind() == "number" and self.low(1) == "or":
            n = self.lx[self.i].arg
            self.i += 1
            inside = self._after()
            if inside is None or not self.one({"times"}):
                self.i = keep
                return None
        elif w == "on" and before is None:
            self.i += 1
            found = self.comparator()
            if found is not None:
                inside, n = found
            else:
                n = self.number()
            if n is None or not self.one({"occasion", "occasions"}):
                self.i = keep
                return None
        if n is None:
            self.i = keep
            return None
        after = self._after()
        written = [op for op in (before, inside, after) if op is not None]
        if len(written) != 1:
            raise _Refuse("bare-multiplier" if not written else "two-comparators")
        return written[0], n

    def daymod(self) -> bool:
        """An existential day modifier: "on the same day", "on any one day", "on at least one
        day". A universal one ("every day", "each day", "per day", "daily") is refused."""
        keep = self.i
        if self.low() in _UNIVERSAL:
            raise _Refuse("universal-days")
        if not self.one(_DAY_PREP):
            return False
        if self.low() in _UNIVERSAL:
            raise _Refuse("universal-days")
        for words in _EXISTENTIAL_DAY:
            if self.seq(words):
                self.one({"calendar"})
                x = self.take("day")
                if x is not None and x.text.endswith(("day", "date")):
                    return True
                break
        self.i = keep
        return False

    def end(self) -> None:
        self.punct(_END)
        x = self.at()
        if x is not None:
            raise _Refuse("unread:" + x.text)

    def place(self) -> int:
        """A place value after its preposition ("at Ridge"), or -1. A preposition before
        anything else ("in a single day") is left for its own rule."""
        if self.low() in _PLACE_PREP and self.kind(1) == "area":
            self.i += 2
            return self.lx[self.i - 1].arg
        return -1

    def punct(self, marks: frozenset[str]) -> bool:
        x = self.at()
        if x is not None and x.kind == "punct" and x.text in marks:
            self.i += 1
            return True
        return False


def _reference(p: _Parser) -> tuple[int, int, bool]:
    """(state, area, event noun written) of an event reference. A state with two values ("Drift
    or Leak checks") is refused: pooled or both is not written."""
    area = -1
    x = p.take("area")
    if x is not None:
        area = x.arg
    state = -1
    s = p.take("state")
    if s is not None:
        state = s.arg
        if p.low() in ("or", "and", "nor") and p.kind(1) == "state":
            raise _Refuse("pooled-values")
    event = p.take("event") is not None
    if state < 0 and not event:
        raise _Refuse("no-event-reference")
    after = p.place()
    if after >= 0:
        if area >= 0:
            raise _Refuse("place")
        area = after
        if p.low() in ("or", "and", "nor") and p.kind(1) == "area":
            raise _Refuse("pooled-values")
    return state, area, event


def _amount(p: _Parser) -> tuple[str, int] | None:
    """A per-event bound on the amount field: "costing more than 100 cents", "with an
    adjustment of at least 50 cents". A total is another question and is never read here."""
    keep = p.i
    if p.one(_AMOUNT_LEAD):
        pass
    elif p.low() == "with" and (p.kind(1) == "cents" or (p.low(1) in ("a", "an") and p.kind(2) == "cents")):
        p.i += 1
        p.one({"a", "an"})
        p.take("cents")
        p.one({"of"})
    else:
        return None
    found = p.comparator()
    if found is None:
        p.i = keep
        return None
    p.take("cents")
    return found


def _predicate(p: _Parser, polarity: int) -> Pred:
    start = p.i
    quantity = ""
    # A comparator first: "no more than 2" is a bound, never the absence "no".
    bound = p.comparator()
    if bound is not None:
        quantity = "bound"
    elif p.one({"a", "an"}):
        quantity = "article"
    elif p.one({"any", "some"}):
        quantity = "any"
    elif p.one({"no"}):
        quantity = "no"
    elif p.kind() == "number" and p.lx[p.i].arg == 0:
        p.i += 1  # "zero Leak checks", "0 Leak checks"
        quantity = "no"
    elif p.one({"multiple"}):
        quantity = "multiple"
    elif p.kind() == "number":
        raise _Refuse("bare-number")  # "two Drift checks": exactly or at least?
    state, area, _ = _reference(p)
    amount = _amount(p)
    times = p.multiplier()
    if times is not None and quantity not in ("article", ""):
        raise _Refuse("two-counts")
    if polarity > 0:
        if quantity == "no":
            lo, hi = 0, 0
        elif quantity == "multiple":
            lo, hi = 2, None
        elif quantity == "bound":
            assert bound is not None
            lo, hi = _interval(*bound)
        elif times is not None:
            lo, hi = _interval(*times)
        else:
            lo, hi = 1, None
    else:
        if quantity in ("no", "multiple"):
            raise _Refuse("negated-quantifier")
        if quantity == "bound":
            assert bound is not None
            lo, hi = _complement(*_interval(*bound))
        elif times is not None:
            lo, hi = _complement(*_interval(*times))
        else:
            lo, hi = 0, 0
    if lo == 0 and hi is None:
        raise _Refuse("vacuous-count")
    if lo == 0 and state < 0 and area < 0:
        raise _Refuse("absence-without-value")
    if amount is not None and area >= 0:
        raise _Refuse("place-and-amount")
    if lo == 1 and hi is None and state < 0 and area < 0 and amount is None:
        raise _Refuse("vacuous-existence")
    written = None
    if polarity > 0:
        written = bound if quantity == "bound" else times
    return Pred(state, area, amount, lo, hi, start, p.i, written, times is not None)


def _opening(p: _Parser, first: bool) -> int | None:
    """The polarity a connector opens for the predicates after it, or None when none is written."""
    p.one(_RELATIVE)
    if p.one({"with", "having"}) or p.verb(_ING) or p.verb(_PAST) or p.verb(_PRESENT):
        return 1
    if p.one({"without"}):
        return -1
    if p.one({"never"}):
        p.verb(_PAST)
        return -1
    if p.low() in _AUX and p.low(1) == "not":
        p.i += 2
        if not p.verb(_BASE):
            raise _Refuse("negated-verb")
        return -1
    if p.low() == "not" and p.low(1) in _ING:
        p.i += 2
        return -1
    if first:
        raise _Refuse("no-predicate")
    return None


_HEADS = frozenset({"how", "what"})


def _population(p: _Parser) -> tuple[list[Pred], bool]:
    """The predicates qualifying the entities, each with its own quantity, polarity and clause.

    Polarity: a connector ("with", a verb, "without", "never", "did not") sets it for its own
    predicate. A predicate after "but" with no connector of its own is the contrast: positive
    ("without a Drift but at least one Leak"). A negative is never carried by "and" or a comma
    into a predicate with no connector ("without a Drift and a Leak": neither, or not both?):
    refused. Grain: a day modifier at the end belongs to the clause of the predicates before it;
    when an earlier clause has its own predicates ("with exactly two Drifts had at least three
    Leaks in a day"), the grains differ, and no program form here states that: refused.
    """
    preds: list[Pred] = []
    polarity = 1
    daily = False
    first = True
    clause = 0
    joiner = ""
    while True:
        opened = _opening(p, first)
        if opened is not None:
            polarity = opened
            if not first:
                clause += 1
        elif joiner == "but":
            polarity = 1  # a contrast after a negative
        elif polarity < 0:
            raise _Refuse("negation-scope")
        pred = _predicate(p, polarity)
        preds.append(replace(pred, clause=clause, negated=polarity < 0))
        first = False
        if len(preds) > MAX_PREDICATES:
            raise _Refuse("too-many-predicates")
        while p.whole():
            pass
        keep = p.i
        comma = p.punct(frozenset({","}))
        if comma and p.low() in _HEADS:
            p.i = keep  # the population ends where the question's own head begins
            break
        if p.daymod():
            if any(x.clause != clause for x in preds):
                raise _Refuse("independent-day-grain")
            if any(x.negated for x in preds):
                # "never recorded fewer than two Drifts in a single day" negates an existential
                # over the days: no day may have fewer. A complemented bound on one day is
                # another question; no program form states the universal.
                raise _Refuse("negated-day")
            daily = True
            # "at least once" after the day phrase restates that such a day exists; never a bound.
            for words in _AT_LEAST_ONCE:
                if p.seq(words):
                    break
            while p.whole():
                pass
            break
        joiner = p.one({"and", "but"})
        if joiner or comma:
            joiner = joiner or ","
            continue
        if _opens(p):
            # A finite verb after a relative clause opens the next condition: "stations that did
            # not record any Refusal had two or more Breakdowns".
            joiner = ""
            continue
        p.i = keep
        break
    return preds, daily


def _opens(p: _Parser) -> bool:
    w = p.low()
    if w in _PAST or w in _PRESENT or w in ("never", "with", "without", "having"):
        return True
    if OCCURRENCE_PHRASES.get((w, p.low(1))) in ("past", "present"):
        return True
    return w in _AUX and p.low(1) == "not"


def _grain(p: _Parser) -> str:
    """One peak grain: "on the same day", "per day", "by one station", "in any network". In a
    peak, "per day" and "each day" name the groups the peak ranges over."""
    keep = p.i
    if p.one({"per", "each"}):
        x = p.at()
        if x is not None and x.kind in ("day", "entity", "place"):
            p.i += 1
            return {"day": "day", "entity": "entity", "place": "area"}[x.kind]
        raise _Refuse("grain")
    if p.daymod():
        return "day"
    if p.one(_GRAIN_PREP):
        for words in _GROUP_DET:
            if p.seq(words):
                x = p.at()
                if x is not None and x.kind in ("entity", "place"):
                    p.i += 1
                    return "entity" if x.kind == "entity" else "area"
                break
    p.i = keep
    return ""


@dataclass(frozen=True)
class _Parsed:
    head: str  # entities, rows, peak or report
    preds: list[Pred]  # the qualifying predicates (entities, report), or the one counted reference
    daily: bool = False
    keys: tuple[str, ...] = ()
    head_end: int = 0  # the lexeme index where the head ends
    report: Pred | None = None  # the reported events of a qualified population
    measure: str = "rows"  # rows (a count) or cents (a signed total of the amount field)


def _counted_reference(p: _Parser) -> Pred:
    """An event reference with its own place and per-event amount, as one reported phrase."""
    start = p.i
    state, area, _ = _reference(p)
    amount = _amount(p)
    if p.one(_BE):
        if not p.event_verb():
            raise _Refuse("rows-verb")
    else:
        p.event_verb()
    after = p.place()
    if after >= 0:
        if area >= 0:
            raise _Refuse("place")
        area = after
    if amount is not None and area >= 0:
        raise _Refuse("place-and-amount")
    end = p.i
    while p.whole():
        pass
    return Pred(state, area, amount, 1, None, start, end)


def _measure_noun(p: _Parser) -> str:
    """The released field a total reads: the signed amount (cents) or the unsigned quantity
    (units), from its own label. "" when neither is written."""
    x = p.take("cents") or p.take("units")
    return "" if x is None else x.kind


def _qualified_by(p: _Parser) -> tuple[list[Pred], bool]:
    """The population after its entity noun, refused at day grain: a daily qualification with
    a report over every event of the entity has two grains (see span_reader.two_grain)."""
    preds, daily = _population(p)
    if daily:
        raise _Refuse("two-grain")
    return preds, daily


def _peak_keys(p: _Parser, written: tuple[str, ...] = ()) -> tuple[str, ...]:
    """The peak's grouping keys: those written before its measure ("single-day"), then up to two
    grains after it. A key written twice is refused."""
    keys: list[str] = list(written)
    for _ in range(2):
        while p.whole():
            pass  # "across all networks": the whole population, never a key
        unit = _grain(p)
        if not unit:
            break
        if unit in keys:
            raise _Refuse("grain")
        keys.append(unit)
    while p.whole():
        pass
    if not keys:
        raise _Refuse("peak-without-grain")
    if set(keys) == {"entity", "area"}:
        raise _Refuse("grain")
    return tuple(sorted(keys, key=("entity", "area", "day").index))


def _parse(p: _Parser) -> _Parsed:
    if p.seq(("how", "many")) or p.seq(("count",)) or p.seq(("what", "is", "the", "number", "of")):
        p.one({"the"})
        if p.take("entity") is not None:
            while p.whole():
                pass  # "How many stations across all networks recorded ..."
            head_end = p.i
            preds, daily = _population(p)
            p.end()
            return _Parsed("entities", preds, daily, head_end=head_end)
        head_end = p.i
        counted = _counted_reference(p)
        if p.low() in ("by", "for", "among") and p.kind(1) == "entity":
            # "How many Leaks were recorded by stations that had exactly two Drifts?"
            p.i += 2
            preds, _ = _qualified_by(p)
            p.end()
            return _Parsed("report", preds, head_end=head_end, report=counted)
        p.end()
        return _Parsed("rows", [counted], head_end=head_end)
    if p.one({"for", "among"}):
        # "For stations with exactly two Drifts, how many Leaks were recorded / what is the total
        # adjustment of Leaks?": the qualification first, then its own report.
        p.one({"the", "all"})
        if p.take("entity") is None:
            raise _Refuse("head")
        head_end = p.i
        preds, _ = _qualified_by(p)
        p.punct(frozenset({","}))
        start = p.i
        if p.seq(("how", "many")):
            counted = _counted_reference(p)
            p.end()
            return _Parsed("report", preds, head_end=head_end, report=replace(counted, start=start))
        if p.seq(("what", "is", "the", "total")) or p.seq(("what", "was", "the", "total")):
            measure = _measure_noun(p)
            if not measure or not p.seq(("of",)):
                raise _Refuse("head")
            counted = _counted_reference(p)
            p.end()
            report = replace(counted, start=start)
            return _Parsed("report", preds, head_end=head_end, report=report, measure=measure)
        raise _Refuse("head")
    if p.seq(("what", "is", "the")) or p.seq(("what", "was", "the")):
        if p.one(_MIN_WORDS):
            raise _Refuse("min-peak")
        if p.one({"total"}):
            # "What is the total adjustment of Leaks for stations with no Drifts?"
            measure = _measure_noun(p)
            if not measure or not p.seq(("of",)):
                raise _Refuse("head")
            head_end = p.i
            counted = _counted_reference(p)
            if not (p.one({"for", "among", "by"}) and p.take("entity") is not None):
                raise _Refuse("head")
            preds, _ = _qualified_by(p)
            p.end()
            return _Parsed("report", preds, head_end=head_end, report=counted, measure=measure)
        if not p.one(_MAX_WORDS):
            raise _Refuse("head")
        # "single-day" before the measure is the peak's one-day grain ("the highest single-day
        # reading count").
        nxt = p.at(1)
        single = p.low() == "single" and nxt is not None and nxt.kind == "day" and nxt.text == "day"
        if single:
            p.i += 2
        total = bool(p.one({"total"}))
        if total or single or p.kind() in ("cents", "units"):
            # A peak of a total per group. Signed amount: only over every row ("the highest total
            # adjustment recorded on a single day"); with a row condition, which groups carry a
            # total is not written (a day without such events has none, or a zero total?), and
            # the maxima of signed totals differ, so it is refused. Unsigned quantity: a group
            # without matching rows totals zero, which never exceeds a matching group's total,
            # so a row condition is read. The total is "total" before the measure, or "summed",
            # "added up" or "in total" right after it; without one the measure is not read.
            measure = _measure_noun(p)
            restated = any(p.seq(words) for words in _TOTAL_AFTER)
            if not measure or not (total or restated):
                raise _Refuse("head")
            head_end = p.i
            state = area = -1
            if p.low() == "of":
                if measure == "cents":
                    raise _Refuse("signed-peak-scope")
                p.i += 1
                state, area, _ = _reference(p)
            p.one(_BE)
            p.event_verb()
            after = p.place()
            if after >= 0:
                if measure == "cents" or area >= 0:
                    raise _Refuse("signed-peak-scope" if measure == "cents" else "place")
                area = after
            keys = _peak_keys(p, ("day",) if single else ())
            p.end()
            pred = Pred(state, area, None, 1, None, head_end, p.i)
            return _Parsed("peak", [pred], keys=keys, head_end=head_end, measure=measure)
        if not p.seq(("number", "of")):
            raise _Refuse("head")
        head_end = p.i
        state, area, _ = _reference(p)
        p.one(_BE)
        p.event_verb()
        after = p.place()
        if after >= 0:
            if area >= 0:
                raise _Refuse("place")
            area = after
        keys = _peak_keys(p)
        p.end()
        pred = Pred(state, area, None, 1, None, head_end, p.i)
        return _Parsed("peak", [pred], keys=keys, head_end=head_end)
    raise _Refuse("head")


# --- Lowering: the restatement and the program texts ------------------------------------------------


def _plural(word: str) -> str:
    if word.endswith("y") and len(word) > 1 and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    if word.endswith(("ch", "sh", "x", "ss", "s", "z")):
        return word + "es"
    return word + "s"


def _phrase_plural(label: str) -> str:
    words = label.split()
    return " ".join([*words[:-1], _plural(words[-1])])


class _Writer:
    """Numbers values (pN) and integers (nN) in the restatement's reading order, as grounding does:
    a released value keeps its first number, each written integer gets the next one."""

    def __init__(self, r: Release):
        self.r = r
        self.e = r.detail if isinstance(r, RelatedRelease) else r
        self.values: dict[str, int] = {}
        self.numbers = 0

    def value(self, token: str) -> str:
        if token not in self.values:
            self.values[token] = len(self.values) + 1
        return f"p{self.values[token]}"

    def number(self) -> str:
        self.numbers += 1
        return f"n{self.numbers}"

    def noun(self, plural: bool) -> str:
        head = _name(self.e.item).split()[-1]
        return _plural(head) if plural else head

    def reference(self, pred: Pred, plural: bool, place: bool = True) -> tuple[str, list[str]]:
        """The written event reference and the program row of its atoms, in reading order."""
        words: list[str] = []
        row: list[str] = []
        if pred.state >= 0:
            words.append(self.e.states[pred.state][0])
            row.append(self.value(f"@s{pred.state}"))
        words.append(self.noun(plural))
        if pred.amount is not None:
            op, n = pred.amount
            written = {"lt": "less than"}.get(op, _WRITTEN[op])
            words.append(f"costing {written} {n} cents")
            row.append(self.number() + "(cents)")
        if place and pred.area >= 0:
            words.append("at " + self.e.permitted_areas[pred.area])
            row.append(self.value(f"@a{pred.area}"))
        return " ".join(words), row


def _join(parts: list[str]) -> str:
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def _row(row: list[str]) -> str:
    return " and ".join(row)


def _entities(r: Release, preds: list[Pred], daily: bool) -> tuple[str, str]:
    w = _Writer(r)
    parts, tests = _qualify(w, preds)
    verb = "had" if any(x.hi == 0 for x in preds) else "recorded"
    entity = _phrase_plural(_name(w.e.entity))
    tail = " on the same day" if daily else ""
    text = f"How many {entity} {verb} {_join(parts)}{tail}?"
    group = "group entity+day" if daily else "group entity"
    report = "distinct(entity)" if daily else "groups"
    return text, f"{group}; qualify {' and '.join(tests)}; report {report}"


def _report(r: Release, preds: list[Pred], report: Pred, measure: str) -> tuple[str, str]:
    """A report over the qualifying entities' own events: the qualifier's tests restrict the
    entities, and the report's row predicate restricts only the reported events."""
    w = _Writer(r)
    entity = _phrase_plural(_name(w.e.entity))
    if measure == "rows":
        # The reported events first, as written: "How many Leak checks were recorded by
        # stations that had ...".
        text, row = w.reference(report, plural=True, place=False)
        place = ""
        if report.area >= 0:
            place = " at " + w.e.permitted_areas[report.area]
            row.append(w.value(f"@a{report.area}"))
        parts, tests = _qualify(w, preds)
        said = f"How many {text} were recorded{place} by {entity} that had {_join(parts)}?"
        reported = f"rows({_row(row)})" if row else "rows"
    else:
        # The qualification first: "For stations with ..., what is the total adjustment of ...".
        parts, tests = _qualify(w, preds)
        text, row = w.reference(report, plural=True)
        label = _field_label(w.e, measure)
        said = f"For {entity} with {_join(parts)}, what is the total {label} of {text}?"
        reported = f"sum({measure},{_row(row)})" if row else f"sum({measure})"
    return said, f"group entity; qualify {' and '.join(tests)}; report {reported}"


def _field(e, measure: str) -> str:
    """The released field a total reads: the amount (cents) or the quantity (units)."""
    return {"cents": e.fields[5], "units": e.fields[4]}.get(measure, "")


def _field_label(e, measure: str) -> str:
    """The field's own label, as the release names it."""
    return _name(_field(e, measure)).removesuffix(" cents")


def _qualify(w: _Writer, preds: list[Pred]) -> tuple[list[str], list[str]]:
    """The written conditions and their program tests, numbered in reading order."""
    # Absences first: a conjunction of conditions on one entity does not depend on its order.
    ordered = sorted(preds, key=lambda x: 0 if x.hi == 0 else 1)
    parts: list[str] = []
    tests: list[str] = []
    for pred in ordered:
        if pred.hi == 0:
            text, row = w.reference(pred, plural=False)
            parts.append("no " + text)
            tests.append(f"none({_row(row)})")
        elif pred.lo == 1 and pred.hi is None:
            text, row = w.reference(pred, plural=False)
            parts.append("a " + text)
            tests.append(f"any({_row(row)})")
        else:
            if pred.written is not None:
                written, n = _WRITTEN[pred.written[0]], pred.written[1]
            elif pred.hi is None:
                written, n = "at least", pred.lo
            elif pred.lo == 0:
                written, n = "at most", pred.hi
            elif pred.lo == pred.hi:
                written, n = "exactly", pred.lo
            else:
                raise _Refuse("range")
            bound = w.number()
            text, row = w.reference(pred, plural=n != 1)
            parts.append(f"{written} {n} {text}")
            measure = f"rows({_row(row)})" if row else "rows"
            tests.append(f"{bound}({measure})")
    return parts, tests


def _rows(r: Release, pred: Pred) -> tuple[str, str]:
    w = _Writer(r)
    text, row = w.reference(pred, plural=True, place=False)
    place = ""
    if pred.area >= 0:
        place = " at " + w.e.permitted_areas[pred.area]
        row.append(w.value(f"@a{pred.area}"))
    measure = f"rows({_row(row)})" if row else "rows"
    return f"How many {text} were recorded{place}?", f"report {measure}"


def _peak(r: Release, pred: Pred, keys: tuple[str, ...], measure: str = "rows") -> tuple[str, str]:
    w = _Writer(r)
    text, place = "", ""
    row: list[str] = []
    if measure != "cents" and (measure == "rows" or pred.state >= 0 or pred.area >= 0):
        if measure == "rows" or pred.state >= 0:
            text, row = w.reference(pred, plural=True, place=False)
        if pred.area >= 0:
            place = " at " + w.e.permitted_areas[pred.area]
            row.append(w.value(f"@a{pred.area}"))
    grains: list[str] = []
    if "entity" in keys:
        grains.append("by one " + _name(w.e.entity))
    if "area" in keys:
        grains.append("in one " + _name(w.e.fields[7]).removesuffix(" name"))
    if "day" in keys:
        grains.append("on the same day")
    if measure in ("cents", "units"):
        label = _field_label(w.e, measure)
        total = f"sum({measure},{_row(row)})" if row else f"sum({measure})"
        program = f"group {'+'.join(keys)}; report max({total})"
        of = f" of {text}" if text else ""
        return f"What is the highest total {label}{of} recorded{place} {' '.join(grains)}?", program
    reported = f"rows({_row(row)})" if row else "rows"
    program = f"group {'+'.join(keys)}; report max({reported})"
    return f"What is the highest number of {text} recorded{place} {' '.join(grains)}?", program


def _binding(x: Pred) -> str:
    return f"state {x.state}, place {x.area}, amount {x.amount}, count {x.lo}..{x.hi}, clause {x.clause}"


def _edits(question: str, lx: list[Lex], found: _Parsed, text: str) -> tuple[Edit, ...]:
    """The evidence of the restatement: consecutive source ranges covering every lexeme, each
    with its typed role (head, predicate, report). Their replacement texts are not spliced: the
    restatement is written whole from the typed reading."""
    marks: list[tuple[int, str, str]] = [(0, "chart:head", "the head of the question")]
    if found.head == "report":
        # The qualifying predicates and the reported events, each from its own first lexeme.
        marks += [(x.start, "chart:predicate", _binding(x)) for x in found.preds]
    else:
        # The connector after the head belongs to the first predicate.
        marks.append((found.head_end, "chart:predicate", _binding(found.preds[0])))
        marks += [(x.start, "chart:predicate", _binding(x)) for x in found.preds[1:]]
    if found.report is not None:
        marks.append((found.report.start, "chart:report", f"{found.measure} of " + _binding(found.report)))
    marks.sort(key=lambda m: m[0])
    out: list[Edit] = []
    for n, (a, role, binding) in enumerate(marks):
        b = marks[n + 1][0] if n + 1 < len(marks) else len(lx)
        if a >= b:
            continue
        lo, hi = lx[a].start, lx[b - 1].end
        out.append(Edit(lo, hi, question[lo:hi], text, role, binding, "typed constituent of the chart"))
    return tuple(out)


def read(question: str, release: Release) -> Chart | None:
    """The chart's typed reading of the question, or None when any part of it is not read."""
    return _read(question, release)[0]


def refusal(question: str, release: Release) -> str:
    """Why the chart does not read the question ("" when it does)."""
    return _read(question, release)[1]


_Key = tuple[str, str]
_MISSING = object()


class _Results:
    """A bounded map of completed, immutable results, shared safely across threads.

    Only finished results are ever stored: nothing provisional is visible to another caller.
    Reads, writes and eviction hold one short lock and never run a computation under it, so
    unrelated requests stay concurrent and no reentrant call can deadlock. The first result
    published for a key wins; every computation of a key is deterministic, so a concurrent
    duplicate is identical. The oldest entry is evicted beyond the bound.
    """

    def __init__(self, size: int):
        self._size = size
        self._lock = threading.Lock()
        self._data: OrderedDict[_Key, object] = OrderedDict()

    def get(self, key: _Key) -> object:
        with self._lock:
            if key not in self._data:
                return _MISSING
            self._data.move_to_end(key)
            return self._data[key]

    def put(self, key: _Key, value: object) -> object:
        with self._lock:
            if key in self._data:
                return self._data[key]
            self._data[key] = value
            while len(self._data) > self._size:
                self._data.popitem(last=False)
            return value

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)


_READS = _Results(_CACHE_SIZE)
_ACTIVE = _Results(_CACHE_SIZE)
# The keys this context (one thread, one call chain) is deciding right now. While a question is
# being decided, its own nested calls read the lexical form; no other thread or later call sees
# that, and the entry is always removed on the way out, exceptions included.
_DECIDING: ContextVar[frozenset[tuple[_Key, int]]] = ContextVar("span_chart_deciding", default=frozenset())


def clear() -> None:
    """Forget every completed result (a fresh process state; used by tests)."""
    _READS.clear()
    _ACTIVE.clear()


def _key(question: str, release: Release) -> _Key:
    """A cache key: the question and the checked release's full contents."""
    return question, repr(_checked(release))


@contextmanager
def deciding(question: str, release: Release) -> Iterator[None]:
    """While inside, this context reads the question as its lexical form (the chart's decision
    in progress); the guard is local to the calling context and thread and always unwound."""
    mark = (_key(question, release), threading.get_ident())
    token = _DECIDING.set(_DECIDING.get() | {mark})
    try:
        yield
    finally:
        _DECIDING.reset(token)


def _in_decision(key: _Key) -> bool:
    return (key, threading.get_ident()) in _DECIDING.get()


def _read(question: str, release: Release) -> tuple[Chart | None, str]:
    try:
        key = _key(question, release)
    except _ERRORS:
        return None, "release"
    held = _READS.get(key)
    if held is not _MISSING:
        assert isinstance(held, tuple)
        return held
    try:
        found: tuple[Chart | None, str] = (_build(question, _checked(release)), "")
    except _Refuse as exc:
        found = (None, exc.reason)
    except _ERRORS:
        found = (None, "unreadable")
    published = _READS.put(key, found)
    assert isinstance(published, tuple)
    return published


def _in_whole(question: str, r: Release, lx: list[Lex], wholes: list[tuple[int, int, str]]) -> bool:
    """Whether the question names no foreign place once the whole-population restatements the
    parser read are taken out: the place it names is a word of one of them."""
    out = question
    for a, b, _ in sorted(wholes, reverse=True):
        out = out[: lx[a].start] + " " * (lx[b - 1].end - lx[a].start) + out[lx[b - 1].end :]
    return bool(wholes) and foreign_place(out, r) is None


def _build(question: str, r: Release) -> Chart:
    foreign = foreign_place(question, r)
    if context_hazard(question) is not None:
        raise _Refuse("hazard")
    try:
        lx = lexemes(question, r)
        for x in lx:
            if x.kind in ("other", "ambiguous"):
                raise _Refuse(f"{x.kind}:{x.text}")
        parser = _Parser(lx)
        found = _parse(parser)
    except _Refuse:
        if foreign is not None:
            raise _Refuse("hazard") from None
        raise
    if foreign is not None and not _in_whole(question, r, lx, parser.wholes):
        # A place outside the release; only a word of a whole-population restatement read above
        # ("across the whole network") is not one.
        raise _Refuse("hazard")
    preds = found.preds
    if found.daily and any(x.lo == 0 for x in preds):
        raise _Refuse("absence-on-one-day")
    if len(preds) > 1 and any(x.multiplied for x in preds):
        # "a Leak check and Drift checks at least twice": whether the count covers both is not
        # written.
        raise _Refuse("multiplier-scope")
    if found.head == "entities":
        text, program = _entities(r, preds, found.daily)
    elif found.head == "rows":
        text, program = _rows(r, preds[0])
    elif found.head == "peak":
        text, program = _peak(r, preds[0], found.keys, found.measure)
    else:
        assert found.report is not None
        if isinstance(r, RelatedRelease):
            raise _Refuse("parent-report")  # a parent's own amount and coverage are not read here
        text, program = _report(r, preds, found.report, found.measure)
    edits = _edits(question, lx, found, text)
    e = r.detail if isinstance(r, RelatedRelease) else r
    wholes = tuple(
        (
            question[lx[a].start : lx[b - 1].end],
            "+".join("area" if part == "place" else part for part in kind.split("+")),
        )
        for a, b, kind in parser.wholes
    )
    return Chart(
        question,
        found.head,
        tuple(preds),
        found.daily,
        found.keys,
        text,
        (program,),
        edits,
        found.report,
        found.measure,
        _field(e, found.measure),
        wholes,
    )


# --- The structure's own obligations, read from a typed plan ----------------------------------------


def _leaves(node: object) -> list[object] | None:
    """The conjuncts of a row predicate, or None when it is not a plain conjunction."""
    if isinstance(node, list) and node[:1] == ["and"]:
        out: list[object] = []
        for x in node[1:]:
            inner = _leaves(x)
            if inner is None:
                return None
            out += inner
        return out
    if isinstance(node, list) and len(node) == 3 and node[0] in ("eq", "ge", "gt", "le", "lt"):
        op, name, value = node
        if isinstance(value, int) and not isinstance(value, bool):
            if op == "gt":
                return [["ge", name, value + 1]]
            if op == "lt":
                return [["le", name, value - 1]]
        return [node]
    return None


def _atoms(node: object) -> frozenset[str] | None:
    leaves = _leaves(node)
    return None if leaves is None else frozenset(json.dumps(x, sort_keys=True) for x in leaves)


def _expected_atoms(pred: Pred, r: Release) -> frozenset[str]:
    leaves: list[object] = []
    if pred.state >= 0:
        leaves.append(atom(f"@s{pred.state}", r))
    if pred.area >= 0:
        leaves.append(atom(f"@a{pred.area}", r))
    if pred.amount is not None:
        leaves.append([pred.amount[0], "cents", pred.amount[1]])
    found = _atoms(["and", *leaves]) if leaves else frozenset()
    assert found is not None
    return found


_Span = tuple[int, int | None]


def _merge(items: list[tuple[frozenset[str], int, int | None]]) -> dict[frozenset[str], _Span]:
    out: dict[frozenset[str], _Span] = {}
    for atoms, lo, hi in items:
        if atoms in out:
            a, b = out[atoms]
            lo = max(lo, a)
            hi = b if hi is None else (hi if b is None else min(hi, b))
        out[atoms] = (lo, hi)
    return out


def _bounds(cond: object, outs: dict) -> dict[str, tuple[int, int | None]] | None:
    """The interval each aggregate is bounded to by a conjunction of integer comparisons."""
    leaves = _leaves(cond)
    if leaves is None:
        return None
    out: dict[str, tuple[int, int | None]] = {}
    for leaf in leaves:
        if not (isinstance(leaf, list) and isinstance(leaf[1], str) and leaf[1] in outs):
            return None
        op, name, value = leaf
        if not isinstance(value, int):
            return None
        lo, hi = {"ge": (value, None), "le": (0, value), "eq": (value, value)}[op]
        a, b = out.get(name, (0, None))
        out[name] = (max(lo, a), hi if b is None else (b if hi is None else min(hi, b)))
    return out


def _counted(spec: object, prefix: frozenset[str]) -> frozenset[str] | None:
    if spec == ["count"]:
        return prefix
    if isinstance(spec, list) and len(spec) == 2 and spec[0] == "count_if":
        atoms = _atoms(spec[1])
        return None if atoms is None else prefix | atoms
    return None


def _summed(spec: object, field: str = "cents") -> frozenset[str] | None:
    """The row atoms of a total of one released field (cents: the signed amount; units: the
    unsigned quantity): sum(field) or sum(if(P, field, 0))."""
    if spec == ["sum", field]:
        return frozenset()
    if not (isinstance(spec, list) and len(spec) == 2 and spec[0] == "sum"):
        return None
    inner = spec[1]
    if isinstance(inner, list) and len(inner) == 4 and inner[0] == "if" and inner[2:] == [field, 0]:
        return _atoms(inner[1])
    return None


def _report_met(chart: Chart, steps: list, plan: dict, r: Release) -> bool:
    """A report over the qualifying entities' events: one per-entity grouping, the qualifier's
    bounds on their own aggregates, and the result the total of one separate aggregate whose
    row predicate is exactly the report's own (a qualifier value never restricts it, and a
    report value never restricts the qualification)."""
    assert chart.report is not None
    if len(steps) != 2 or steps[0][0] != "group" or steps[1][0] != "filter" or len(steps[1]) != 2:
        return False
    _, keys, outs = steps[0]
    result = plan.get("result")
    if keys != ["entity"] or not isinstance(outs, dict) or not isinstance(result, list):
        return False
    if len(result) != 2 or result[0] != "sum" or result[1] not in outs:
        return False
    reported = result[1]
    # One aggregate may serve both only when its atoms are both roles' own (checked below).
    bounds = _bounds(steps[1][1], outs)
    if bounds is None:
        return False  # a condition that is not a bound on a count
    found: list[tuple[frozenset[str], int, int | None]] = []
    for name, interval in bounds.items():
        atoms = _counted(outs[name], frozenset())
        if atoms is None:
            return False
        found.append((atoms, *interval))
    expected = _merge([(_expected_atoms(x, r), x.lo, x.hi) for x in chart.preds])
    if _merge(found) != expected:
        return False
    want = _expected_atoms(chart.report, r)
    spec = outs[reported]
    got = _counted(spec, frozenset()) if chart.measure == "rows" else _summed(spec, chart.measure)
    return got == want


def met(chart: Chart, plan: object, release: Release) -> bool:
    """Whether a typed plan states exactly the chart's obligations: its grain, its report, and
    per predicate the same row atoms and the same interval of matching events. Read from the
    plan's own steps, independently of the restatement and of every other reader."""
    r = _checked(release)
    if not isinstance(plan, dict):
        return False
    expected = _merge([(_expected_atoms(x, r), x.lo, x.hi) for x in chart.preds])
    parent = plan.get("grain") == "parent"
    steps = [s for s in plan.get("steps", []) or [] if isinstance(s, list) and s]
    if chart.head == "report":
        # Every row filter before grouping would restrict the qualification too: never accepted.
        return not parent and not plan.get("before") and _report_met(chart, steps, plan, r)
    before = plan.get("before", []) if parent else []
    if not parent:
        while steps and steps[0][0] == "filter":
            before.append(steps.pop(0))
    prefix: frozenset[str] = frozenset()
    for s in before:
        if not (isinstance(s, list) and len(s) == 2 and s[0] == "filter"):
            return False
        atoms = _atoms(s[1])
        if atoms is None:
            return False
        prefix |= atoms
    if prefix and any(lo == 0 for lo, _ in expected.values()):
        return False  # a row filter before grouping would drop the entities an absence counts
    if chart.head == "entities":
        if parent:
            outs = plan.get("rollup", {})
            filters = steps
            result_ok = plan.get("result") == ["count"]
            keys_ok = not chart.daily
        else:
            if not steps or steps[0][0] != "group":
                return False
            _, keys, outs = steps[0]
            filters = steps[1:]
            want = ["day", "entity"] if chart.daily else ["entity"]
            keys_ok = sorted(keys) == want
            result_ok = plan.get("result") == ["distinct", "entity"]
        if isinstance(release, RelatedRelease) and not parent and any(lo == 0 for lo, _ in expected.values()):
            return False  # a parent with no rows meets an absence only at parent grain
        if not (keys_ok and result_ok and isinstance(outs, dict) and len(filters) == 1):
            return False
        if filters[0][0] != "filter" or len(filters[0]) != 2:
            return False
        bounds = _bounds(filters[0][1], outs)
        if bounds is None:
            return False
        found: list[tuple[frozenset[str], int, int | None]] = []
        for name, interval in bounds.items():
            atoms = _counted(outs[name], prefix)
            if atoms is None:
                return False
            found.append((atoms, *interval))
        return _merge(found) == expected
    (pred,) = chart.preds
    want_atoms = _expected_atoms(pred, r)
    if parent:
        return False
    if chart.head == "rows":
        if not steps:
            return plan.get("result") == ["count"] and prefix == want_atoms
        if len(steps) != 1 or steps[0][0] != "group" or steps[0][1] != []:
            return False
        outs = steps[0][2]
        result = plan.get("result")
        if not (isinstance(outs, dict) and isinstance(result, list) and result[:1] == ["sum"]):
            return False
        return _counted(outs.get(result[1]), prefix) == want_atoms
    if len(steps) != 2 or steps[0][0] != "group" or steps[1][0] != "group" or steps[1][1] != []:
        return False
    keys, outs = steps[0][1], steps[0][2]
    peak = steps[1][2]
    result = plan.get("result")
    if sorted(keys) != sorted(chart.keys) or not isinstance(peak, dict) or len(peak) != 1:
        return False
    ((name, spec),) = peak.items()
    if not (isinstance(spec, list) and spec[:1] == ["max"] and result == ["sum", name]):
        return False
    if not isinstance(outs, dict):
        return False
    if chart.measure == "cents":
        # A signed total over every row of each group: no row filter may drop a group.
        return not prefix and _summed(outs.get(spec[1]), "cents") == frozenset()
    if chart.measure == "units":
        # An unsigned quantity: a group without matching rows totals zero, which never exceeds
        # a matching group's total, so the row condition may be a filter or a conditional sum.
        summed = _summed(outs.get(spec[1]), "units")
        return summed is not None and prefix | summed == want_atoms
    return _counted(outs.get(spec[1]), prefix) == want_atoms


# --- When the chart reads ----------------------------------------------------------------------------


def legacy_reads(question: str, r: Release) -> bool:
    """Whether the span path composes the question from its lexical form, or names a binding
    refusal for it (which the chart never overrides).

    Runs inside `deciding`, so the composition, the reading and every guard here read the
    lexical form, in this context only; nothing is published for the question by this call."""
    with deciding(question, r):
        return _legacy(question, r)


def _legacy(question: str, r: Release) -> bool:
    from trial import span_compose, span_reader, span_scope

    found = span_compose._compose(question, r)
    if found.options:
        return True
    if found.reason.startswith("unsupported") or ":unsupported" in found.reason:
        return True
    if any("unsupported:" in verdict for _, verdict in found.candidates):
        return True
    reading = span_reader.reading(question, r)
    return reading.reason in span_scope.BINDING or reading.reason.startswith("unsupported")


def active(question: str, release: Release, lexical: str) -> Chart | None:
    """The chart reading the span path uses instead of the lexical normal form, or None.

    Only where the chart reads the whole question and the span path does not compose its lexical
    normal form (`legacy_reads`). While that is being decided, the deciding context reads the
    question as its lexical form (`deciding`), so the decision never reads itself; only the
    completed decision is published, and a failed one is not published at all."""
    key = _key(question, release)
    if _in_decision(key):
        return None
    held = _ACTIVE.get(key)
    if held is not _MISSING:
        assert held is None or isinstance(held, Chart)
        return held
    chart = read(question, release)
    found = None
    if chart is not None and chart.text != lexical:
        try:
            if not legacy_reads(question, _checked(release)):
                found = chart
        except _ERRORS:
            return None  # not a completed decision: recomputed by the next caller
    published = _ACTIVE.put(key, found)
    assert published is None or isinstance(published, Chart)
    return published


def summary(chart: Chart | None, reason: str = "") -> dict:
    """The audit form of a chart reading."""
    if chart is None:
        return dict(read=False, reason=reason)
    return dict(
        read=True,
        head=chart.head,
        predicates=[
            dict(state=x.state, area=x.area, amount=x.amount, low=x.lo, high=x.hi) for x in chart.preds
        ],
        daily=chart.daily,
        keys=list(chart.keys),
        report=None
        if chart.report is None
        else dict(state=chart.report.state, area=chart.report.area, amount=chart.report.amount),
        measure=chart.measure,
        field=chart.field,
        wholes=[dict(source=s, unit=u) for s, u in chart.wholes],
        text=chart.text,
        programs=list(chart.programs),
    )
