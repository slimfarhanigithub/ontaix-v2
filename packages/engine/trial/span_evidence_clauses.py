"""Clarification clauses of the evidence reader, read as whole units and not as word lists.

An author explains signs, repeats, bound edges, ties, empty sets and the form of the answer in
ordinary prose. A clause (a sentence, a bracketed remark, a comma clause, or one side of an "and")
is a clarification when all of this holds:

    no new content   it asks nothing, and it holds no comparison with a number, no grouping and no
                     word of order, time, arithmetic, exception or selection outside what its topic
                     reads. A state, a place, a day or a field it names is checked against the plan
                     (`span_evidence_notes.agrees`): it must be a value of the plan itself
    a topic          sign, repeat, edge, ties, empty set, format or a negative result, recognised
                     from the words that mark the topic
    one polarity     what the clause says about the topic: amounts keep their sign or are left
                     out; a row or an entity counts once; a value on a bound counts or does not;
                     ties are used as they are, give zero, or are broken by a rule; nothing gives
                     0, or an empty group counts 0 or is left out. A negation word directly before
                     a polarity word flips it. A negation that flips nothing, two polarities, or a
                     topic without a polarity is no clarification

Every word of such a clause is a plain word (an article, a preposition, an auxiliary, a pronoun,
a conjunction) or a word its topic reads. No other word is tolerated: an adverb can turn a
statement into another one ("credits partly reduce the total") and a participle can restrict a
noun ("credits issued recently"), and the reader cannot tell such a word from a harmless one. A
clause with a word no topic reads is main content, where that word is residual.

A clarification never changes a plan. It agrees with the plan or the plan is dropped.
"""

from __future__ import annotations

from collections.abc import Callable

from trial.span_evidence_items import _PRE
from trial.span_evidence_notes import MAX, MIN, Note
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
    OPENED,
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


_PLAIN = _set(
    """
    the a an is are was were be been being am of in it its their they them that this these those
    as so then there at to by for with has have had having does do did and such also too just because
    simply still we you our us your i me my please should must will would can could may might shall
    thus therefore hence note ie eg i.e e.g namely meaning means on from into here 's own itself
    themselves way case cases answer answers result results figure figures value values number
    numbers total totals sum sums count amount amounts calculation calculations question output
    data dataset set table purpose purposes rule rules comparison comparisons bound bounds limit
    limits threshold thresholds condition conditions criteria criterion use uses used using take
    takes taken taking treat treats treated treating give gives given giving report reports
    reported return returns returned say says said state stated show shows shown get gets got make
    makes made apply applies applied come comes go goes consider considered considering want wanted
    need needs
    needed stand stands work works usual normal ordinary plain simple always let lets
    """
)
_BLOCK = (
    MAX
    | MIN
    | _set(
        """
        first earliest oldest initial last latest final newest recent next previous prior following
        preceding consecutive successive adjacent subsequent again earlier later sooner same
        difference gap spread range apart minus plus times time
        add adds added adding summed summing net combined altogether overall cumulative aggregate
        together
        different distinct separate unique separately individually
        between span spans period interval stretch duration length elapsed passed
        more fewer less greater higher larger bigger longer lower smaller shorter over above below
        under beyond exceed exceeds exceeded exceeding least most than
        exactly precisely equal equals equally strictly strict inclusive exclusive
        after before since until till through within during while
        half halve halves halved halving double doubles doubled doubling twice thrice triple tripled
        multiply multiplied multiplying divide divided dividing per average averaged mean median
        percent percentage proportion ratio rate share shares shared sharing fraction round rounded
        rounding truncate truncated absolute magnitude unsigned square squared product quotient
        remainder cap capped floor ceiling weighted weighting scale scaled convert converted
        running
        week weeks month months year years hour hours minute minutes quarter quarters annual daily
        weekly monthly yearly today yesterday tomorrow now current currently past future
        unless except excepting but although though whereas otherwise instead rather aside provided
        providing only solely merely alone if when whenever where wherever whether once
        all any some none no every each both either neither several multiple many few
        top bottom best worst rank ranked ranking order ordered sort sorted alphabetical
        alphabetically ascending descending
        not never nor without cannot nothing nobody
        how what which who whom why whose
        or even however regardless
        positive negative negatives zero non-negative nonnegative non-zero nonzero
        null blank undefined missing unknown empty
        list lists name names named
        cent cents dollar dollars euro euros pound pounds penny pence pennies min mins second
        seconds metre metres meter meters kilometre kilometres kilometer kilometers gram grams
        kilogram kilograms kg litre litres liter liters cubic unit units item items piece pieces
        currency
        """
    )
)
_NEGATORS = _set(
    """
    not never no nor without cannot isn't aren't wasn't weren't don't doesn't didn't won't
    shouldn't can't mustn't needn't
    """
)
_AUX = _set(
    """
    is are was were be been being do does did will would should must can could may might to ever
    simply really actually also then get gets
    """
)
_THINGS = _set("the a an its their each every no any some this that these those our my your whose")
_PREPOSITIONS = _set(
    """
    on in at of for with by from per over under about against during within without after before
    into onto upon via through across among between beside near
    """
)
_HAVING = _set("have has had having")
_NOUNS = (ENT, ITEM, ROW, ROWID, AREAN, REGIONN, DAY, STATUS, OPENED)
_MEASURES = (UNITS, CENTS, BUDGET, UNITW)
_VALUES = (STATE, AREA, ZONE, FLAG, FLAGADJ, WDAY, DATE, WINDOW)

