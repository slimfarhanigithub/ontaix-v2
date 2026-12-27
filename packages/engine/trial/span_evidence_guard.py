"""The safety of a candidate list: a list is never built by ignoring a word that can change what a
question asks, or from a plan that cannot be what anybody asks.

The candidate reader ignores the words its scan does not read. Most of them cannot change a
figure ("looking", "carry"), but some can, and a small model that picks among the listed plans
does not notice that every listed plan dropped one. So the words a reading ignores are checked,
and one of these refuses the reading:

    polarity    a word that turns a condition round or takes rows out: not, no, never, without,
                except, excluding, other, neither, nor, lack, fail, omit, leave, ignore, a word
                ending in n't, and a word written with un- or non- in front ("unmarked",
                "non-hold")
    condition   a word of comparison, order, period, grouping, arithmetic or counting: at least,
                more, fewer, between, before, after, only, if, unless, when, per, each, average,
                share, percent, ratio, first, second, same, distinct, once and the like
    structure   what the scan reports where a number or a day stands with a comparison it cannot
                place ("1 without what it measures", "two comparisons on one number")
    restriction an unread word directly before a noun of the release, which it restricts
                ("credit operations", "pending checks")
    qualifier   any other unread content word (`unbound`): a word that no plan element
                accounts for may restrict or define what is counted or summed ("work orders
                flagged as high priority"), whatever its class
    value       an unread word that is a form of a value of the release (`named`): a state, a
                place, a parent region or the marker written as a verb, a noun or without its
                capital ("the repainting done at Northgate", "found a crack"). Such a word is
                accounted for only by a plan that uses that value

A word the scan reads is never ignored: "not marked as X" is read as X false, "never had a Y" as
no Y, and those plans are listed. Only the words left unread are checked here.

Two checks are made on each plan:

    parent day      on a release with a parent record, a question that speaks of the parent's
                    day ("requested", "the request day") never gets a plan that bounds or picks
                    the weekday of the row day of the detail rows, and a plan that bounds the
                    parent's day needs that word
    impossible      a plan whose conditions can never hold together (an empty day window, an
                    empty range of a field, a kept count of exactly 0 beside a bound that 0 fails
                    on the same rows) is never listed

No model, no data.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_evidence_facts import released_words, stems
from trial.span_evidence_items import GENERAL
from trial.span_evidence_plans import _all_rows
from trial.span_evidence_terms import P
from trial.span_staged_spec import ALL, Rows, Spec
from trial.span_staged_terms import (
    AREAN,
    BUDGET,
    CENTS,
    DATE,
    ENT,
    ITEM,
    NUM,
    OPENED,
    REGIONN,
    ROW,
    UNITS,
    WORD,
    Tok,
)

POLARITY = frozenset(
    """
    not no never without except excepting excepted exception exceptions excluding exclude excludes
    excluded exclusion other others otherwise besides neither nor none nothing nobody lack lacks
    lacking lacked fail fails failed failing absent missing omit omits omitted omitting skip skips
    skipped skipping drop drops dropped dropping leave leaves leaving left ignore ignores ignored
    ignoring disregard disregards disregarded disregarding apart aside instead rather unless cannot
    free remove removes removed removing minus subtract subtracts subtracted subtracting deduct
    deducted deducting negate negated opposite reverse reversed outside
    """.split()
)
CONDITION = frozenset(
    """
    least most more fewer less greater higher lower larger smaller bigger above below under beneath
    between before after since until till prior earlier later only if when whenever whether
    provided unless per each every average averages averaged mean median share shares percent
    percentage percentages proportion proportions ratio ratios rate rates fraction half double
    twice triple thrice times divided divide dividing multiplied multiply plus exceed exceeds
    exceeded exceeding beyond within inside maximum minimum max min largest smallest highest lowest
    longest shortest biggest greatest fewest top bottom rank ranked ranking ranks first last
    second third fourth fifth sixth seventh eighth ninth tenth next previous preceding following
    consecutive successive same both either exactly precisely equal equals equally than versus vs
    compared compare comparing difference differ differs gap lead leads leading trail trails ahead
    behind round rounded rounding nearest distinct different unique separate separately once
    again repeat repeated repeats duplicate duplicates duplicated many much how cumulative running
    inclusive inclusively exclusive exclusively included include includes including
    weekday weekdays working business holiday holidays busiest quietest recent newest oldest
    positive negative credit credits refund refunds refunded gross absolute
    """.split()
)
# English closed-class and discourse words that cannot name a fact of a data set, by class. They
# frame a request: who asks, how politely, what to do with the figure, how the sentence hangs
# together. No word of POLARITY or CONDITION stands here, and no quantifier ("all", "some",
# "several", "few"), no focus word that narrows a set ("especially", "mainly", "solely"), no
# approximator ("roughly", "around"), no word of manner ("quickly", "manually") and no word of a
# time of day or a quality ("morning", "good", "great", "late"), and no word that is also a common
# noun of a business ("returns", "reports", "run"): each of those can restrict or change what is
# counted.
FRAMING_CLASSES: dict[str, frozenset[str]] = {
    "determiner": frozenset("the a an this that these those what which whichever whatever whose".split()),
    "pronoun": frozenset(
        """
        i me my mine myself we us our ours ourselves you your yours yourself yourselves he him his
        himself she her hers herself it its itself they them their theirs themselves one ones
        someone somebody anyone anybody something anything somewhere anywhere who whom whoever
        there here
        """.split()
    ),
    "contraction": frozenset(
        """
        i'd i'm i've i'll we'd we're we've we'll you'd you're you've you'll they'd they're they've
        it's that's there's here's what's who's where's let's
        """.split()
    ),
    "auxiliary": frozenset(
        """
        be am is are was were been being do does did doing done have has had having get gets got
        getting can could will would shall should may might must ought need needs needed want wants
        wanted like mind
        """.split()
    ),
    "framing preposition": frozenset(
        """
        about regarding concerning considering considered given re respecting across among amongst
        throughout during as for of with by from to
        """.split()
    ),
    "connective": frozenset(
        """
        and or but so then too also as well because although though whereas while where however
        anyway anyhow moreover furthermore additionally likewise meanwhile therefore thus hence
        indeed meaning namely
        """.split()
    ),
    "discourse adverb": frozenset(
        """
        still just even yet already simply actually currently now altogether overall really
        basically essentially honestly frankly perhaps maybe possibly probably presumably very
        quite certainly definitely obviously
        """.split()
    ),
    "verb of asking": frozenset(
        """
        tell tells telling told give gives giving gave show shows showing showed shown list lists
        listing report reporting provide provides providing send display return
        fetch pull grab find know see help ask asking asked wonder wondering curious interested
        check checking confirm confirming clarify explain let appreciate appreciated
        """.split()
    ),
    "verb of reckoning": frozenset(
        """
        compute computes computing computed calculate calculates calculating calculated work
        figure figures figuring figured tally tallies tallying tallied add adding count
        counting total totalling totaling sum summing determine reckon quantify crunch judged
        judging based according taking spent regardless irrespective
        """.split()
    ),
    "politeness": frozenset(
        """
        hi hello hey dear team folks guys thanks thank cheers please kindly sorry ok okay alright
        yes yeah sure regards greetings
        """.split()
    ),
    "noun of a request": frozenset(
        """
        number numbers figure figures total totals amount amounts count counts answer answers result
        results value values data records rows entries entry information info details summary
        overview tally question questions request query
        """.split()
    ),
}
FRAMING = frozenset().union(*FRAMING_CLASSES.values())
# Words of FRAMING that, in one reading, narrow a set or change a state ("still open", "just the
# leased ones", "even the cancelled ones", "yet to be closed", "already paid", "simply the urgent
# ones"): each passes only where it cannot restrict anything: alone in its clause, set off by a
# comma at the head of a sentence or of a clause ("Still, ..."), or directly before a word that
# opens the request itself (a verb of asking or reckoning, a modal, a subject pronoun, a word that
# asks which, a framing preposition, or "to" before a verb of asking).
_FOCUS = frozenset("still just even yet already simply".split())
_LEADS = (
    FRAMING_CLASSES["verb of asking"]
    | FRAMING_CLASSES["verb of reckoning"]
    | frozenset(
        """
        could would can will may might shall should i we you what which who how where please kindly
        considering regarding concerning given wanted
        """.split()
    )
)
# A framing word before a number may make the number approximate ("about 40 checks").
_APPROXIMATE = frozenset({"about"})
# Two-word greetings and courtesies whose words stand for nothing alone: "good morning", "quick
# question", "thanks a lot".
_COURTESIES = frozenset(
    {
        ("good", "morning"),
        ("good", "afternoon"),
        ("good", "evening"),
        ("good", "day"),
        ("quick", "question"),
        ("quick", "one"),
        ("quick", "query"),
        ("a", "lot"),
    }
)
# Nouns of time and of a generic quantity: no condition of their own; a word that qualifies one is
# checked on its own.
_TIME_NOUNS = frozenset("week weeks month months year years quarter quarters".split())
_GENERIC = frozenset("amount amounts sum sums".split())
# The noun of a quantity directly behind a word of a released field ("labour time", "fabric
# length", "dye spend"): it names that field.
_MEASURES = frozenset("length time spend spending".split())
_PREFIX = 6
_POSSESSIVE = frozenset({"'s", "s'"})
# Reports of the scan that are no word of the question but stand for one it could not place.
_HARMLESS_REPORTS = frozenset({"and"})
_AMOUNTS = frozenset({CENTS, UNITS, BUDGET})
_NOUNS = frozenset({ITEM, ROW, ENT, AREAN, REGIONN})
# The words that ask which one, before the noun they ask about: no restriction of it.
_ASKING = frozenset("which whichever".split())
_AMOUNT_WORDS = frozenset("amount amounts sum sums total totals value values".split())


def meaning(word: str) -> str | None:
    """'polarity' or 'condition' where an unread word can change what a question asks."""
    low = word.casefold().strip("'\".,;:()")
    if not low:
        return None
    if " " in low:
        return None if low in _HARMLESS_REPORTS else "structure"
    if low in POLARITY or low.endswith("n't"):
        return "polarity"
    bare = low.replace("-", "")
    if (low.startswith("non") and len(bare) > 5) or (low.startswith("un") and len(bare) > 4):
        return "polarity"
    if low in CONDITION:
        return "condition"
    return None


def unread(residual: list[str], left_out: list[tuple[Tok, ...]]) -> str:
    """Why a reading may not list a plan: the first residual word of its scan, or word of a clause
    it leaves out, that can change what the question asks, with its kind; "" when there is none."""
    for text in residual:
        if text in _HARMLESS_REPORTS:
            continue
        kind = meaning(text)
        if kind is not None:
            return f"{kind}:{text}"
    for toks in left_out:
        for t in toks:
            if t.kind != WORD:
                continue
            kind = meaning(t.text)
            if kind is not None:
                return f"{kind}:{t.text}"
    return ""


def restricting(toks: list[Tok], residual_at: list[int], left_out: list[tuple[Tok, ...]]) -> str:
    """Why a reading may not list a plan: an unread word written directly before a noun of the
    release, where it restricts that noun ("credit operations", "pending checks", "urgent
    stations"); "" when there is none. In a clause left out, every word that is no general word
    counts as unread."""
    found = restrictions(toks, residual_at, left_out)
    return f"restriction:{found[0].text}" if found else ""


def restrictions(toks: list[Tok], residual_at: list[int], left_out: list[tuple[Tok, ...]]) -> list[Tok]:
    """Every unread word that restricts the noun of the release written directly after it, in
    the order `restricting` checks them: the residual words of the scan, then the clauses left
    out."""
    out: list[Tok] = []
    for k in residual_at:
        after = toks[k + 1] if k + 1 < len(toks) else None
        word = toks[k]
        if word.kind == WORD and word.text not in _ASKING and after is not None and after.kind in _NOUNS:
            out.append(word)
    for part in left_out:
        for t, after in zip(part, part[1:], strict=False):
            if t.kind == WORD and t.text not in GENERAL | _ASKING and after.kind in _NOUNS:
                out.append(t)
    return out


def unbound(toks: list[Tok], residual_at: list[int], left_out: list[tuple[Tok, ...]], r: Release) -> str:
    """Why a reading may not list a plan: the first word of `qualifiers`, "qualifier:<word>"; ""
    when there is none."""
    found = qualifiers(toks, residual_at, left_out, r)
    return f"qualifier:{found[0].text}" if found else ""


def qualifiers(
    toks: list[Tok], residual_at: list[int], left_out: list[tuple[Tok, ...]], r: Release
) -> list[Tok]:
    """Every unread content word that no fact, value, claim or operator of the release accounts
    for, in the order `unbound` checks them: the residual words of the scan, then the clauses
    left out.

    A word passes when it is a general word, a number word, a word of FRAMING, a noun of time or
    of a generic quantity, a word of the release in any of its forms (a word of a field name other
    than the free-text note, of a noun, a state, a place or the marker; a stem of at least six
    letters that begins such a word: "diagnosed" of diagnosis_code), or the noun of a quantity
    directly behind a word of the release ("labour time"). A hyphenated word passes when each of
    its parts does. A word of the classes of `meaning` and a word `restrictions` reports are left
    to those rules. Every other word may restrict or define what is counted or summed ("flagged as
    high priority", "rush-order treatments", "checks done remotely"), wherever it stands."""
    released = released_words(r)
    named = {id(t) for t in restrictions(toks, residual_at, left_out)}
    out: list[Tok] = []
    for k in residual_at:
        if 0 <= k < len(toks) and id(toks[k]) not in named:
            if _qualifier(toks, k, released):
                out.append(toks[k])
    for part in left_out:
        for i, t in enumerate(part):
            if id(t) not in named and _qualifier(part, i, released):
                out.append(t)
    return out


@dataclass(frozen=True)
class Named:
    """The values of the release that unread words of a reading name."""

    states: frozenset[str] = frozenset()  # the codes of the states
    areas: frozenset[str] = frozenset()
    zones: frozenset[str] = frozenset()
    flag: bool = False
    words: tuple[str, ...] = ()  # the unread words that name them, in reading order

    def __bool__(self) -> bool:
        return bool(self.words)


def named(toks: list[Tok], residual_at: list[int], left_out: list[tuple[Tok, ...]], r: Release) -> Named:
    """The values of the release that the unread words of a reading name: a state, a place, a
    parent region or the marker written in another form than the lexer links ("repainting" of
    Repainted, "crack" of Crack, "hold" of a hold marker). The words checked are
    those `qualifiers` checks, and a word names a value where `qualifiers` lets it pass as a word
    of that value. A word that is also a word of a noun or of a field name of the release names no
    value: it is that noun or that field.

    A plan that does not use a named value has dropped a condition of the question, so a reading
    lists only the plans that use every one of them."""
    states, areas, zones, marker = _value_words(r)
    plain = _noun_words(r)
    found: dict[str, set[str]] = dict(states=set(), areas=set(), zones=set())
    flag = False
    words: list[str] = []
    runs = [(toks, list(residual_at)), *((list(part), list(range(len(part)))) for part in left_out)]
    for seq, at in runs:
        for k in at:
            if not 0 <= k < len(seq) or seq[k].kind != WORD:
                continue
            low = _low(seq[k])
            if not low or low in GENERAL or framing(seq, k) or meaning(low) is not None:
                continue
            if _released(low, plain):
                continue
            hit = False
            for kind, table in (("states", states), ("areas", areas), ("zones", zones)):
                for value, forms in table.items():
                    if _released(low, forms):
                        found[kind].add(value)
                        hit = True
            if _released(low, marker):
                flag = hit = True
            if hit:
                words.append(low)
    return Named(
        frozenset(found["states"]), frozenset(found["areas"]), frozenset(found["zones"]), flag, tuple(words)
    )


def state_named(word: str, r: Release) -> tuple[str, str] | None:
    """The one state of the release, as (name, code), that a word is a form of ("repainting" of
    Repainted, "polish" of Polished), or None: the word is a form of no state or of several, of a
    state written in several words, of a place or of the marker as well, or it is a word of a
    noun or of a field name of the release."""
    low = word.casefold().strip("'\".,;:()")
    if not low or _released(low, _noun_words(r)):
        return None
    states, areas, zones, marker = _value_words(r)
    event = r.detail if isinstance(r, RelatedRelease) else r
    hits = [(name, code) for name, code in event.states if _released(low, states[code])]
    others = any(_released(low, forms) for table in (areas, zones) for forms in table.values())
    if len(hits) != 1 or others or _released(low, marker) or len(hits[0][0].split()) != 1:
        return None
    return hits[0]


def _value_words(
    r: Release,
) -> tuple[dict[str, set[str]], dict[str, set[str]], dict[str, set[str]], set[str]]:
    """The stems of the words of each state (by its code), each place and each parent region of
    the release, and those of the marker's name."""
    event = r.detail if isinstance(r, RelatedRelease) else r

    def forms(name: str) -> set[str]:
        return {s for w in name.casefold().split() for s in stems(w)}

    states = {code: forms(name) for name, code in event.states}
    areas = {name: forms(name) for name in event.areas}
    zones = {name: forms(name) for name in r.permitted_zones} if isinstance(r, RelatedRelease) else {}
    return states, areas, zones, forms(event.flag)


def _noun_words(r: Release) -> set[str]:
    """The stems of the words of the nouns and of the field names of the release, the free-text
    note and the marker's own column left out."""
    event = r.detail if isinstance(r, RelatedRelease) else r
    names = [event.item, event.entity]
    names += [f.replace("_", " ") for i, f in enumerate(event.fields) if i not in (6, 8)]
    if isinstance(r, RelatedRelease):
        names += [f.replace("_", " ") for f in r.parent_fields]
    return {s for name in names for w in name.casefold().split() for s in stems(w)}


def parent_day(toks: list[Tok], r: Release) -> bool:
    """Whether the words of a question speak of the parent record's own day: the name of its day
    field, or a verb or noun built on its first word ("requested", "requests" beside
    request_day). A word of that stem directly before an amount names a field, not the day:
    "signed amounts"."""
    if not isinstance(r, RelatedRelease):
        return False
    stem = _stem(r.parent_fields[1].casefold().split("_")[0])
    for i, t in enumerate(toks):
        if t.kind == OPENED:
            return True
        if t.kind != WORD or len(stem) < 3 or _stem(t.text) != stem:
            continue
        after = toks[i + 1] if i + 1 < len(toks) else None
        if after is not None and (
            after.kind in _AMOUNTS or (after.kind == WORD and after.text in _AMOUNT_WORDS)
        ):
            continue
        return True
    return False


def child_day(spec: Spec) -> bool:
    """Whether a plan bounds the row day of the detail rows or picks its weekday."""
    return any(rows.days or rows.weekdays is not None for rows in _all_rows(spec))


def impossible(spec: Spec) -> bool:
    """Whether the conditions of a plan can never hold together, or force its answer to 0: an
    empty day window or range of a field, no weekday, no state, two bounds on one quantity that no
    value meets, or a kept count of exactly 0 beside a bound or an answer on rows that count is
    taken over (those rows are then none, so their count and sum are 0)."""
    for rows in _all_rows(spec):
        if _empty(rows):
            return True
    keeps = [(m, op, n) for m, op, n in spec.keeps if m[0] != "versus"]
    ranges: dict[tuple, tuple[float, float]] = {}
    for m, op, n in keeps:
        low, high = ranges.get(m, (float("-inf"), float("inf")))
        low, high = _narrow(low, high, op, n)
        if low > high:
            return True
        ranges[m] = (low, high)
    nones = [_rows(m) for m, op, n in keeps if m[0] == "rows" and _never(op, n)]
    for none in nones:
        for m, op, n in keeps:
            if m[0] in ("rows", "sum", "days") and _within(_rows(m), none) and not _holds(op, 0, n):
                return True
        if spec.group == "entity" and spec.result[0] in ("rows", "sum") and _within(_rows(spec.result), none):
            return True
    return False


def framing(seq: Sequence[Tok], i: int) -> bool:
    """Whether the word at `i` of a run of tokens only frames the request where it stands: a word
    of FRAMING, a focus word alone in its clause, set off by a comma or directly before a word
    that opens the request, a framing word of
    approximation not before a number, or a word of a two-word courtesy not followed by "of"."""
    low = _low(seq[i])
    before = _low(seq[i - 1]) if i > 0 else ""
    after = seq[i + 1] if i + 1 < len(seq) else None
    # After "to" a verb is read by its text, whatever term it also names: "just to check" of a
    # release whose item noun is "check".
    later = seq[i + 2].text.casefold() if i + 2 < len(seq) else ""
    if low in _FOCUS:
        lead = _low(after) if after is not None else ""
        alone = all(j == i or seq[j].kind == P for j in range(len(seq)))
        aside = (i == 0 or _mark(seq[i - 1], ".?!;:,")) and after is not None and _mark(after, ",")
        return alone or aside or lead in _LEADS or (lead == "to" and later in _LEADS)
    if low in _APPROXIMATE:
        return after is None or not _number(after)
    if low in FRAMING:
        return True
    nxt = _low(after) if after is not None else ""
    return ((before, low) in _COURTESIES and nxt != "of") or ((low, nxt) in _COURTESIES and later != "of")


def _low(t: Tok) -> str:
    return t.text.casefold().strip("'\".,;:()") if t.kind == WORD else ""


def _mark(t: Tok, marks: str) -> bool:
    return t.kind == P and len(t.text) == 1 and t.text in marks


def _number(t: Tok) -> bool:
    return t.kind in (NUM, DATE) or (isinstance(t.value, int) and not isinstance(t.value, bool))


def _qualifier(seq: Sequence[Tok], i: int, released: set[str]) -> bool:
    """Whether the unread word at `i` of a run of tokens may qualify what is counted."""
    t = seq[i]
    before = seq[i - 1] if i > 0 else None
    if t.kind != WORD or (isinstance(t.value, int) and not isinstance(t.value, bool)):
        return False
    if t.text in _POSSESSIVE:
        return False
    low = t.text.casefold().strip("'\".,;:()")
    if not low or low in _TIME_NOUNS or low in _GENERIC:
        return False
    if meaning(low) is not None:
        return False
    if low in GENERAL or framing(seq, i):
        return False
    if all(_released(part, released) for part in low.split("-") if part):
        return False
    if low in _MEASURES and before is not None:
        return not (
            before.kind in _AMOUNTS or (before.kind == WORD and _released(before.text.casefold(), released))
        )
    return True


def _released(word: str, released: set[str]) -> bool:
    """Whether a word is a word of the release in one of its forms."""
    own = stems(word)
    if own & released:
        return True
    return any(len(s) >= _PREFIX and any(w.startswith(s) for w in released) for s in own)


def _stem(word: str) -> str:
    for ending in ("ing", "ed", "es", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 4:
            return word[: -len(ending)]
    return word


def _rows(m: tuple) -> Rows:
    return m[-1] if m and isinstance(m[-1], Rows) else ALL


def _within(inner: Rows, outer: Rows) -> bool:
    """Whether every row that meets `inner` also meets `outer`: inner holds every condition of
    outer."""
    merged = inner.merge(outer)
    return merged is not None and merged == inner.merge(ALL)


def _never(op: str, n: int) -> bool:
    """Whether a bound on a count lets only 0 through."""
    return (op == "eq" and n == 0) or (op == "le" and n == 0) or (op == "lt" and n == 1)


def _holds(op: str, value: int, n: int) -> bool:
    return {
        "eq": value == n,
        "ne": value != n,
        "gt": value > n,
        "ge": value >= n,
        "lt": value < n,
        "le": value <= n,
    }[op]


def _narrow(low: float, high: float, op: str, n: int) -> tuple[float, float]:
    """An integer range narrowed by one bound. "ne" narrows nothing."""
    if op == "eq":
        return max(low, n), min(high, n)
    if op == "gt":
        return max(low, n + 1), high
    if op == "ge":
        return max(low, n), high
    if op == "lt":
        return low, min(high, n - 1)
    if op == "le":
        return low, min(high, n)
    return low, high


def _empty(rows: Rows) -> bool:
    if rows.states is not None and not rows.states:
        return True
    if rows.weekdays is not None and not rows.weekdays:
        return True
    if rows.states is not None and rows.states <= rows.no_states:
        return True
    first, last = "", "9999-99-99"
    open_first = open_last = False
    for op, day in rows.days:
        if op in ("ge", "gt", "eq") and (day > first or (day == first and op == "gt")):
            first, open_first = day, op == "gt"
        if op in ("le", "lt", "eq") and (day < last or (day == last and op == "lt")):
            last, open_last = day, op == "lt"
    if first > last or (first == last and (open_first or open_last)):
        return True
    fields: dict[str, tuple[float, float]] = {}
    for name, op, n in rows.bounds:
        low, high = fields.get(name, (float("-inf"), float("inf")))
        low, high = _narrow(low, high, op, n)
        if low > high:
            return True
        fields[name] = (low, high)
    return False
