"""Restatements of a reading: removed when they agree with it, refused when they contradict it.

A restatement repeats, in other words, something the rest of the question already fixes. It
changes nothing only when it agrees with the reading; one that contradicts the reading is never
dropped. Four closed kinds are read:

- sign, on a total of the release's signed amount: "including negative amounts", "with refunds
  subtracting", "net of credits", "refunds count as negative" agree; "excluding refunds",
  "ignoring negative amounts", "refunds counted as positive", "gross" contradict. A negative
  amount is "negative" before an amount word, or one noun of a closed class (refund, credit,
  reversal, chargeback, deduction, rebate) that is not a release term;
- unit: "in cents", "measured in minutes" agree when the unit is the released unit of a measure
  the question names, and contradict otherwise ("in dollars" on a field in cents);
- endpoints of a day window: "counting both the 1st and the 14th day (as inside the window)"
  agrees when the two ordinals are exactly the window's two bounds; other bounds, an exclusive
  endpoint ("exclusive", "excluding the 14th day") or no window contradict;
- emphatics: "at all", "whatsoever", and "in total" right after an event noun or a status in a
  question with no measure and no peak word.

A restatement is read in a clause of its own (between commas or parentheses, several joined by
"and" or commas), or inline in the closed positions below. A clause whose every item agrees is
removed with its marks; a clause with an unread word is left as written. A contradicting item
names `contradicting-restatement` in the refusals, and the question is refused on every wire.
Phrases the grounding already reads ("including negative amounts", "counting both endpoints")
are left as written unless they share a clause with another item.
"""

from __future__ import annotations

from dataclasses import dataclass

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.semantic_terms import _name
from trial.span_normal import Edit, _linked, _number, _Word, _words, measure_run
from trial.synth_ground import _INCLUSIVE

REFUSED = "contradicting-restatement"