_MONEY = _set(
    """
    credit credits negative negatives refund refunds rebate rebates discount discounts reversal
    reversals deduction deductions correction corrections sign signs signed
    """
)
_SIGN_OK = _set(
    """
    add adds added adding summed summing net netted netting combined overall together negative
    negatives positive zero all down out against absolute magnitude unsigned minus less below
    under than lower lowers lowered lowering
    """
)
_EFFECT = _set(
    """
    reduce reduces reduced reducing lower lowers lowered lowering subtract subtracts subtracted
    subtracting decrease decreases decreased decreasing offset offsets offsetting net nets netted
    netting deduct deducts deducted deducting lessen lessens shrink shrinks reduction reductions
    """
)
_DOWN = _set("bring brings pull pulls push pushes drag drags drive drives take takes move moves")
_IN = _set(
    """
    include included includes including stay stays remain remains retained considered respected
    preserved honoured honored kept
    """
)
_COUNTS = _set("count counts counted counting")
_OUT = _set(
    """
    ignore ignored ignores ignoring exclude excluded excludes excluding drop dropped drops dropping
    skip skipped skips skipping omit omitted omits omitting disregard disregarded disregards
    disregarding remove removed removes removing discard discarded discards discarding
    """
)
_OUT_VERBS = _set("left leave leaves leaving filtered filter taken take thrown throw kept keep")
_FLIP = _set("absolute magnitude unsigned")
_STAGE_VERBS = _set("keep find select consider retain discard pick choose")
_AS_IS = _set("negative negatives is stored recorded given written entered signed usual normal")

_REPEAT_OK = _set(
    """
    once twice each every per several multiple many however regardless more than one same appear appears
    appearing times
    different distinct unique separate separately individually even if when though not or all
    how times time only whether none no again double matter matching qualifying
    """
)
_PLURAL = _set("several multiple many repeated repeat duplicate duplicated some")
_CONCEDE = _set("even however regardless whether though")

_EDGE_OK = _set("exactly precisely equal equals itself not strictly strict inclusive exclusive out or both")
_EDGE_IN = _set(
    """
    counts count counted included include includes inclusive qualifies qualify kept passes pass meets
    satisfies eligible allowed accepted enough suffices
    """
)
_EDGE_OUT = _set("excluded exclusive strict strictly fails fail ineligible rejected")
_EDGE_ALL = _set("comparison comparisons bound bounds limit limits threshold thresholds inequality end ends")
_DAY_WORDS = _set("day days date dates")

_TIE_MARKS = _set("tie ties tied tying tie-break tiebreak tie-breaker tiebreaker joint jointly")
_TIE_SHARE = _set("share shares shared sharing")
_TIES_OK = (
    MAX
    | MIN
    | _set(
        """
        if when where two three several more both either between among all any no not nothing same
        equal equally share shares shared sharing or than first last earliest alphabetical every identical
        alphabetically order smaller lower larger higher only once each zero name names than
        whether even
        """
    )
)
_TIE_USE = _set("use uses used take takes taken report reports reported keep keeps apply applies")
_TIE_WHAT = _set("shared tied same that common value count total figure amount number")
_TIE_RESULT = _set("gap difference spread range answer result")
_TIE_MATTER = _set(
    """
    matter matters change changes affect affects alter alters difference issue problem needed
    necessary required broken break breaking tie-break tiebreak tie-breaker tiebreaker
    """
)
_TIE_FINE = _set("irrelevant harmless fine")
_TIE_BREAK = _set(
    """
    alphabetical alphabetically order first last earliest smaller lower larger higher name names
    whose list listed sort sorted alphabet
    break broken breaking tie-break tiebreak tie-breaker tiebreaker prefer preferred choose chosen
    choosing pick picked picking wins win
    """
)

_ABSENT = _set("no none nothing nobody without empty neither")
_EMPTY_OK = _set(
    """
    if when where whenever no none nothing nobody without empty neither zero any all not either or
    whether even same both equal equally tie ties tied
    """
)
_LEFT_OUT = _OUT | _set("uncounted absent")
_COMPARED = frozenset(w for words, _ in _PRE for w in words if w.isalpha())

