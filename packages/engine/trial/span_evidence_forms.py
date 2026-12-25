"""Clarifications of the evidence reader that are read by their structure.

The clause reader (span_evidence_clauses) reads a clause through the words of one topic. The forms
here are read through their shape, so the words an author chooses inside them matter less:

    void       "if no room qualifies, the answer is 0", "giving 0 if there are none", "0 if fewer
               than two wings have inspections": an opener, a condition that says nothing is there,
               and a consequent that is 0. Every release value and every number of the
               condition must be one of the plan's own, and its other words are words of
               absence, plain words or words of a closed list: an unknown word leaves the clause
               unread. "If they are equal, answer 0" is the same shape with a level condition
    fill       "a wing with no 2025 inspections counts as 0 cents": a group without rows and the
               value it takes
    level      "equal numbers of Drift and Leak checks do not count": two level quantities and
               whether they count
    basis      "use the check_day date to decide the weekday": the day field of the rows named as
               what decides the weekday
    minus      "if Pulley has more, give a negative number", "with the result negative if Osprey
               made more": one named value, a comparative behind it and the word "negative"
    scope      "whatever its outcome", "regardless of result code or fee", "of any kind", "over
               all days": an opener and the dimensions it leaves open; true of a plan that puts
               no condition on them

Three things are read inside a clause of main content and taken out of it (`inline`): the form of
the answer ("as a single integer", "as a whole number of visits"), amounts taken as they stand
("exactly as stored", "signed amounts"), and an open dimension ("whatever its outcome", "of any
kind").

`lead` drops a connective that opens a clause ("where credit notes count as negative amounts"),
and `tail` cuts a clause of main content before a connective when everything behind it is a
clarification ("... in 2025 counting every visit once").

A form never changes a plan. It agrees with the plan (`span_evidence_notes.agrees`) or the plan is
dropped.
"""

from __future__ import annotations

from collections.abc import Callable

from trial.span_evidence_clauses import _AHEAD, _NEGATORS, _PLAIN, _Clause
from trial.span_evidence_notes import Note
from trial.span_evidence_terms import ROWID, WDAY, WINDOW, P, Unit
from trial.span_staged_terms import (
    AREA,
    AREAN,
    BUDGET,
    CENTS,
    DATE,
    DAY,
    ENT,
    FLAG,
    FLAGADJ,
    ITEM,
    NUM,
    REGIONN,
    ROW,
    STATE,
    STATUS,
    UNITS,
    UNITW,
    WORD,
    ZONE,
    Tok,
)


def _set(text: str) -> frozenset[str]:
    return frozenset(text.split())


