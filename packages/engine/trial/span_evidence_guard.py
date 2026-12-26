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

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_evidence_facts import released_words, stems
from trial.span_evidence_items import GENERAL
from trial.span_evidence_plans import _all_rows
from trial.span_staged_spec import ALL, Rows, Spec
from trial.span_staged_terms import AREAN, BUDGET, CENTS, ENT, ITEM, OPENED, REGIONN, ROW, UNITS, WORD, Tok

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
# Words that only frame a request and cannot restrict what is counted: greetings and the person
# addressed, verbs and modals of asking, pronouns, the words of an apposition, verbs that say how
# a value is read or taken or that it was incurred, the words that ask which one, the words that
# leave a dimension open, indefinite words of place and thing, and plain connectives.
FRAMING = frozenset(
    """
    hi hello hey dear team folks thanks thank cheers could would can will may might shall need needs
    needed want wants wanted like i'd i'm i've we'd we're we've you'd let's know see get help
    kindly mind my mine i me we us our you your he she him her his they them it its meaning namely
    judged judging based according taking spent which whichever whatever regardless irrespective
    somewhere anywhere something anything one or nor where who whom
    """.split()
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
            if _qualifier(toks[k], toks[k - 1] if k else None, released):
                out.append(toks[k])
    for part in left_out:
        for i, t in enumerate(part):
            if id(t) not in named and _qualifier(t, part[i - 1] if i else None, released):
                out.append(t)
    return out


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


def _qualifier(t: Tok, before: Tok | None, released: set[str]) -> bool:
    """Whether an unread word may qualify what is counted."""
    if t.kind != WORD or (isinstance(t.value, int) and not isinstance(t.value, bool)):
        return False
    if t.text in _POSSESSIVE:
        return False
    low = t.text.casefold().strip("'\".,;:()")
    if not low or low in GENERAL or low in FRAMING or low in _TIME_NOUNS or low in _GENERIC:
        return False
    if meaning(low) is not None:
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