_FORMAT_MARKS = _set(
    """
    integer integers whole single plain numeric decimals decimal digits non-negative nonnegative
    """
)
# Words that mark a sentence as speaking of how the calculation is done.
MARKS = (
    _MONEY
    | _TIE_MARKS
    | _FORMAT_MARKS
    | _set("nothing none empty answer result round rounded rounding once twice positive absolute")
)
_FORMAT_OK = _set("only one single no without non-negative nonnegative not never negative")
_FORMAT_VERBS = _set(
    """
    give gives report reports return returns answer express expressed state provide provided
    write written respond output show
    """
)

_NEGATIVE_OK = _set(
    """
    negative if when more fewer less larger smaller greater higher lower bigger exceeds exceed than
    below zero whole integer number which minus
    """
)
_AHEAD = _set("more larger greater higher bigger exceeds exceed ahead leads")


def clarify(unit: Unit) -> list[Note]:
    """Every clarification the unit states, read as a whole clause; empty when it is none."""
    if unit.asks and unit.whole:
        return []
    clause = _Clause(unit.tokens)
    if not clause.readable():
        return []
    if unit.whole and clause.aside():
        return [Note("aside", ())]
    readers: tuple[Callable[[], list[Note]], ...] = (
        clause.sign,
        clause.repeat,
        clause.edge,
        clause.ties,
        clause.empty,
        clause.form,
        clause.negative,
        clause.included,
    )
    return [note for reader in readers for note in reader()]


def tie_rule(toks: tuple[Tok, ...]) -> tuple[str, str] | None:
    """The rule that breaks a tie, as (key, direction): the name in alphabetical order, or the
    identifier. None when the tokens state no such rule, or more than one."""
    words = [t.text for t in toks if t.kind == WORD]
    found: set[tuple[str, str]] = set()
    if any(w in ("alphabetical", "alphabetically", "alphabet") for w in words):
        found.add(("name", "desc" if any(w in ("last", "reverse", "latest") for w in words) else "asc"))
    named = any(
        t.kind == ROWID
        or (t.kind == WORD and t.text in ("id", "ids", "identifier", "identifiers"))
        or (t.kind == ENT and t.text.endswith(("id", "identifier")))
        for t in toks
    )
    if named:
        low = any(w in ("smallest", "lowest", "smaller", "lower", "least", "minimum") for w in words)
        high = any(w in ("largest", "highest", "larger", "higher", "greatest", "maximum") for w in words)
        if low != high:
            found.add(("id", "asc" if low else "desc"))
    return next(iter(found)) if len(found) == 1 else None