_OPEN = _set("if when where whenever should")
_ANSWER = _set(
    """
    answer result output figure total count value number difference gap spread it that this outcome
    response
    """
)
_SAY = _set(
    """
    answer answers return returns give gives say says report reports output outputs write respond show
    use state put enter giving returning answering reporting saying using
    """
)
_LINK = _set(
    """
    is are be should will would must shall then simply just as with a an the plain back equals becomes
    stays remains to still also too
    """
)
_LEAD_IN = _set("and or but so then also otherwise with while")
_AFTER = _set("as the answer result too then in that case instead of an error")
_ABSENCE = _set("no none nothing nobody neither without empty")
_PRONOUNS = _set("none nothing nobody neither empty")
_ANCHORS = _set(
    """
    such matching qualifying rows row data record records entries entry result results match matches
    one ones either them these those remain remains left qualify qualifies meets meet exists exist
    """
)
_LEVEL = _set("same equal equally tie ties tied level identical")
# The words a condition of an empty-set rule may hold beside the words of absence, the plain
# words and the terms of the release: they say that something is there, matches or is level.
_COND_OK = _set(
    """
    qualified matched existed remaining satisfy satisfies satisfied pass passes passed apply applies
    fit fits found under rule rules criteria criterion condition conditions filter filters filtered
    list lists end ends up all at any ever anything something there here whole dataset table
    period window recorded top bottom highest lowest largest smallest most fewest both two counts
    totals numbers amounts sums every each group groups
    """
)
_COND = _PLAIN | _ANCHORS | _ABSENCE | _COND_OK | _LEVEL | _NEGATORS
_GROUPS = {AREAN: "area", REGIONN: "region", ENT: "entity"}
_FILL = _set(
    """
    counts count counted as is are treated taken has have gets get a total sum of contributes given
    for with value its their the to be should still simply just then also net
    """
)
_HAS_NONE = _set("with without having has have that which had")
_LEVEL_IN = _set("counts count counted included qualifies qualify kept")
_LEVEL_OUT = _set("excluded out")
_LEVEL_OK = _LEVEL_IN | _LEVEL_OUT | _set("numbers counts totals number count total and or to as left")
_TURNS = _set(
    """
    except excepting unless other besides apart but only solely merely alone half most least twice
    double per average median mean roughly approximately about around nearly almost mostly mainly
    partly partially some few part portion percent share ratio rate proportion fraction absolute
    magnitude unsigned instead rather although whereas however
    """
)
_VALUES = (STATE, AREA, ZONE, FLAG, FLAGADJ, WDAY, DATE, WINDOW)
_NOUNS = (ENT, ITEM, ROW, ROWID, AREAN, REGIONN, DAY, STATUS)
_MEASURES = (UNITS, CENTS, BUDGET, UNITW)
_FIELDS = {UNITS: "units", CENTS: "cents", BUDGET: "budget"}

_MINUS_OK = (
    _ANSWER
    | _SAY
    | _LINK
    | _OPEN
    | _AHEAD
    | _set("negative number integer whole than of in and so comes come out below zero which case")
)

_KINDS = _set("kind kinds type types sort sorts")
_STATES = _set("status statuses state states outcome outcomes result results stage stages")
_DAYS = _set("day days date dates time times period periods year years month months weekday weekdays")
_SIGNS = _set("sign signs")
_SCOPE_SKIP = _set("its their the what which a an of each every")
_SCOPE_AFTER = _set("it is they are was were has have had be may might recorded shown carries carry")

_LEADS = _set("where while whereas and but so also thus hence here namely meaning")
OPENERS = _set(
    """
    counting treating considering taking using giving returning reporting answering with where as so
    including expressed while whatever regardless irrespective
    """
)
_TAILS = OPENERS | {"and"}

_FORM_HEADS = _set("integer number figure count value")
_FORM_MODS = _set("single signed plain whole non-negative nonnegative positive simple bare")
_AS_STORED = _set("stored recorded entered written booked given")
_SIGNED_NOUNS = _set("amount amounts value values")
_SIGNED_SUMS = _set("sum sums total totals figure figures net")


def forms(unit: Unit) -> list[Note]:
    """The clarification a clause states by its structure; empty when it is none."""
    if unit.asks and unit.whole:
        return []
    form = _Form(unit.tokens)
    if not form.readable():
        return []
    return form.void() or form.fill() or form.minus() or form.scope() or form.level() or form.basis()


def lead(unit: Unit) -> Unit | None:
    """The unit without the connective that opens it, or None when none opens it."""
    toks = unit.tokens
    i = 0
    while i < len(toks) and (
        (toks[i].kind == WORD and toks[i].text in _LEADS)
        or (i and toks[i].kind == WORD and toks[i].text == "that")
        or (toks[i].kind == P and toks[i].text == ",")
    ):
        i += 1
    if not i or i >= len(toks):
        return None
    return Unit(toks[i:], unit.sentence, unit.asks, False)