# Units a measure may be stated in, by canonical singular.
_UNITS: dict[str, str] = {
    **{w: "cent" for w in ("cent", "cents")},
    **{w: "dollar" for w in ("dollar", "dollars")},
    **{w: "euro" for w in ("euro", "euros")},
    **{w: "pound" for w in ("pound", "pounds")},
    **{w: "penny" for w in ("penny", "pence", "pennies")},
    **{w: "minute" for w in ("minute", "minutes", "mins")},
    **{w: "hour" for w in ("hour", "hours")},
    **{w: "second" for w in ("second", "seconds")},
    **{w: "metre" for w in ("metre", "metres", "meter", "meters")},
    **{w: "kilometre" for w in ("kilometre", "kilometres", "kilometer", "kilometers")},
    **{w: "gram" for w in ("gram", "grams")},
    **{w: "kilogram" for w in ("kilogram", "kilograms")},
    **{w: "litre" for w in ("litre", "litres", "liter", "liters")},
}
_UNIT_LEADS = frozenset({"measured", "expressed", "given", "shown", "stated", "reported", "quoted"})
# Nouns that name a negative amount of a signed total.
_NEGATIVE_NOUNS = frozenset(
    "refund refunds credit credits reversal reversals chargeback chargebacks deduction deductions rebate "
    "rebates".split()
)
_AMOUNT_WORDS = frozenset("amount amounts value values figure figures entry entries number numbers".split())
_NEGATIVE_ARTICLES = frozenset({"the", "any", "all", "a"})
_SUBTRACTED = (
    ("subtracting",),
    ("subtracted",),
    ("deducted",),
    ("deducting",),
    ("netted", "off"),
    ("netted", "out"),
    ("netted",),
    ("as", "negative"),
    ("counted", "as", "negative"),
    ("counting", "as", "negative"),
    ("treated", "as", "negative"),
    ("reducing", "the", "total"),
    ("reducing", "it"),
    ("included",),
    ("counted",),
)
_COUNT_AS = ("count", "counts", "counted", "counting", "treated", "are")
_SUBTRACTING = (
    ("subtracting",),
    ("deducting",),
    ("netting", "off"),
    ("netting", "out"),
    ("netting",),
    ("less",),
)
_EXCLUDING = (
    ("excluding",),
    ("ignoring",),
    ("without",),
    ("except",),
    ("omitting",),
    ("disregarding",),
    ("not", "counting"),
    ("not", "including"),
    ("leaving", "out"),
    ("before",),
)
_EXCLUDED = (
    ("excluded",),
    ("ignored",),
    ("removed",),
    ("omitted",),
    ("left", "out"),
    ("disregarded",),
    ("as", "positive"),
    ("counted", "as", "positive"),
    ("treated", "as", "positive"),
)
_UNSIGNED = (
    ("gross",),
    ("only", "positive"),
    ("just", "positive"),
    ("in", "absolute", "terms"),
    ("in", "absolute", "values"),
    ("as", "absolute", "values"),
)
_ORDINAL_SUFFIX = frozenset({"st", "nd", "rd", "th"})
_ORDINAL_WORDS = {
    w: i + 1
    for i, w in enumerate(
        "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
        "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split()
    )
}
_ENDPOINT_LEADS = frozenset({"counting", "including", "with", "keeping", "treating"})
_WINDOW_NOUNS = frozenset({"window", "range", "period", "interval", "span"})
_ENDPOINT_TAILS = (("included",), ("inclusive",), ("counted",), ("as", "included"), ("as", "counted"))
_INSIDE = (("inside",), ("within",), ("in",), ("part", "of"))
_EXCLUSIVE_WORDS = frozenset({"exclusive", "exclusively"})
_EXCLUSIVE_LEADS = (
    ("excluding",),
    ("not", "counting"),
    ("not", "including"),
    ("leaving", "out"),
    ("without",),
)
_END_NOUNS = frozenset({"ends", "endpoints", "end", "endpoint", "boundaries"})
_EMPHATIC = (("at", "all"), ("whatsoever",), ("in", "total"))
_PEAK = frozenset(
    "most largest highest maximum peak busiest greatest biggest fewest least smallest lowest minimum".split()
)
_TOTAL_WORDS = frozenset({"total", "totals", "sum", "summed", "net"})
_CLAUSE_END = frozenset({",", ";", ".", "?", "!", ")"})
_OPEN = frozenset({",", ";", "("})
_INLINE_NEXT = frozenset({".", "?", "!", ",", ";", ")", "and", "but"})
_INCLUSIVE_PHRASES = tuple(tuple(p) for p in _INCLUSIVE)
_WHY = {
    "sign": "a sign restatement on a total of the signed amount states that negative amounts reduce "
    "the total, which the signed total already does",
    "unit": "the unit restated is the released unit of the measure the question names",
    "endpoints": "the two endpoints restated are exactly the window's two bounds, which the window "
    "already includes",
    "emphatic": "an emphatic restates the quantifier it follows and adds no condition",
}


@dataclass(frozen=True)
class Restated:
    """Every restatement of one question: the edits that remove the agreeing ones, the source
    ranges of every recognized item (agreeing or not), and whether any contradicts."""

    edits: tuple[Edit, ...]
    ranges: tuple[tuple[int, int], ...]
    contradicts: bool


@dataclass(frozen=True)
class _Item:
    end: int  # word index past the item
    kind: str
    agrees: bool
    read: bool = False  # the grounding already reads it as written


@dataclass(frozen=True)
class _Context:
    question: str
    ws: list[_Word]
    lows: tuple[str, ...]
    r: Release
    signed: bool
    units: frozenset[str]  # canonical units of the measures the question names
    window: tuple[int, int] | None
    peak: bool