class _Clause:
    def __init__(self, toks: tuple[Tok, ...]):
        joined: list[Tok] = []
        for t in toks:
            prev = joined[-1] if joined else None
            if t.kind == WORD and t.text in ("note", "notes") and prev is not None and prev.kind == WORD:
                if prev.text == "credit":
                    # "credit notes" are credits.
                    joined[-1] = Tok(WORD, "credits", None, prev.start, t.end)
                    continue
            joined.append(t)
        self.t = tuple(joined)
        self.n = len(self.t)
        nouns = [t.text.split()[-1] for t in self.t if t.kind in (ITEM, ROW)]
        self.stems = {noun[: max(5, len(noun) - 3)] for noun in nouns if len(noun) >= 6}
        self.words = [t.text for t in self.t if t.kind == WORD]
        self.values = tuple(t for t in self.t if t.kind in _VALUES)
        self.spent: set[int] = set()

    def w(self, i: int, *texts: str) -> bool:
        return 0 <= i < self.n and self.t[i].kind == WORD and self.t[i].text in texts

    def among(self, i: int, words: frozenset[str]) -> bool:
        return 0 <= i < self.n and self.t[i].kind == WORD and self.t[i].text in words

    def has(self, *texts: str) -> bool:
        return any(w in texts for w in self.words)

    def any(self, words: frozenset[str]) -> bool:
        return any(w in words for w in self.words)

    def readable(self) -> bool:
        """No token the lexer could not type, no grouping adjective, and nothing asked."""
        if not self.words and not any(t.kind == NUM for t in self.t):
            return False
        for i, t in enumerate(self.t):
            if t.kind == P:
                if t.text not in ",:-(":
                    return False
            elif t.kind not in (WORD, NUM, *_NOUNS, *_MEASURES, *_VALUES):
                return False
            elif t.kind == WORD and t.text == "whose" and self.w(i + 1, "name", "names"):
                continue
            elif t.kind == WORD and t.text in ("what", "who", "whom", "why", "whose"):
                return False
            elif t.kind == WORD and t.text == "which" and not self.w(i + 1, "is", "are", "may", "can"):
                return False
            elif t.kind == WORD and t.text == "how" and not self.concedes(i):
                return False
        return True

    def concedes(self, i: int) -> bool:
        """Whether "how" at i only says "however many": "no matter how many", "regardless of how
        many"."""
        return self.w(i + 1, "many", "often") and (
            self.w(i - 1, "matter") or (self.w(i - 1, "of") and self.w(i - 2, "regardless"))
        )

    def numbers(self) -> list[int]:
        out: list[int] = []
        for t in self.t:
            if t.kind == NUM and isinstance(t.value, int):
                out.append(t.value)
            elif t.kind == WORD and isinstance(t.value, int) and t.text != "one":
                out.append(t.value)
        return out

    def digits(self) -> list[int]:
        return [t.value for t in self.t if t.kind == NUM and isinstance(t.value, int)]

    def negated(self, i: int) -> bool:
        """Whether the word at i stands under a negation word: directly before it, over
        auxiliaries only. The negation words found are spent."""
        k = i - 1
        count = 0
        steps = 0
        while k >= 0 and steps < 4 and self.t[k].kind == WORD:
            text = self.t[k].text
            if text in _NEGATORS:
                count += 1
                self.spent.add(k)
            elif text == "than" and self.w(k - 1, "rather"):
                count += 1
                self.spent.update((k, k - 1))
                k -= 1
            elif text == "of" and self.w(k - 1, "instead"):
                count += 1
                self.spent.update((k, k - 1))
                k -= 1
            elif text not in _AUX:
                break
            k -= 1
            steps += 1
        return count % 2 == 1

    def stray(self) -> bool:
        """Whether a negation word flips nothing the reader has read."""
        return any(
            t.kind == WORD and t.text in _NEGATORS and i not in self.spent for i, t in enumerate(self.t)
        )

    def accept(self, topic: frozenset[str]) -> bool:
        """Every word is plain or read by the topic."""
        for t in self.t:
            if t.kind != WORD:
                continue
            known = t.text in topic or t.text in _PLAIN or t.text in _NEGATORS or isinstance(t.value, int)
            if not known and not self.row_verb(t.text):
                return False
        return True

    def row_verb(self, word: str) -> bool:
        """The verb of a row noun of the clause: "inspected" beside "inspection". It only says
        that a row exists."""
        return word.endswith(("ed", "ing")) and any(word.startswith(stem) for stem in self.stems)

    def numbered(self) -> list[tuple[int, int]]:
        """Every number of the clause with its position, "one" left out."""
        out: list[tuple[int, int]] = []
        for i, t in enumerate(self.t):
            if isinstance(t.value, int) and (t.kind == NUM or (t.kind == WORD and t.text != "one")):
                out.append((i, t.value))
        return out

    def compared(self) -> list[tuple[int, int, str, int]] | None:
        """Every number that stands directly after a comparison: a bound the clause restates, as
        (start, end, comparison, number). None when a word of comparison stands without one."""
        out: list[tuple[int, int, str, int]] = []
        covered: set[int] = set()
        for i, n in self.numbered():
            for words, op in _PRE:
                start = i - len(words)
                if start >= 0 and all(
                    self.t[start + k].kind in (WORD, P) and self.t[start + k].text == x
                    for k, x in enumerate(words)
                ):
                    out.append((start, i + 1, op, n))
                    covered.update(range(start, i + 1))
                    break
        for i, t in enumerate(self.t):
            if t.kind == WORD and t.text in _COMPARED and t.text in _BLOCK and i not in covered:
                if t.text not in _EMPTY_OK:
                    return None
        return out

    def aside(self) -> bool:
        """A remark of at most three words that only names amounts below zero, with no verb:
        "(negative fees)" after "refunds and credits". It states nothing."""
        named = [t for t in self.t if t.kind == WORD and t.text in _MONEY]
        rest = [
            t
            for t in self.t
            if t not in named
            and t.kind not in (CENTS, BUDGET)
            and not (t.kind == WORD and t.text in ("amount", "amounts", "value", "values", "ones"))
        ]
        return bool(named) and not rest and self.n <= 3

    def included(self) -> list[Note]:
        """ "Include cancelled tests", "including Deferred ones": rows in the named states take
        part. Nothing else may stand in the clause."""
        states = [t for t in self.t if t.kind == STATE]
        if not states:
            return []
        if self.w(self.n - 1, "included", "too") and self.t[0].kind == STATE:
            body = self.t[: self.n - 1]  # "cancelled ones included"
        elif self.w(0, "include", "including", "includes", "included", "count", "counting"):
            body = self.t[1:]
        else:
            return []
        for t in body:
            fine = t.kind in (STATE, ITEM, ROW) or (
                t.kind == WORD and t.text in ("the", "all", "any", "also", "and", "ones", "too", "rows")
            )
            if not fine and not (t.kind == P and t.text == ","):
                return []
        return [Note("state_in", tuple(sorted(str(t.value) for t in states)))]

    def first_noun(self, stop: int | None = None) -> tuple[str, int] | None:
        for i, t in enumerate(self.t[:stop]):
            if t.kind in (ITEM, ROW, ROWID):
                return "rows", i
            if t.kind == ENT:
                return "entities", i
            if t.kind in (AREAN, REGIONN):
                return "places", i
            if t.kind == DAY or (t.kind == WORD and t.text in ("day", "days")):
                return "days", i
        return None

    def fields(self) -> tuple[str, ...]:
        found = {
            "units" if t.kind == UNITS or (t.kind == UNITW and t.value == "units") else "money"
            for t in self.t
            if t.kind in _MEASURES
        }
        return tuple(sorted(found))

    # --- sign --------------------------------------------------------------------------------------
    def sign(self) -> list[Note]:
        marks = [i for i, t in enumerate(self.t) if t.kind == WORD and t.text in _MONEY]
        topic = _SIGN_OK | _MONEY | _EFFECT | _IN | _OUT | _COUNTS | _OUT_VERBS | _DOWN
        if not marks or not self.accept(topic):
            return []
        if self.among(0, _STAGE_VERBS) or any(t.kind in (ENT, AREAN, REGIONN) for t in self.t[: marks[0]]):
            return []  # a stage, or a condition on an entity or a place
        for i in marks:
            if self.w(i, "negative", "negatives") and self.among(i - 1, _set("is are was were be")):
                if self.among(i - 2, _set("total totals sum sums net balance result answer")):
                    return []  # a bound on a total
        zero = False
        for i, t in enumerate(self.t):
            if t.kind == NUM:
                if t.value != 0:
                    return []
            elif not self.w(i, "zero"):
                if t.kind == WORD and isinstance(t.value, int) and t.text != "one":
                    return []
                continue
            if self.w(i - 1, "below", "under", "than"):
                continue  # "below zero" says negative
            zero = True
        found: set[str] = set()
        self.spent = set()
        for i, t in enumerate(self.t):
            if t.kind != WORD:
                continue
            kind = self.sign_word(i)
            if kind is None:
                continue
            if self.negated(i):
                kind = {"in": "out", "out": "in"}.get(kind)
                if kind is None:
                    return []
            found.add(kind)
        if self.stray() or not found:
            return []
        if "flip" in found:
            return []  # no plan takes an amount without its sign: the words stay residual
        if found == {"out"}:
            return [Note("sign_out", (zero, self.fields()), self.values)]
        if "out" in found or zero:
            return []
        mode = "effect" if "effect" in found else "in"
        return [Note("sign", (self.fields(), mode), self.values)]

    def sign_word(self, i: int) -> str | None:
        """What the word at i says about signed amounts: effect, in, out or flip."""
        text = self.t[i].text
        ahead = [self.t[k].text for k in range(i + 1, min(self.n, i + 5)) if self.t[k].kind == WORD]
        if text in _FLIP:
            return "flip"
        if text == "signed":
            return "in"
        if text == "positive" and self.w(i - 1, "as", "made", "into"):
            return "flip"
        if (
            text == "sign"
            and self.w(i - 1, "without", "their", "its", "the")
            and self.has("without", "regardless")
        ):
            return "flip"
        if text in _OUT_VERBS and "out" in ahead[:3]:
            return "out"
        if text in _DOWN and "down" in ahead:
            return "effect"
        if text in _COUNTS:
            if "against" in ahead[:2]:
                return "effect"
            if "as" in ahead[:3] or self.w(i - 1, "are", "is", "be", "still", "also", "do", "does", "too"):
                return "in"
            return None
        if (
            text == "as"
            and ahead
            and (
                ahead[0] in _AS_IS
                or (ahead[0] in ("they", "it") and ahead[1:2] in (["are"], ["is"], ["stand"]))
            )
        ):
            return "in"
        if text == "with" and ahead[:2] in (["their", "sign"], ["its", "sign"], ["the", "sign"]):
            return "in"
        if text == "with" and ahead[:2] in (["their", "signs"], ["the", "signs"]):
            return "in"
        if text == "taken" and ahead[:2] == ["into", "account"]:
            return "in"
        if text in _EFFECT:
            # "the lower total" names a total; "lower the total" changes one.
            if text in ("lower", "net") and not (
                self.w(i + 1, "the", "a", "an", "it", "its", "that", "this", "their")
                or (text == "net" and self.w(i + 1, "against", "off", "out"))
            ):
                return None
            return "effect"
        if text in _OUT:
            return "out"
        if text in _IN and not (text == "kept" and "out" in ahead[:2]):
            return "in"
        return None

    # --- repeat ------------------------------------------------------------------------------------
    def repeat(self) -> list[Note]:
        if self.digits() or not self.accept(_REPEAT_OK | _COUNTS | _PLURAL | _IN):
            return []
        head = self.first_noun()
        if head is None:
            return []
        unit, at = head
        cut = next((i for i, t in enumerate(self.t) if t.kind == WORD and t.text in _CONCEDE), self.n)
        if cut < at:
            return []
        self.spent = set()
        polarity: set[str] = set()
        counted = any(self.among(i, _COUNTS | _IN) for i in range(cut))
        for i in range(cut):
            if not self.t[i].kind == WORD:
                continue
            text = self.t[i].text
            if text == "once":
                if self.w(i - 1, "than"):
                    continue  # "more than once" is what is conceded
                if self.negated(i):
                    return []
                polarity.add("once")
                if self.w(i + 1, "per", "for") and not self.same_kind(i + 2, unit):
                    return []
            elif text in ("twice", "again", "double") or (text == "than" and self.w(i + 1, "once")):
                verb = i if text != "than" else i - 1
                if self.among(verb - 1, _COUNTS | _IN):
                    verb -= 1  # "is not counted twice"
                polarity.add("once" if self.negated(verb) else "each")
            elif text in ("each", "every") and i < at and self.counts_each(i, at):
                polarity.add("each")
            elif text in ("separately", "individually") and counted:
                polarity.add("each")
            elif text == "as" and i + 1 < self.n and isinstance(self.t[i + 1].value, int) and counted:
                polarity.add("each")
            elif text == "not" and counted and i > at:
                other = self.first_noun_after(i)
                if other is None or other == unit:
                    return []
                self.spent.add(i)
                polarity.add("each")
        for i in range(cut):
            if self.w(i, "if", "when", "or", "whether", "though", "all", "none", "no"):
                return []  # a condition or a choice outside what is conceded
            if self.w(i, "only") and not self.w(i + 1, "once"):
                return []
        if "once" in polarity and self.has("each", "every"):
            polarity.discard("each")  # "count each row once" says one thing
        if self.stray_before(cut) or len(polarity) != 1:
            return []
        if polarity == {"once"} and self.among(at - 1, _PLURAL | _set("two three four five")):
            if any(k != unit for k in self.noun_kinds()):
                return []  # "several checks of one station count once" counts the station
        if polarity == {"each"} and not (counted or self.has("once")):
            return []
        if polarity == {"each"} and unit != "rows":
            # "a station with two checks counts twice": the rows are what is counted.
            if "rows" not in self.noun_kinds():
                return []
            unit = "rows"
        return [Note("repeat", (unit,), self.values)]

    def counts_each(self, i: int, at: int) -> bool:
        """Whether "each" at i says that every one of the nouns at `at` is counted: the verb
        stands directly before it ("count each row") or directly after the noun ("each row
        counts", "every row is included"). "For each station, count ..." is a grouping."""
        verbs = _COUNTS | _IN
        if self.among(i - 1, verbs) or (self.w(i - 1, "up", "in") and self.among(i - 2, verbs)):
            return True
        k = at + 1
        while k < self.n and self.t[k].kind in (ITEM, ROW, ROWID):
            k += 1
        while self.w(k, "is", "are", "be", "gets", "get", "still", "also"):
            k += 1
        return self.among(k, verbs)

    def same_kind(self, i: int, unit: str) -> bool:
        k = i
        while self.w(k, "the", "a", "an", "each", "every", "single", "distinct", "its", "their"):
            k += 1
        if k >= self.n:
            return False
        t = self.t[k]
        kind = (
            "rows"
            if t.kind in (ITEM, ROW, ROWID)
            else "entities"
            if t.kind == ENT
            else "places"
            if t.kind in (AREAN, REGIONN)
            else "days"
            if t.kind == DAY or self.w(k, "day")
            else None
        )
        return kind == unit

    def first_noun_after(self, i: int) -> str | None:
        rest = _Clause(self.t[i + 1 :]).first_noun()
        return rest[0] if rest else None

    def noun_kinds(self) -> set[str]:
        out: set[str] = set()
        for i in range(self.n):
            found = _Clause(self.t[i : i + 1]).first_noun()
            if found:
                out.add(found[0])
        return out

    def stray_before(self, cut: int) -> bool:
        return any(
            t.kind == WORD and t.text in _NEGATORS and i not in self.spent and not self.w(i + 1, "matter")
            for i, t in enumerate(self.t[:cut])
        )

    # --- edge --------------------------------------------------------------------------------------
    def edge(self) -> list[Note]:
        if not self.accept(_EDGE_OK | _EDGE_IN | _EDGE_OUT | _DAY_WORDS):
            return []
        if self.has("once", "twice", "as") or self.any(_ABSENT):
            return []
        self.spent = set()
        found: set[str] = set()
        for i, t in enumerate(self.t):
            if t.kind != WORD:
                continue
            if t.text == "out" and not self.w(i - 1, "is", "are", "left", "stays", "stay"):
                continue
            kind = (
                "incl" if t.text in _EDGE_IN else "excl" if t.text in _EDGE_OUT or t.text == "out" else None
            )
            if kind is None:
                continue
            if self.negated(i):
                kind = "excl" if kind == "incl" else "incl"
            found.add(kind)
        if self.stray() or len(found) != 1:
            return []
        how = next(iter(found))
        numbers = sorted(set(self.numbers()))
        if len(numbers) == 1 and not self.has("both"):
            return [Note("edge", (how, numbers[0]), self.values)]
        if numbers:
            return []
        if self.any(_DAY_WORDS) or any(t.kind in (DATE, DAY) for t in self.t):
            if self.has("both") or self.any(_EDGE_ALL):
                return [Note("edge_days", (how,), self.values)]
            return []
        if self.any(_EDGE_ALL) and not any(t.kind in _NOUNS for t in self.t):
            return [Note("edge_all", (how,), self.values)]
        return []

    # --- ties --------------------------------------------------------------------------------------
    def ties(self) -> list[Note]:
        level = (
            (self.digits() == [0] or self.has("zero"))
            and self.has("equal", "same", "identical")
            and (self.any(MAX | MIN) or self.has("every", "all", "both"))
        )
        marked = (
            self.any(_TIE_MARKS)
            or (self.any(_TIE_SHARE) and (self.any(MAX | MIN) or self.has("same", "top", "that")))
            or level
        )
        if not marked:
            return []
        topic = _TIES_OK | _TIE_MARKS | _TIE_USE | _TIE_WHAT | _TIE_MATTER | _TIE_FINE | _TIE_BREAK | _COUNTS
        topic |= _TIE_RESULT
        if not self.accept(topic) or self.digits() not in ([], [0]):
            return []
        self.spent = set()
        found: set[str] = set()
        zero = self.digits() == [0] or self.has("zero")
        if zero:
            found.add("zero")
        for i, t in enumerate(self.t):
            if t.kind != WORD:
                continue
            text = t.text
            if text in _TIE_MATTER:
                after = self.w(i + 1, "nothing", "no") or self.w(i - 1, "no")
                if self.negated(i) or after:
                    found.add("free")
                    if self.w(i - 1, "no"):
                        self.spent.add(i - 1)
                    if after:
                        self.spent.add(i + 1)
            elif text in _TIE_FINE or (text == "either" and self.w(i + 1, "way")):
                found.add("free")
            elif text == "nothing" and self.among(i - 1, _TIE_MATTER):
                self.spent.add(i)
            elif text == "once" and self.among(i - 1, _COUNTS | _set("it")):
                found.add("use")
            elif text in _TIE_USE and self.any(_TIE_WHAT):
                found.add("use")
        rule = tie_rule(self.t)
        broken = self.any(_TIE_BREAK - _TIE_MATTER) or (self.any(_TIE_BREAK) and "free" not in found)
        if rule is not None or (broken and not zero and found <= {"use"} and self.breaks()):
            found.discard("use")
            found.add("break")
        if self.stray() or len(found) != 1:
            return []
        mode = next(iter(found))
        if mode == "break":
            return [Note("ties", ("break", rule), self.values)]
        return [Note("ties", (mode,), self.values)]

    def breaks(self) -> bool:
        """Whether a word of choosing stands in the clause: a rule the reader cannot name."""
        return self.any(_TIE_BREAK - _set("order first last name names smaller lower larger higher earliest"))

    # --- empty -------------------------------------------------------------------------------------
    def empty(self) -> list[Note]:
        absent = next((i for i, t in enumerate(self.t) if t.kind == WORD and t.text in _ABSENT), None)
        if absent is None:
            absent = next(
                (i for i in range(self.n) if self.w(i, "not") and self.w(i + 1, "any", "a")),
                None,
            )
        back = _set("that year month period quarter window range recorded")  # "no tests that year"
        said = _FORMAT_VERBS | _set("say says match matches matched qualify qualifies qualified")
        topic = _EMPTY_OK | _LEFT_OUT | _COUNTS | _OUT_VERBS | _set("out") | _COMPARED | back | said
        if absent is None or not self.accept(topic):
            return []
        restated = self.compared()
        if restated is None:
            return []
        numbers = [
            n for i, n in self.numbered() if not any(start <= i < end for start, end, _, _ in restated)
        ]
        zeros = sum(1 for n in numbers if n == 0)
        if any(n != 0 for n in numbers) or zeros > 1:
            return []
        level = self.has("equal", "equally", "tie", "ties", "tied")
        if level and not zeros:
            return []
        self.spent = {absent}
        left_out = False
        for i in range(absent + 1, self.n):
            t = self.t[i]
            if t.kind != WORD:
                continue
            out = t.text in _LEFT_OUT or (t.text in _OUT_VERBS and self.w(i + 1, "out"))
            keep = t.text in _COUNTS or t.text in ("included", "part", "qualify", "qualifies", "qualified")
            if out and not self.negated(i):
                left_out = True
            elif keep and self.negated(i):
                left_out = True
            elif out:
                return []
            elif t.text == "no" and self.w(i + 1, "total", "sum", "count", "value", "part"):
                self.spent.add(i)
                left_out = left_out or self.w(i + 1, "part")
        for i in range(self.n):
            if self.w(i, "any", "a") and self.w(i - 1, "not"):
                self.spent.add(i - 1)
            if self.w(i, "no", "none", "nothing", "neither", "without", "nobody", "empty"):
                self.spent.add(i)
        if self.stray() or not (zeros or left_out):
            return []
        subject = None
        for t in self.t[:absent]:
            if t.kind in (AREAN, REGIONN, ENT, ITEM, ROW):
                subject = {AREAN: "area", REGIONN: "region", ENT: "entity"}.get(t.kind, "rows")
                break
        out_notes: list[Note] = [Note("restates", (op, n), self.values) for _, _, op, n in restated]
        if zeros:
            if subject == "rows":
                return []
            out_notes.append(Note("empty", (subject, False), self.values))
            if level:
                out_notes.append(Note("ties", ("zero",), self.values))
        if left_out:
            if subject is None:
                return []
            if subject == "rows":
                lacks = next((t for t in self.t[absent + 1 :] if t.kind in (*_NOUNS, *_MEASURES)), None)
                if lacks is None or lacks.kind != AREAN:
                    return []
                subject = "rows_without_place"
            out_notes.append(Note("empty_out", (subject,), self.values))
        return out_notes

    # --- format ------------------------------------------------------------------------------------
    def form(self) -> list[Note]:
        if not self.any(_FORMAT_MARKS) and not (self.has("one", "single") and self.has("number", "figure")):
            return []
        if self.values or self.numbers() or not self.accept(_FORMAT_OK | _FORMAT_MARKS | _FORMAT_VERBS):
            return []
        named: set[str] = set()
        for t in self.t:
            if t.kind == ENT:
                named.add("entities")
            elif t.kind in (ITEM, ROW):
                named.add("rows")
            elif t.kind == UNITW:
                named.add(str(t.value))
            elif t.kind == UNITS:
                named.add("units")
            elif t.kind in (CENTS, BUDGET):
                named.add("cents")
            elif t.kind in (AREAN, REGIONN, ROWID, STATUS, OPENED):
                return []
            elif t.kind == DAY or (t.kind == WORD and t.text in ("days", "day")):
                named.add("days")
        if len(named) > 1:
            return []
        out = [Note("format", (next(iter(named), None),))]
        self.spent = set()
        for i, t in enumerate(self.t):
            if t.kind != WORD:
                continue
            if t.text in ("non-negative", "nonnegative"):
                out.append(Note("format_floor", ()))
            elif t.text == "negative":
                if not self.negated(i):
                    return []
                out.append(Note("format_floor", ()))
            elif t.text == "no" and self.w(
                i + 1, "decimals", "decimal", "digits", "rounding", "units", "unit"
            ):
                self.spent.add(i)
            elif t.text == "without" and self.w(i + 1, "decimals", "decimal", "rounding", "units", "unit"):
                self.spent.add(i)
        if self.stray():
            return []
        return out

    # --- a negative result ---------------------------------------------------------------------------
    def negative(self) -> list[Note]:
        named = [str(t.value) for t in self.t if t.kind in (AREA, ZONE)]
        if self.has("minus") and not self.has("negative"):
            # "Quay count minus Depot count": the place named second is subtracted.
            at = next(i for i, t in enumerate(self.t) if t.kind == WORD and t.text == "minus")
            sides = [
                sum(1 for t in part if t.kind in (AREA, ZONE)) for part in (self.t[:at], self.t[at + 1 :])
            ]
            plain = _PLAIN | _set("minus")
            if sides != [1, 1] or named[0] == named[1] or not all(w in plain for w in self.words):
                return []
            return [Note("negative", (named[1],), self.values)]
        if not self.has("negative") or self.numbers() or self.any(_MONEY - {"negative"}):
            return []
        if not self.accept(_NEGATIVE_OK | _AHEAD) or self.stray():
            return []
        if any(t.kind in (*_MEASURES, ENT, ITEM, ROW, ROWID) for t in self.t):
            return []
        at = self.words.index("negative")
        after = self.words[at + 1 : at + 2]
        allowed = ("number", "integer", "value", "figure", "result", "answer", "if", "when", "whole")
        if after and after[0] not in allowed:
            return []
        if len(named) > 1 or (named and not self.any(_AHEAD)):
            return []
        if not named and (self.any(_AHEAD) or self.has("if", "when")):
            return []
        if not named and not self.has("may", "can", "could", "might"):
            return []
        return [Note("negative", (named[0] if named else None,), self.values)]