def tail(unit: Unit, stated: Callable[[Unit, int], list[Note]], joins: int) -> tuple[Unit, list[Note]]:
    """A clause of main content cut before the first connective behind which everything is a
    clarification: the content in front of it, and those clarifications."""
    toks = unit.tokens
    for i in range(1, len(toks)):
        if toks[i].kind != WORD or toks[i].text not in _TAILS:
            continue
        got = stated(Unit(toks[i:], unit.sentence, unit.asks, False), joins)
        if got and toks[i].text == "and" and any(n.values for n in got):
            continue  # "and" before a value of the release joins a condition
        if got:
            return Unit(toks[:i], unit.sentence, unit.asks, False), got
    return unit, []


def inline(toks: tuple[Tok, ...]) -> tuple[tuple[Tok, ...], list[Note]]:
    """The tokens of a clause of main content without the clarifications written inside it, and
    those clarifications."""
    found: list[Note] = []
    out = list(toks)
    for reader in (_form_phrase, _stored_phrase, _signed_phrase, _scope_phrase):
        i = 0
        while i < len(out):
            hit = reader(out, i)
            if hit is None:
                i += 1
                continue
            end, said = hit
            found += said
            del out[i:end]
    return tuple(out), found


def _word(toks: list[Tok], i: int, *texts: str) -> bool:
    return 0 <= i < len(toks) and toks[i].kind == WORD and toks[i].text in texts


def _among(toks: list[Tok], i: int, words: frozenset[str]) -> bool:
    return 0 <= i < len(toks) and toks[i].kind == WORD and toks[i].text in words


def _unit_of(t: Tok) -> str | None:
    if t.kind == ENT:
        return "entities"
    if t.kind in (ITEM, ROW):
        return "rows"
    if t.kind == UNITW:
        return str(t.value)
    if t.kind == UNITS:
        return "units"
    if t.kind in (CENTS, BUDGET):
        return "cents"
    if t.kind == DAY or (t.kind == WORD and t.text in ("day", "days")):
        return "days"
    return None


def _form_phrase(toks: list[Tok], i: int) -> tuple[int, list[Note]] | None:
    """ "as a single integer", "as a whole number of visits", "as a non-negative integer", "as a
    positive whole number" (never below zero)."""
    if not _word(toks, i, "as"):
        return None
    k = i + 1
    if _word(toks, k, "a", "an", "one", "the"):
        k += 1
    mods: set[str] = set()
    while _among(toks, k, _FORM_MODS):
        mods.add(toks[k].text)
        k += 1
    if not _among(toks, k, _FORM_HEADS):
        return None
    if toks[k].text != "integer" and not mods & {"single", "whole", "plain", "non-negative", "nonnegative"}:
        return None
    k += 1
    if _word(toks, k, "number", "count", "value"):
        k += 1
    unit = None
    if _word(toks, k, "of") and k + 1 < len(toks):
        after = k + 2 if _word(toks, k + 1, "whole", "calendar") else k + 1
        unit = _unit_of(toks[after]) if after < len(toks) else None
        if unit is None:
            return None
        k = after + 1
    said = [Note("format", (unit,))]
    if mods & {"non-negative", "nonnegative", "positive"}:
        said.append(Note("format_floor", ()))
    return k, said


def _stored_phrase(toks: list[Tok], i: int) -> tuple[int, list[Note]] | None:
    """ "exactly as stored", "as they are recorded": amounts are taken as they stand."""
    k = i + 1 if _word(toks, i, "exactly", "just", "precisely") else i
    if not _word(toks, k, "as"):
        return None
    k += 1
    if _word(toks, k, "they", "it") and _word(toks, k + 1, "are", "is", "stand", "stands", "were", "was"):
        k += 2
        if _among(toks, k, _AS_STORED):
            k += 1
    elif _among(toks, k, _AS_STORED):
        k += 1
    else:
        return None
    return k, [Note("sign", ((), "in"))]