def restatements(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> Restated:
    """The restatements of a question, read in their own clauses and in closed inline positions."""
    ctx = _context(question, ws, lows, r)
    edits: list[Edit] = []
    ranges: list[tuple[int, int]] = []
    contradicts = False
    claimed: set[int] = set()
    for i in range(len(ws)):
        if lows[i] not in _OPEN or i in claimed:
            continue
        found = _clause(ctx, i)
        if found is None:
            continue
        stop, items = found
        claimed |= set(range(i, stop))
        ranges += [(ws[a].start, ws[b - 1].end) for a, b in items]
        if any(not it.agrees for it in _items(ctx, items)):
            contradicts = True
            continue
        if all(it.read for it in _items(ctx, items)):
            continue
        edits.append(_removal(ctx, i, stop, items))
    for k in range(len(ws)):
        if k in claimed or k == 0:
            continue
        item = _inline(ctx, k)
        if item is None:
            continue
        claimed |= set(range(k, item.end))
        ranges.append((ws[k].start, ws[item.end - 1].end))
        if not item.agrees:
            contradicts = True
            continue
        if item.read:
            continue
        start, end = ws[k - 1].end, ws[item.end - 1].end
        edits.append(
            Edit(
                start,
                end,
                question[start:end],
                "",
                "restatement",
                item.kind,
                _WHY[item.kind],
            )
        )
    return Restated(tuple(edits), tuple(ranges), contradicts)


def _context(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> _Context:
    e = r.detail if isinstance(r, RelatedRelease) else r
    linked = _linked(question, r) or []
    units: set[str] = set()
    for token, field in (("@cents", e.fields[5]), ("@units", e.fields[4])):
        unit = _UNITS.get(_name(field).split()[-1])
        if token in linked and unit is not None:
            units.add(unit)
    signed = "@cents" in linked and bool(_TOTAL_WORDS & set(lows))
    peak = any(w in _PEAK and not (k > 0 and lows[k - 1] == "at") for k, w in enumerate(lows))
    return _Context(question, ws, lows, r, signed, frozenset(units), _window(lows), peak)


def _window(lows: tuple[str, ...]) -> tuple[int, int] | None:
    """The two bounds of a written day window ("between 1 and 14 days", "from 2 to 9 calendar
    days", "3 to 7 days"), or None when there is not exactly one."""
    found: list[tuple[int, int]] = []
    for k in range(len(lows)):
        for lead, sep in (("between", "and"), ("from", "to"), ("", "to")):
            j = k
            if lead:
                if lows[j] != lead:
                    continue
                j += 1
            a = _number(lows[j]) if j < len(lows) else None
            if a is None or lows[j + 1 : j + 2] != (sep,):
                continue
            b = _number(lows[j + 2]) if j + 2 < len(lows) else None
            if b is None:
                continue
            m = j + 3
            if lows[m : m + 1] == ("calendar",):
                m += 1
            if lows[m : m + 1] in (("day",), ("days",)):
                found.append((a, b))
                break
    distinct = set(found)
    return found[0] if len(distinct) == 1 else None


def _items(ctx: _Context, spans: list[tuple[int, int]]) -> list[_Item]:
    out = []
    for a, b in spans:
        item = _item(ctx, a)
        assert item is not None and item.end == b
        out.append(item)
    return out


def _clause(ctx: _Context, i: int) -> tuple[int, list[tuple[int, int]]] | None:
    """A clause after the mark at i made only of restatement items: (index of its closing mark or
    the end, the word spans of its items), or None."""
    lows = ctx.lows
    closing = ")" if lows[i] == "(" else None
    p = i + 1
    spans: list[tuple[int, int]] = []
    while True:
        item = _item(ctx, p)
        if item is None:
            return None
        spans.append((p, item.end))
        p = item.end
        if p >= len(lows):
            return (p, spans) if closing is None else None
        if closing is not None and lows[p] == closing:
            return p, spans
        if lows[p] == "and" or lows[p : p + 2] == (",", "and"):
            p += 1 if lows[p] == "and" else 2
            continue
        if lows[p] == "," and closing is None:
            if _item(ctx, p + 1) is not None:
                p += 1
                continue
            return p, spans
        if lows[p] in _CLAUSE_END and closing is None:
            return p, spans
        return None


def _removal(ctx: _Context, i: int, stop: int, spans: list[tuple[int, int]]) -> Edit:
    """The edit removing a restatement clause with its marks."""
    ws, lows = ctx.ws, ctx.lows
    if lows[i] == "(":
        start, end = (ws[i - 1].end if i > 0 else ws[i].start), ws[stop].end
    elif stop < len(ws) and lows[stop] == ",":
        # Mid-sentence: both commas go, unless a population clause follows the second one.
        nxt = lows[stop + 1] if stop + 1 < len(ws) else ""
        start = ws[i].start
        end = ws[stop].start if _population_follows(ctx, stop + 1) or not nxt.isalpha() else ws[stop].end
    else:
        start, end = ws[i].start, ws[stop - 1].end
    kinds = sorted({it.kind for it in _items(ctx, spans)})
    return Edit(
        start,
        end,
        ctx.question[start:end],
        "",
        "restatement",
        "+".join(kinds),
        "; ".join(_WHY[k] for k in kinds),
    )


def _population_follows(ctx: _Context, k: int) -> bool:
    """Whether a lead word and the release's entity follow at k (", for weather stations that ...")."""
    for j in range(k, min(len(ctx.ws), k + 4)):
        linked = _linked(ctx.question[ctx.ws[k].start : ctx.ws[j].end], ctx.r) or []
        if "@entity" in linked:
            return True
    return False


def _item(ctx: _Context, k: int) -> _Item | None:
    """The longest restatement item starting at word k, or None."""
    if k >= len(ctx.lows):
        return None
    found = [
        x for x in (_sign(ctx, k), _unit(ctx, k), _endpoints(ctx, k), _emphatic(ctx, k)) if x is not None
    ]
    if not found:
        return None
    return max(found, key=lambda x: x.end)


def _inline(ctx: _Context, k: int) -> _Item | None:
    """A restatement item at k outside a clause of its own, in a closed position.

    A unit right after a measure ("adjustments in cents for"); an emphatic, a sign or an
    endpoint item that ends its clause ("recorded no Leak checks at all?").
    """
    lows = ctx.lows
    unit = _unit(ctx, k)
    if unit is not None and _after_measure(ctx, k):
        return unit
    for item in (_emphatic(ctx, k), _sign(ctx, k), _endpoints(ctx, k)):
        if item is None:
            continue
        if item.end < len(lows) and lows[item.end] not in _INLINE_NEXT:
            continue
        if item.kind == "emphatic" and not lows[k - 1].isalpha():
            continue
        if item.kind == "emphatic" and "including" in _clause_words(lows, k):
            continue  # the parent coverage clause keeps its own words
        return item
    return None


def _clause_words(lows: tuple[str, ...], k: int) -> set[str]:
    j = k
    while j > 0 and lows[j - 1] not in _CLAUSE_END:
        j -= 1
    return set(lows[j:k])


def _after_measure(ctx: _Context, k: int) -> bool:
    return any(
        k - m >= 0
        and (found := measure_run(ctx.question, ctx.ws, k - m, ctx.r)) is not None
        and found[0] == m
        for m in (1, 2, 3)
    )


def _match(lows: tuple[str, ...], k: int, options: tuple[tuple[str, ...], ...]) -> int | None:
    """The index past the longest option written at k, or None."""
    best = None
    for words in options:
        if lows[k : k + len(words)] == words and (best is None or k + len(words) > best):
            best = k + len(words)
    return best


def _negative(ctx: _Context, k: int) -> int | None:
    """The index past a phrase naming negative amounts at k ("negative amounts", "refunds")."""
    lows = ctx.lows
    j = k
    if j < len(lows) and lows[j] in _NEGATIVE_ARTICLES:
        j += 1
    if j >= len(lows):
        return None
    if lows[j] in ("negative", "minus") and j + 1 < len(lows):
        nxt = lows[j + 1]
        if nxt in _AMOUNT_WORDS:
            return j + 2
        found = measure_run(ctx.question, ctx.ws, j + 1, ctx.r)
        if found is not None and found[1] == "@cents":
            return j + 1 + found[0]
        return None
    if lows[j] in _NEGATIVE_NOUNS and not any(
        t.startswith("@") for t in _linked(ctx.ws[j].text, ctx.r) or []
    ):
        return j + 1
    return None


def _sign(ctx: _Context, k: int) -> _Item | None:
    lows = ctx.lows

    def item(end: int, agrees: bool, read: bool = False) -> _Item:
        return _Item(end, "sign", agrees and ctx.signed, read)

    # "including / counting / with negative amounts [subtracting | counted as negative ...]"
    lead = lows[k] if lows[k] in ("including", "counting", "keeping", "with") else None
    if lead is not None:
        neg = _negative(ctx, k + 1)
        if neg is not None:
            tail = _sign_tail(lows, neg)
            if tail is not None:
                return item(*tail)
            if lead in ("including", "counting", "keeping"):
                return item(neg, True, read=lead == "including")
            return None
    # "refunds subtracted", "refunds count as negative", "refunds excluded"
    neg = _negative(ctx, k)
    if neg is not None:
        tail = _sign_tail(lows, neg)
        return item(*tail) if tail is not None else None
    # "net of refunds", "subtracting refunds", "less credits"
    if lows[k : k + 2] == ("net", "of"):
        neg = _negative(ctx, k + 2)
        return item(neg, True) if neg is not None else None
    lead_end = _match(lows, k, _SUBTRACTING)
    if lead_end is not None:
        neg = _negative(ctx, lead_end)
        return item(neg, True) if neg is not None else None
    # "excluding refunds", "ignoring negative amounts", "counting refunds as positive"
    lead_end = _match(lows, k, _EXCLUDING)
    if lead_end is not None:
        neg = _negative(ctx, lead_end)
        return item(neg, False) if neg is not None else None
    if lows[k] in ("counting", "treating"):
        neg = _negative(ctx, k + 1)
        if neg is not None and _match(lows, neg, (("as", "positive"),)) is not None:
            return item(neg + 2, False)
    unsigned = _match(lows, k, _UNSIGNED)
    if unsigned is not None:
        if unsigned < len(lows) and lows[unsigned] in _AMOUNT_WORDS:
            unsigned += 1
        return item(unsigned, False)
    return None


def _sign_tail(lows: tuple[str, ...], j: int) -> tuple[int, bool] | None:
    """(index past it, whether it agrees) of what follows a negative-amount phrase at j:
    "excluded" and "counted as positive" contradict; "subtracting", "count as negative" and
    "included" agree. A contradicting reading is tried first, so "counted as positive" is never
    read as "counted"."""
    if lows[j : j + 1] in (("are",), ("were",), ("is",)):
        j += 1
    excluded = _match(lows, j, _EXCLUDED)
    if excluded is not None:
        return excluded, False
    if lows[j : j + 1] and lows[j] in _COUNT_AS:
        if _match(lows, j + 1, (("as", "positive"),)) is not None:
            return j + 3, False
        if _match(lows, j + 1, (("as", "negative"),)) is not None:
            return _amount_word(lows, j + 3), True
    tail = _match(lows, j, _SUBTRACTED)
    if tail is None:
        return None
    return (_amount_word(lows, tail) if lows[tail - 1] == "negative" else tail), True


def _amount_word(lows: tuple[str, ...], j: int) -> int:
    """j, or past an amount word at j ("as negative amounts")."""
    return j + 1 if j < len(lows) and lows[j] in _AMOUNT_WORDS else j


def _unit(ctx: _Context, k: int) -> _Item | None:
    lows = ctx.lows
    j = k + 1 if lows[k] in _UNIT_LEADS else k
    if lows[j : j + 1] != ("in",) or j + 1 >= len(lows):
        return None
    unit = _UNITS.get(lows[j + 1])
    if unit is None:
        return None
    return _Item(j + 2, "unit", unit in ctx.units)


def _ordinal(lows: tuple[str, ...], k: int) -> tuple[int, int] | None:
    """(value, index past it) of an ordinal at k: "14th", "1st", "fourteenth"."""
    if k >= len(lows):
        return None
    if lows[k].isdigit() and lows[k + 1 : k + 2] and lows[k + 1] in _ORDINAL_SUFFIX:
        return int(lows[k]), k + 2
    if lows[k] in _ORDINAL_WORDS:
        return _ORDINAL_WORDS[lows[k]], k + 1
    return None


def _endpoints(ctx: _Context, k: int) -> _Item | None:
    lows = ctx.lows
    if lows[k] in _EXCLUSIVE_WORDS:
        return _Item(k + 1, "endpoints", False)
    phrase = _match(lows, k, _INCLUSIVE_PHRASES)
    if phrase is not None:
        return _Item(phrase, "endpoints", ctx.window is not None, read=True)
    excluding = _match(lows, k, _EXCLUSIVE_LEADS)
    if excluding is not None:
        j = excluding + (1 if lows[excluding : excluding + 1] == ("both",) else 0)
        j += 1 if lows[j : j + 1] == ("the",) else 0
        if j < len(lows) and lows[j] in _END_NOUNS:
            return _Item(j + 1, "endpoints", False)
        ordinal = _ordinal(lows, j)
        if ordinal is not None:
            end = ordinal[1] + (1 if lows[ordinal[1] : ordinal[1] + 1] in (("day",), ("days",)) else 0)
            return _Item(end, "endpoints", False)
        return None
    j = k + 1 if lows[k] in _ENDPOINT_LEADS else k
    led = j > k
    both = lows[j : j + 1] == ("both",)
    j += 1 if both else 0
    j += 1 if lows[j : j + 1] == ("the",) else 0
    first = _ordinal(lows, j)
    if first is None:
        return None
    j = first[1]
    if lows[j : j + 1] == ("day",):
        j += 1
    if lows[j : j + 1] != ("and",):
        return None
    j += 1
    j += 1 if lows[j : j + 1] == ("the",) else 0
    second = _ordinal(lows, j)
    if second is None:
        return None
    j = second[1]
    if lows[j : j + 1] == ("calendar",):
        j += 1
    day = lows[j : j + 1] in (("day",), ("days",))
    j += 1 if day else 0
    tail = _tail(lows, j)
    if not (led or both or day or tail is not None):
        return None
    end = tail if tail is not None else j
    agrees = ctx.window is not None and {first[0], second[0]} == set(ctx.window) and first[0] != second[0]
    return _Item(end, "endpoints", agrees)


def _tail(lows: tuple[str, ...], j: int) -> int | None:
    """The index past "(as) inside the window", "included" and the like at j, or None."""
    simple = _match(lows, j, _ENDPOINT_TAILS)
    if simple is not None:
        return simple
    k = j + 1 if lows[j : j + 1] == ("as",) else j
    inside = _match(lows, k, _INSIDE)
    if inside is None:
        return None
    inside += 1 if lows[inside : inside + 1] == ("the",) else 0
    if inside < len(lows) and lows[inside] in _WINDOW_NOUNS:
        return inside + 1
    return None


def _emphatic(ctx: _Context, k: int) -> _Item | None:
    end = _match(ctx.lows, k, _EMPHATIC)
    if end is None:
        return None
    if ctx.lows[k : k + 2] == ("in", "total"):
        if ctx.peak:
            return None  # a peak's measure reads its own total words
        # Only after a count of events ("at least two Drift checks in total"): after an amount or a
        # number ("cost more than 5000 cents in total") it makes the bound one on a sum.
        before = _linked(ctx.ws[k - 1].text, ctx.r) if k > 0 and ctx.ws[k - 1].text.isalpha() else None
        if not before or not before[-1].startswith(("@event", "@s")):
            return None
        if any(t in ("@cents", "@units") for t in _linked(ctx.question[: ctx.ws[k].start], ctx.r) or []):
            return None
    return _Item(end, "emphatic", True)


def ranges(question: str, release: Release) -> tuple[tuple[int, int], ...]:
    """The source ranges of every recognized restatement item of a question, agreeing or not."""
    r = _checked(release)
    ws = _words(question)
    return restatements(question, ws, tuple(w.low for w in ws), r).ranges