def _signed_phrase(toks: list[Tok], i: int) -> tuple[int, list[Note]] | None:
    """ "signed amounts", "the signed sum": the word of sign, and a noun that only names amounts."""
    if not _word(toks, i, "signed"):
        return None
    if _among(toks, i + 1, _SIGNED_NOUNS):
        beside = i + 2 < len(toks) and toks[i + 2].kind in (CENTS, BUDGET)
        before = i and toks[i - 1].kind in (CENTS, BUDGET)
        return (i + 1 if beside or before else i + 2), [Note("sign", ((), "in"))]
    if _among(toks, i + 1, _SIGNED_SUMS):
        return i + 1, [Note("sign", ((), "in"))]
    return None


def _scope_phrase(toks: list[Tok], i: int) -> tuple[int, list[Note]] | None:
    """An open dimension written inside a clause: "whatever its outcome", "of any kind"."""
    start = _scope_open(toks, i, inside=True)
    if start is None:
        return None
    read = _dimensions(toks, start[0], start[1])
    if read is None:
        return None
    end, dims = read
    return end, [Note("scope", tuple(sorted(dims)))]


def _scope_open(toks: list[Tok], i: int, inside: bool) -> tuple[int, bool] | None:
    """Where the dimensions start behind an opener at i, and whether places may be named. Inside
    a clause of main content only the openers that cannot be a grouping are read."""
    if _word(toks, i, "whatever", "whichever"):
        return i + 1, True
    if _word(toks, i, "regardless", "irrespective") and _word(toks, i + 1, "of"):
        return i + 2, True
    if _word(toks, i, "no") and _word(toks, i + 1, "matter"):
        return i + 2, True
    if _word(toks, i, "of") and _word(toks, i + 1, "any", "every", "all") and _among(toks, i + 2, _KINDS):
        return i + 2, False
    if inside:
        return None
    if _word(toks, i, "of", "in", "with", "for", "at", "on", "across", "over") and _word(
        toks, i + 1, "any", "every", "all"
    ):
        return i + 2, False
    return None


def _dimension(t: Tok, places: bool) -> str | None:
    if t.kind == STATUS or (t.kind == WORD and t.text in _STATES):
        return "state"
    if t.kind == WORD and t.text in _KINDS:
        return "kind"
    if t.kind == DAY or (t.kind == WORD and t.text in _DAYS):
        return "days"
    if t.kind in _FIELDS:
        return _FIELDS[t.kind]
    if t.kind == WORD and t.text in _SIGNS:
        return "sign"
    if places and t.kind == AREAN:
        return "area"
    if places and t.kind == REGIONN:
        return "zone"
    return None


def _dimensions(toks: list[Tok], k: int, places: bool) -> tuple[int, set[str]] | None:
    """The dimensions listed from k on, joined by "and", "or" or a comma, and where they end."""
    dims: set[str] = set()
    end = k
    while True:
        while _among(toks, k, _SCOPE_SKIP):
            k += 1
        dim = _dimension(toks[k], places) if k < len(toks) else None
        if dim is None:
            break
        dims.add(dim)
        k += 1
        end = k
        if _word(toks, k, "and", "or") or (k < len(toks) and toks[k].kind == P and toks[k].text == ","):
            k += 1
        else:
            break
    return (end, dims) if dims else None


class _Form(_Clause):
    def void(self) -> list[Note]:
        """An opener, a condition that says nothing is there (or that all is level), and a
        consequent that is 0."""
        zeros = [i for i, t in enumerate(self.t) if (t.kind == NUM and t.value == 0) or self.w(i, "zero")]
        opens = [i for i in range(self.n) if self.among(i, _OPEN)]
        if len(zeros) != 1 or not opens:
            return []
        z = zeros[0]
        if opens[0] < z:
            o = opens[0]
            if not all(self.t[i].kind == P or self.among(i, _LEAD_IN) for i in range(o)):
                return []
            k = z - 1
            while k > o and (self.t[k].kind == P or self.among(k, _SAY | _ANSWER | _LINK)):
                k -= 1
            cond = range(o + 1, k + 1)
            after = range(z + 1, self.n)
        else:
            o = next(i for i in opens if i > z)
            said = _SAY | _ANSWER | _LINK | _LEAD_IN
            if not all(self.t[i].kind == P or self.among(i, said) for i in range(z)):
                return []
            cond = range(o + 1, self.n)
            after = range(z + 1, o)
        for i in after:
            t = self.t[i]
            if not (t.kind in (P, *_MEASURES, ENT, ITEM, ROW, DAY) or self.among(i, _AFTER)):
                return []
        if not cond or any(self.among(i, _TURNS | _OPEN) for i in cond):
            return []
        single = self.single(cond)
        for i in cond:
            t = self.t[i]
            if t.kind == WORD and i not in single and not isinstance(t.value, int) and t.text not in _COND:
                return []  # a word the condition is not known to hold: it may say something else
        negators = [i for i in cond if self.among(i, _NEGATORS | _PRONOUNS) and i not in single]
        absent = next((i for i in cond if self.among(i, _ABSENCE)), None)
        if absent is None:
            absent = next((i for i in cond if self.w(i, "not") and self.w(i + 1, "any", "a", "even")), None)
        found: set[int] = set()
        for i in cond:
            t = self.t[i]
            if i not in single and t.kind in (NUM, WORD) and isinstance(t.value, int) and t.text != "one":
                found.add(t.value)
        numbers = tuple(sorted(found))
        if absent is not None:
            allowed = {i for i in cond if self.among(i, _ABSENCE) or self.w(i, "nor")} | {absent}
            if any(i not in allowed for i in negators) or single or not self.anchored(absent, cond):
                return []
            return [Note("void", ("none", numbers), self.values)]
        if negators or numbers:
            return []
        if single:
            return [Note("void", ("single", ()), self.values)]
        if any(self.among(i, _LEVEL) for i in cond):
            return [Note("ties", ("zero",), self.values)]
        return []

    def fill(self) -> list[Note]:
        """A group without any row of some kind has a quantity of 0: "a wing with no 2025
        inspections counts as 0 cents". The rows it lacks are not read for content: every value
        and number among them must be one of the plan's own."""
        g = next((i for i, t in enumerate(self.t) if t.kind in _GROUPS), None)
        if g is None or not all(self.w(i, "a", "an", "any", "each", "every", "the") for i in range(g)):
            return []
        absent = g + 1
        while self.among(absent, _HAS_NONE):
            absent += 1
        if absent == g + 1 and not self.w(absent, "without"):
            if not self.w(g + 1, "without"):
                return []
        if self.w(absent - 1, "without"):
            absent -= 1
        elif not self.w(absent, "no", "zero") and not (self.w(absent, "not") and self.w(absent + 1, "any")):
            return []
        zeros = [
            i
            for i, t in enumerate(self.t)
            if i > absent and ((t.kind == NUM and t.value == 0) or self.w(i, "zero"))
        ]
        if len(zeros) != 1:
            return []
        z = zeros[0]
        if not all(self.t[i].kind in (P, *_MEASURES) for i in range(z + 1, self.n)):
            return []
        k = z - 1
        while k > absent and self.among(k, _FILL):
            k -= 1
        cond = range(absent + 1, k + 1)
        if k == z - 1 or any(self.among(i, _TURNS | _OPEN | _NEGATORS | _PRONOUNS) for i in cond):
            return []
        found: set[int] = set()
        for i in cond:
            t = self.t[i]
            if t.kind in (NUM, WORD) and isinstance(t.value, int) and t.text != "one":
                found.add(t.value)
        return [Note("fill", (_GROUPS[self.t[g].kind], tuple(sorted(found))), self.values)]

    def level(self) -> list[Note]:
        """Two compared quantities that are equal count, or do not: "a patient with equal numbers
        of Abnormal and Normal results does not count"."""
        if not self.any(_LEVEL) or self.numbers() or not self.accept(_LEVEL | _LEVEL_OK):
            return []
        self.spent = set()
        found: set[str] = set()
        for i, t in enumerate(self.t):
            if t.kind != WORD or t.text not in _LEVEL_IN | _LEVEL_OUT:
                continue
            if t.text == "out" and not self.w(i - 1, "left", "is", "are", "stays", "stay"):
                continue
            kind = "incl" if t.text in _LEVEL_IN else "excl"
            if self.negated(i):
                kind = "excl" if kind == "incl" else "incl"
            found.add(kind)
        if self.stray() or len(found) != 1:
            return []
        return [Note("level", (next(iter(found)),), self.values)]

    def single(self, cond: range) -> set[int]:
        """The positions of "fewer than two" or "only one" inside the condition."""
        for i in cond:
            if self.w(i, "fewer", "less") and self.w(i + 1, "than") and self.two(i + 2):
                return {i, i + 1, i + 2}
        return set()

    def two(self, i: int) -> bool:
        return 0 <= i < self.n and self.t[i].value == 2 and self.t[i].kind in (NUM, WORD)

    def anchored(self, absent: int, cond: range) -> bool:
        """Whether the word of absence speaks of something of the release: it is a pronoun, or a
        noun or a value of the release follows it closely."""
        if self.among(absent, _PRONOUNS):
            return True
        for i in range(absent + 1, min(absent + 5, cond.stop)):
            t = self.t[i]
            if t.kind in (*_NOUNS, *_VALUES, *_MEASURES) or self.among(i, _ANCHORS):
                return True
        return False

    def minus(self) -> list[Note]:
        """One named value, a comparative behind it, and a result that is negative then."""
        if not self.has("negative"):
            return []
        named = [i for i, t in enumerate(self.t) if t.kind in (AREA, ZONE, STATE)]
        ahead = [i for i in range(self.n) if self.among(i, _AHEAD)]
        if len(named) != 1 or len(ahead) != 1:
            return []
        v, a = named[0], ahead[0]
        if not 0 < a - v <= 4:
            return []
        slot = set(range(v + 1, a))
        for i, t in enumerate(self.t):
            if i == v or t.kind == P:
                continue
            if self.among(i, _NEGATORS):
                return []
            if i in slot:
                if t.kind not in (WORD, AREAN, REGIONN, STATUS, ITEM, ROW):
                    return []
            elif t.kind != WORD or t.text not in _MINUS_OK:
                return []
        return [Note("negative", (str(self.t[v].value),))]

    def basis(self) -> list[Note]:
        """The day field of the rows named as what decides the weekday, which every plan reads:
        "use the check_day date to decide the weekday"."""
        i = 0
        if not self.w(i, "use", "using", "take", "taking", "read", "reading"):
            return []
        i += 1 + self.w(i + 1, "the")
        if i >= self.n or self.t[i].kind != DAY:
            return []
        i += 1
        while self.w(i, "date", "dates", "field", "column", "value", "values"):
            i += 1
        if not self.w(i, "to"):
            return []
        i += 1
        if self.w(i, "work", "figure") and self.w(i + 1, "out"):
            i += 2
        elif self.w(i, "decide", "determine", "find", "tell", "get", "identify", "establish"):
            i += 1
        else:
            return []
        i += self.w(i, "the", "which", "each")
        if self.w(i, "weekday", "weekdays"):
            i += 1
        elif self.w(i, "day") and self.w(i + 1, "of") and self.w(i + 2, "the") and self.w(i + 3, "week"):
            i += 4
        else:
            return []
        return [Note("aside", ())] if i == self.n else []

    def scope(self) -> list[Note]:
        """An opener and the dimensions it leaves open, and nothing else."""
        toks = list(self.t)
        start = _scope_open(toks, 0, inside=False)
        if start is None:
            return []
        read = _dimensions(toks, start[0], start[1])
        if read is None:
            return []
        end, dims = read
        if not all(_among(toks, i, _SCOPE_AFTER) for i in range(end, len(toks))):
            return []
        return [Note("scope", tuple(sorted(dims)))]
