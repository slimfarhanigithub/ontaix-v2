"""Clarification sentences read as typed claims about a plan, for the candidate reader.

A clarification is never ignored. It is either taken, because it was read in full into claims a
plan can be checked against, or it stays what it was before this reader: a clause whose words of
meaning keep the list empty (span_evidence_guard).

    question
      │ sentences      cut at their end marks
      │ segments       cut at commas, colons, dashes and brackets; a list of values stays whole;
      │                a bracketed apposition ("credits (negative amounts) reduce the total") is
      │                read inside its host; a conditional ("if two houses tie, ...") is joined to
      │                its consequent
      │ propositions   cut at connectives (but, so, since, because, even if, which, ...); "and"
      │                and "or" cut only where both sides are read; a proposition without its own
      │                subject takes the subject of the one before it
      │ frames         each proposition is read by one frame, and every word of it is accounted
      ▼ claims         for: a word of the frame, a release term it reads, or a plain word

The frames and what they claim:

    sign        credits take part and lower the total, or take part as they are, or are left
                out (also because they never reach the bound)
    repeat      every row counts, a repeated row each time; each entity counts once; repeated
                rows change nothing; a concession ("even if a station appears in several rows")
                that only holds beside one of these
    edge        one number on a bound counts or does not, also with "or below" and "or above",
                and of a row, a total or a field
    days        named days of the month are part of the window; both end dates count; they count
                when they fall on the weekend of the plan
    span        a span is the later day minus the earlier one: the first day is day 0, one day
                is not added, two rows on one day give 0
    unit        the answer is a whole number of a unit; no rounding
    scope       a dimension left open ("regardless of state", "ignore the sign and size of the
                dye cost"); all places; every row of an entity; dates as recorded
    ties        a shared value is used; ties do not matter; a level result is 0; a tie broken by
                the smallest or largest identifier or the name; a tie broken by anything else
    empty       nothing qualifies gives a value; a group without rows counts 0 and takes part, or
                does not qualify; a value other than 0
    compare     "compare A with B", "compare the three workshops": the plan compares those places
    clamp       a difference held at 0 when the other side has more
    measure     "net cost, meaning the signed sum of dye_cost_cents"

`holds(claim, view)` checks a claim against one plan. A claim the plan family can never make true
(a value other than 0 for the empty set, a tie broken by a day, a difference held at 0) holds of no
plan, so the list stays empty. No model, no data.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ontaix_engine.analytics.scoped_draft import Release
from trial.span_evidence_notes import _HOLDS, Note, View, _signed, agrees
from trial.span_evidence_terms import ROWID, WDAY, WINDOW, P, lex, units
from trial.span_staged_terms import (
    _MONTHS,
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
    UNITS,
    UNITW,
    WORD,
    ZONE,
    Tok,
)


def _set(text: str) -> frozenset[str]:
    return frozenset(text.split())


def _forms(text: str) -> frozenset[str]:
    """The base forms with their endings of a verb or a plural."""
    out: set[str] = set()
    for base in text.split():
        out |= {base, base + "s", base + "es", base + "d", base + "ed", base + "ing"}
        if base.endswith("e"):
            out |= {base[:-1] + "ing", base[:-1] + "ed"}
        if base.endswith("y"):
            out |= {base[:-1] + "ies", base[:-1] + "ied"}
        if len(base) > 2 and base[-1] not in "aeiouwy" and base[-2] in "aeiou" and base[-3] not in "aeiou":
            out |= {base + base[-1] + "ed", base + base[-1] + "ing"}
    return frozenset(out)


WEEKEND = frozenset({6, 7})

_GLUE = _set(
    """
    the a an is are was were be been being am its their it they them this that these those there
    here also too just simply still then as of to in on at for by with from please should must will
    would shall can could may might we you do does did has have had having get gets got
    """
)
_NEG = _set(
    """
    not never no nor cannot isn't aren't wasn't weren't don't doesn't didn't won't shouldn't can't
    """
)
_PRONOUNS = _set("they it them these those such ones one")
_QUESTION = _set("how what which who whom")
# Connectives that always open a proposition.
_CUTS = _set("but so since because while whereas though although thus hence therefore which")
# Two-word connectives: the first word with the words that may follow it.
_CUTS2 = {"even": _set("if when though"), "so": _set("that")}
_OPENERS = _set("if when whenever should")
_EXAMPLE = _set("example instance e.g eg say")

_CREDIT = _set("credit credits refund refunds rebate rebates reversal reversals")
_NEGATIVE = _set("negative negatives")
_AMOUNT = _set(
    "amount amounts value values number numbers figure figures entry entries cost costs money sum sums"
)
_TOTAL = _set("total totals sum sums figure figures net result answer amount amounts value")
_LOWER = _forms("reduce lower decrease offset subtract deduct net cut") | _set("netting")
_IN = _forms("include count keep stay remain add sum apply belong enter contribute use")
_OUT = _forms("exclude ignore drop skip omit disregard remove discard") | _set("left")
_LET = _forms("let allow") | _set("letting")
_TREAT = _forms("treat take consider record")
_PHRASAL = {
    "out": ("out", _forms("leave rule keep set") | _set("left")),
    "aside": ("out", _forms("leave set put") | _set("left")),
    "down": ("lower", _forms("pull bring push drive take")),
    "against": ("lower", _forms("count net offset go")),
    "off": ("lower", _forms("come take")),
    "part": ("in", _forms("take") | _set("took taken")),
    "in": ("in", _forms("count add include factor")),
}
_BOUND = _set("bound threshold limit minimum cutoff floor bar mark")
_REACH = _forms("reach meet pass clear satisfy exceed hit make qualify")
_BENEATH = _set("below under beneath short")

_EACH = _set("each every all any")
_ONCE = _set("once separately individually")
_REPEAT_N = _set("repeat repeats repeated duplicate duplicates duplicated copies copy")
_SEVERAL = _set("several multiple many two three more")
_APPEAR = _forms("appear occur show recur repeat") | _set("checked treated recorded listed seen")
_LOOK = _forms("look seem") | _set("alike same identical another other like")
_CHANGE = _forms("change matter affect alter") | _set("nothing difference effect anything result")

_COUNTV = _forms("count include qualify pass meet keep") | _set("kept")
_EXCLV = _forms("exclude") | _set("out")
_EXACT = _set("exactly precisely")
_DOWN = _set("below less lower under fewer smaller")
_UP = _set("above more higher over greater larger")
_EDGE_NOUN = _set("value total sum amount figure count number")

_EARLY = _set("earliest first start starting initial opening earlier")
_LATE = _set("latest last end final later")
_DAYW = _set("day days date dates")
_ADD = _forms("add") | _set("extra additional plus")

_FORMAT = _set("whole integer integers number single plain")
_SAY = _forms("give report return answer express state provide write use")
_ROUND = _forms("round") | _set("rounding")

_TIE = _forms("tie") | _set("tied tying tie-break tiebreak")
_SHARED = _forms("share") | _set("shared joint common same")
_ORDER_ID = _set("id identifier number")
_ORDER_NAME = _set("name names alphabetical alphabetically alphabet")
_SMALL = _set("smallest lowest earliest first smaller lower earlier")
_LARGE = _set("largest highest latest last larger higher later")
_WIN = _forms("win take pick choose prefer keep use go") | _set("won taken chosen")

_ABSENT = _set("no none nothing nobody neither without empty")
_QUALIFY = _forms("qualify match exist remain fall apply meet survive satisfy") | _set(
    "found left at all any such qualifying matching ever range window period"
)
_ZERO = _set("zero")

_CMP = _forms("compare") | _set("comparing")
_VERSUS = _set("with and to against versus vs")
_CMP_BY = _set("by on in for over across")

_MEASURE_OF = _set("meaning means i.e ie namely that is")
_SIGNED = _set("signed net")

_SCOPE = _set("regardless irrespective whatever whichever")
_ASPECT = _set("sign signs size sizes value values amount amounts magnitude")
_AS_GIVEN = _set("given recorded stored written entered shown")
_TZ = _set("time zone timezone shift shifts conversion adjustment offset")


@dataclass(frozen=True)
class Claim:
    """One typed statement a clarification makes about the plan."""

    kind: str
    payload: tuple = ()
    values: tuple[Tok, ...] = ()


@dataclass(frozen=True)
class Reading:
    """What the clarification sentences of a question claim, and which tokens they take."""

    claims: tuple[Claim, ...] = ()
    taken: frozenset[tuple[int, int]] = frozenset()
    # Tokens of an opener ("compare A with B") taken off a clause of main content, whose rest
    # stays main content.
    stripped: frozenset[tuple[int, int]] = frozenset()


@dataclass
class _Ctx:
    subject: str | None = None  # credit, row, entity, place or None
    asks: bool = False


@dataclass
class _Group:
    toks: list[Tok]
    cond: int = -1  # where the consequent of a conditional starts, or -1
    keys: set[tuple[int, int]] = field(default_factory=set)


def read(question: str, r: Release) -> Reading:
    """The claims of every clarification sentence the reader reads in full."""
    claims: list[Claim] = []
    taken: set[tuple[int, int]] = set()
    stripped: set[tuple[int, int]] = set()
    for unit in units(lex(question, r)):
        ctx = _Ctx(asks=unit.asks)
        groups = _groups(list(unit.tokens))
        read_here: list[tuple[_Group, list[Claim]]] = []
        for k, group in enumerate(groups):
            words = [t for t in group.toks if t.kind != P]
            if not words:
                continue
            if unit.asks and k == 0 or _asks(words):
                ctx.subject = None
                continue
            opener = _compare(words)
            if opener is not None:
                cut, claim = opener
                stripped |= {_key(t) for t in words[:cut]}
                claims.append(claim)
                continue
            got = _read_group(group, ctx)
            if got is None:
                continue
            read_here.append((group, got))
        repeats = any(c.kind in ("rows", "once") for _, got in read_here for c in got)
        for group, got in read_here:
            if any(c.kind == "concede" for c in got) and not repeats:
                continue  # a concession holds only beside a statement of how rows count
            claims += [c for c in got if c.kind != "concede" and c not in claims]
            taken |= group.keys
    return Reading(tuple(claims), frozenset(taken), frozenset(stripped))


def holds(claim: Claim, view: View) -> bool:
    """Whether one claim is true of the plan."""
    kind, payload = claim.kind, claim.payload
    if not _named(claim.values, view):
        return False
    if kind == "aside":
        return True
    if kind == "sign":
        return _signed((), payload[0], view)
    if kind == "sign_out":
        return agrees(Note("sign_out", (False,)), view)
    if kind == "rows":
        return _over_rows(view) or view.unit == "span"
    if kind == "once":
        return view.unit == "entities" or (view.unit == "budget")
    if kind == "neutral":
        quantities = [what for what, _, _ in view.bounds if not what.startswith("row:")]
        return view.unit in ("span", "entities", "days") and not quantities and not view.summed
    if kind == "edge":
        return _edge(payload, view)
    if kind == "days_in":
        return _days_in(payload[0], view)
    if kind == "ends":
        return agrees(Note("edge_days", (payload[0],)), view)
    if kind == "weekend":
        return view.every_weekday == WEEKEND
    if kind == "span":
        return view.unit == "span"
    if kind == "unit":
        return agrees(Note("format", (payload[0],)), view)
    if kind == "scope":
        return agrees(Note("scope", payload), view)
    if kind == "field_open":
        name = payload[0]
        bounded = any(what.removeprefix("row:") == name for what, _, _ in view.bounds)
        return not bounded and name not in view.summed and view.unit != name
    if kind == "places":
        return not view.areas
    if kind == "ties":
        return agrees(Note("ties", payload), view)
    if kind == "spread":
        return view.shape == "spread"
    if kind == "kept_up":
        ops = [op for what, op, _ in view.bounds if not what.startswith("row:")]
        return view.shape == "keep" and bool(ops) and all(op in ("gt", "ge") for op in ops)
    if kind == "empty":
        return payload[0] == 0 and agrees(Note("void", ("none", ()), claim.values), view)
    if kind == "fill":
        return agrees(Note("fill", (payload[0], ())), view)
    if kind == "zero_fails":
        totals = [(op, n) for what, op, n in view.bounds if not what.startswith("row:")]
        return bool(totals) and not any(_HOLDS[op](0, n) for op, n in totals)
    if kind == "zero_in":
        name = payload[0]
        shut = any(what == "row:" + name and not _HOLDS[op](0, n) for what, op, n in view.bounds)
        return name in view.summed and not shut
    if kind == "negative":
        return agrees(Note("negative", payload), view)
    if kind == "compare":
        return _compared(payload, view)
    if kind == "measure":
        name = payload[0]
        return name in view.summed and _signed((), "effect", view)
    return False  # never: clamp, empty_other, a tie broken by a day


def _key(t: Tok) -> tuple[int, int]:
    return (t.start, t.end)


def _asks(words: list[Tok]) -> bool:
    for i, t in enumerate(words):
        if t.kind == WORD and t.text in _QUESTION:
            after = words[i + 1].text if i + 1 < len(words) else ""
            before = words[i - 1].text if i else ""
            if t.text == "how" and after in ("many", "often") and before in ("matter", "of"):
                continue
            return True
    return False


def _groups(toks: list[Tok]) -> list[_Group]:
    """The segments of a sentence, a bracketed apposition read inside its host and a conditional
    joined to its consequent."""
    segments: list[list[Tok]] = [[]]
    brackets: list[tuple[int, int]] = []  # (index of the segment inside, index of the host)
    depth = 0
    for i, t in enumerate(toks):
        if t.kind == P and t.text == "(":
            depth += 1
            brackets.append((len(segments), len(segments) - 1))
            segments.append([])
            continue
        if t.kind == P and t.text == ")":
            depth = max(0, depth - 1)
            segments.append([])
            continue
        if t.kind == P and t.text in ",:;-\u2013\u2014":
            prev = toks[i - 1] if i else None
            nxt = next((x for x in toks[i + 1 :] if not (x.kind == WORD and x.text in ("and", "or"))), None)
            listed = (
                t.text == ","
                and prev is not None
                and nxt is not None
                and prev.kind == nxt.kind
                and prev.kind not in (WORD, P, NUM, DATE)
            )
            if not listed:
                segments.append([])
                continue
        segments[-1].append(t)
    # A bracketed apposition joins its host and what follows it: one segment.
    merged: list[list[Tok]] = []
    skip: set[int] = set()
    inside = {seg for seg, _ in brackets}
    for k, seg in enumerate(segments):
        if k in skip:
            continue
        if k + 1 in inside and _apposition(segments[k + 1]):
            hosted = seg + segments[k + 1] + (segments[k + 2] if k + 2 < len(segments) else [])
            skip |= {k + 1, k + 2}
            merged.append(hosted)
            continue
        merged.append(seg)
    merged = [m for m in merged if any(t.kind != P for t in m)]
    # "count check rows, not stations": a contrast of one noun joins the segment before it.
    joined: list[list[Tok]] = []
    for seg in merged:
        words = [t for t in seg if t.kind != P]
        nouns = [t for t in words[1:] if t.kind != WORD or t.text not in ("the", "a", "an")]
        if (
            joined
            and words
            and words[0].kind == WORD
            and words[0].text == "not"
            and nouns
            and all(t.kind in (ENT, ITEM, ROW) for t in nouns)
        ):
            joined[-1] = joined[-1] + seg
            continue
        joined.append(seg)
    merged = joined
    out: list[_Group] = []
    k = 0
    while k < len(merged):
        seg = merged[k]
        words = [t for t in seg if t.kind != P]
        lead = 1 if words and words[0].kind == WORD and words[0].text in ("and", "but", "so", "or") else 0
        if (
            len(words) > lead
            and words[lead].kind == WORD
            and words[lead].text in _OPENERS
            and k + 1 < len(merged)
        ):
            cond = list(seg)
            k += 1
            while k + 1 < len(merged) and _starts(merged[k], ("or", "and")) and not _says(merged[k]):
                cond += merged[k]
                k += 1
            group = _Group(cond + merged[k], len(cond))
            k += 1
        else:
            group = _Group(list(seg))
            k += 1
        group.keys = {_key(t) for t in group.toks}
        out.append(group)
    # The tokens of an apposition belong to the group that read it.
    return out


def _starts(seg: list[Tok], words: tuple[str, ...]) -> bool:
    first = next((t for t in seg if t.kind != P), None)
    return first is not None and first.kind == WORD and first.text in words


def _says(seg: list[Tok]) -> bool:
    """Whether a segment says what the answer is: a consequent."""
    return any(t.kind == WORD and t.text in _SAY for t in seg)


def _apposition(seg: list[Tok]) -> bool:
    """A bracketed remark that only names amounts below zero or a field: "(negative amounts)",
    "(reading_count)"."""
    words = [t for t in seg if t.kind != P]
    if not words or len(words) > 4:
        return False
    for t in words:
        if t.kind in (CENTS, UNITS, BUDGET, UNITW):
            continue
        if t.kind == WORD and t.text in _CREDIT | _NEGATIVE | _AMOUNT | _set("i.e ie or that is"):
            continue
        return False
    return True


def _read_group(group: _Group, ctx: _Ctx) -> list[Claim] | None:
    toks = [t for t in group.toks if t.kind != P]
    if group.cond >= 0:
        cut = sum(1 for t in group.toks[: group.cond] if t.kind != P)
        return _conditional(toks[:cut], toks[cut:], ctx)
    inline = _inline_condition(toks)
    if inline is not None:
        return _conditional(*inline, ctx)
    return _propositions(toks, ctx, concede=False)


def _inline_condition(toks: list[Tok]) -> tuple[list[Tok], list[Tok]] | None:
    """ "answer 0 if no check qualifies": the consequent first, then the condition."""
    k = 1 if toks and toks[0].kind == WORD and toks[0].text in ("and", "or", "but") else 0
    at = next(
        (
            i
            for i in range(k, len(toks))
            if toks[i].kind == WORD
            and toks[i].text in _OPENERS
            and not (i and toks[i - 1].kind == WORD and toks[i - 1].text in ("even", "as"))
        ),
        None,
    )
    if at is None or at == k or _answer(toks[k:at]) is None:
        return None
    return toks[at:], toks[k:at]


def _propositions(toks: list[Tok], ctx: _Ctx, concede: bool) -> list[Claim] | None:
    """Every proposition of a run read, with its claims; None when one is not read."""
    if not toks:
        return []
    i = 0
    while (
        i < len(toks)
        and toks[i].kind == WORD
        and (toks[i].text in ("and", "or", "then") or toks[i].text in _CUTS)
    ):
        i += 1
    toks = toks[i:]
    if not toks:
        return []
    # A hard connective opens a new proposition.
    for k in range(1, len(toks)):
        t = toks[k]
        if t.kind != WORD:
            continue
        two = _CUTS2.get(t.text)
        if two is not None and k + 1 < len(toks) and toks[k + 1].kind == WORD and toks[k + 1].text in two:
            left = _propositions(toks[:k], ctx, concede)
            if left is None:
                return None
            soft = t.text == "even"
            right = _propositions(toks[k + 2 :], ctx, concede or soft)
            return None if right is None else left + right
        if t.text in _CUTS:
            left = _propositions(toks[:k], ctx, concede)
            if left is None:
                return None
            right = _propositions(toks[k + 1 :], ctx, concede and t.text != "which")
            return None if right is None else left + right
    if toks[0].kind == WORD and toks[0].text == "even" and len(toks) > 1 and toks[1].text in _CUTS2["even"]:
        return _propositions(toks[2:], ctx, True)
    got = _proposition(toks, ctx, concede)
    if got is not None:
        return got
    # "and" and "or" cut where both sides are read.
    for k in range(1, len(toks) - 1):
        if toks[k].kind == WORD and toks[k].text in ("and", "or"):
            saved = ctx.subject
            left = _proposition(toks[:k], ctx, concede)
            if left is None:
                ctx.subject = saved
                continue
            right = _propositions(toks[k + 1 :], ctx, concede)
            if right is not None:
                return left + right
            ctx.subject = saved
    return None


def _proposition(toks: list[Tok], ctx: _Ctx, concede: bool) -> list[Claim] | None:
    if concede:
        got = _concession(toks, ctx)
        return None if got is None else [got]
    lead = 0
    while lead < len(toks) and toks[lead].kind == WORD and toks[lead].text in _EXAMPLE | _set("for"):
        lead += 1
    if lead and not any(toks[k].text in _EXAMPLE for k in range(lead)):
        lead = 0
    body = toks[lead:]
    for frame in (_sign, _repeat, _edge_claim, _days, _span, _unit, _scope, _ties_alone, _fill, _measure):
        got = frame(body, ctx)
        if got is not None:
            return got
    return None


class _P:
    """One proposition: its tokens and which of them a frame has read."""

    def __init__(self, toks: list[Tok]):
        self.t = toks
        self.n = len(toks)
        self.used = [False] * self.n

    def w(self, i: int, words: frozenset[str] | set[str]) -> bool:
        return 0 <= i < self.n and self.t[i].kind == WORD and self.t[i].text in words

    def take(self, *ks: int) -> None:
        for k in ks:
            if 0 <= k < self.n:
                self.used[k] = True

    def where(self, words: frozenset[str]) -> list[int]:
        return [i for i in range(self.n) if self.w(i, words)]

    def kinds(self, *kinds: str) -> list[int]:
        return [i for i, t in enumerate(self.t) if t.kind in kinds]

    def done(self, extra: frozenset[str] = frozenset()) -> bool:
        """Every word read, or a plain word."""
        for i, t in enumerate(self.t):
            if self.used[i]:
                continue
            if t.kind == WORD and (t.text in _GLUE or t.text in extra) and t.value is None:
                continue
            return False
        return True

    def numbers(self) -> list[int]:
        return [
            i
            for i, t in enumerate(self.t)
            if isinstance(t.value, int) and not isinstance(t.value, bool) and t.kind in (NUM, WORD)
        ]

    def values(self) -> bool:
        return any(t.kind in (STATE, AREA, ZONE, FLAG, FLAGADJ, WDAY, DATE, WINDOW, OPENED) for t in self.t)

    def polarity(self, at: list[int]) -> list[bool] | None:
        """For each predicate position, whether it stands as said (True) or turned round. A
        negation word turns the next predicate; one that turns nothing leaves the proposition
        unread."""
        pending = 0
        out: list[bool] = []
        marks = set(at)
        for i in range(self.n):
            if self.w(i, _NEG) and not self.used[i]:
                pending += 1
                self.take(i)
            elif i in marks:
                out.append(pending % 2 == 0)
                pending = 0
        return None if pending else out


def _sign(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """Credits take part (and lower a total), or are left out."""
    p = _P(toks)
    if p.values() or p.numbers():
        return None
    subject = p.where(_CREDIT)
    neg = p.where(_NEGATIVE)
    p.take(*subject, *neg)
    for i in neg:
        if p.w(i + 1, _AMOUNT) or (i + 1 < p.n and p.t[i + 1].kind in (CENTS, UNITS, BUDGET, UNITW)):
            p.take(i + 1)
    below = [i for i in p.where(_set("below under")) if p.w(i + 1, _ZERO) and p.w(i - 1, _AMOUNT)]
    for i in below:
        p.take(i - 1, i, i + 1)
    named = bool(subject or neg or below)
    if not named and ctx.subject != "credit":
        return None
    pronouns = p.where(_PRONOUNS)
    p.take(*pronouns, *(i for i in p.where(_EACH) if p.w(i + 1, _CREDIT)))
    marks: list[int] = []
    ways: list[str] = []
    for i in range(p.n):
        if p.used[i] or p.t[i].kind != WORD:
            continue
        text = p.t[i].text
        way = None
        if text in _PHRASAL:
            continue
        particle = next(
            (k for k in range(i + 1, min(p.n, i + 5)) if p.t[k].kind == WORD and p.t[k].text in _PHRASAL),
            None,
        )
        if particle is not None and text in _PHRASAL[p.t[particle].text][1]:
            way = _PHRASAL[p.t[particle].text][0]
            p.take(particle)
        elif text in _LOWER:
            way = "lower"
        elif text in _OUT and text != "left":
            way = "out"
        elif text in _TREAT and any(p.w(k, _set("as")) for k in range(i + 1, min(p.n, i + 4))):
            way = "in"  # "treat credits as negative amounts": taken as they stand
        elif text in _IN:
            way = "in"
        elif text in _REACH and _bound_after(p, i):
            way = "reach"
        elif text in _BENEATH and _bound_after(p, i):
            way = "beneath"
        elif text in _LET:
            p.take(i)
            continue
        if way is not None:
            p.take(i)
            marks.append(i)
            ways.append(way)
    # "as (the) negative amounts (they are)", "as they are", "as stored": taken as they stand.
    for i in p.where(_set("as")):
        k = i + 1
        while p.w(k, _set("the a")):
            k += 1
        if k < p.n and p.used[k] and (p.w(k, _NEGATIVE) or p.w(k, _CREDIT)):
            p.take(i)
        elif p.w(k, _set("they it")) and p.w(k + 1, _set("are is stand stands")):
            p.take(i, k, k + 1)
            if p.w(k + 2, _AS_GIVEN):
                p.take(k + 2)
        elif p.w(k, _AS_GIVEN):
            p.take(i, k)
    for i in p.where(_BOUND):
        p.take(i)
    for i in range(p.n):
        if p.w(i, _TOTAL) or p.t[i].kind in (CENTS, UNITS, BUDGET, UNITW):
            p.take(i)
        elif p.t[i].kind in (ENT, AREAN, REGIONN) and (p.w(i + 1, _TOTAL) or p.w(i + 1, _set("'s"))):
            p.take(i)
    said = p.polarity(marks)
    if said is None or not p.done(_set("and or letting")):
        return None
    directions: set[str] = set()
    for way, plain in zip(ways, said, strict=True):
        if way in ("in", "lower"):
            directions.add(way if plain else "out")
        elif way == "out":
            directions.add("out" if plain else "in")
        elif way == "reach":
            directions.add("in" if plain else "out")
        elif way == "beneath":
            directions.add("out" if plain else "unknown")
    ctx.subject = "credit"
    if not directions:
        # "credits are negative charges": it says only what a credit is.
        return [Claim("aside")] if named and neg else None
    if "unknown" in directions or ("out" in directions and directions - {"out"}):
        return None
    if directions == {"out"}:
        return [Claim("sign_out")]
    return [Claim("sign", ("effect" if "lower" in directions else "in",))]


def _bound_after(p: _P, i: int) -> bool:
    return any(p.w(k, _BOUND) for k in range(i + 1, min(p.n, i + 4)))


def _repeat(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """How repeated rows count: every row, each entity once, or repeats change nothing."""
    p = _P(toks)
    if p.values() or p.numbers() and not all(p.t[i].text in ("one", "two", "three") for i in p.numbers()):
        return None
    if p.kinds(CENTS, UNITS, BUDGET, UNITW, AREAN, REGIONN):
        return None
    rows = p.kinds(ITEM, ROW, ROWID)
    ents = p.kinds(ENT)
    repeats = p.where(_REPEAT_N)
    once = p.where(_ONCE)
    p.take(*rows, *ents, *repeats, *once)
    # "each time (it|they) appear(s)", "every time", "on its own", "in its own right", "as its own
    # check", "as one check", "a separate check".
    each_time = [i for i in p.where(_EACH) if p.w(i + 1, _set("time"))]
    for i in each_time:
        p.take(i, i + 1)
        k = i + 2
        if p.w(k, _PRONOUNS):
            k += 1
        if p.w(k, _APPEAR):
            p.take(i + 2, k)
    own = [i for i in p.where(_set("own")) if p.w(i - 1, _set("its their"))]
    for i in own:
        p.take(i - 1, i)
        if p.w(i - 2, _set("on in as")):
            p.take(i - 2)
        if p.w(i + 1, _set("right")):
            p.take(i + 1)
    separate = [
        i for i in p.where(_set("separate distinct")) if i + 1 < p.n and p.t[i + 1].kind in (ITEM, ROW)
    ]
    p.take(*separate)
    single = [i for i in p.where(_set("one")) if i + 1 < p.n and p.t[i + 1].kind in (ITEM, ROW)]
    p.take(*single)
    eachs = p.where(_EACH)
    p.take(*eachs)
    verbs = p.where(_forms("count use include add take sum treat consider keep") | _set("counted"))
    p.take(*verbs)
    including = p.where(_set("including"))
    p.take(*including)
    same = [i for i in p.where(_set("same")) if p.w(i - 1, _set("the"))]
    for i in same:
        p.take(i)
        if i + 1 < p.n and (p.w(i + 1, _DAYW) or p.t[i + 1].kind in (ENT, DAY)):
            p.take(i + 1)
    # "count check rows, not stations": what is counted against what is not.
    against: str | None = None
    for i in p.where(_set("not")):
        k = i + 1
        while p.w(k, _set("the a an")):
            k += 1
        if k < p.n and p.t[k].kind in (ENT, ITEM, ROW) and i and p.t[i - 1].kind in (ITEM, ROW, ENT):
            against = "entity" if p.t[k].kind == ENT else "row"
            p.take(i, k)
    # "a station with two such checks counts twice" (or "counts once"): the entity is the
    # subject, the rows are what it has.
    owner = (
        bool(ents)
        and bool(rows)
        and ents[0] < rows[0]
        and any(p.w(k, _set("with has have")) for k in range(ents[0], rows[0]))
    )
    twice = p.where(_set("twice"))
    p.take(*twice, *p.where(_set("such")))
    if owner:
        p.take(*(i for i in p.numbers() if ents[0] < i < rows[0]), *p.where(_set("with has have")))
    neutral = p.where(_CHANGE)
    nothing = [i for i in neutral if p.t[i].text in ("nothing", "difference", "effect", "anything", "result")]
    for i in nothing:
        if p.w(i - 1, _set("no")):
            p.take(i - 1)  # "make no difference": the word of absence belongs to the noun
            if p.w(i - 2, _forms("make") | _set("made")):
                p.take(i - 2)
    neutral_verbs = [i for i in neutral if i not in nothing]
    p.take(*neutral)
    p.take(*p.where(_PRONOUNS))
    said = p.polarity(neutral_verbs) if neutral_verbs else p.polarity([])
    if said is None or not p.done(_set("and or for")):
        return None
    if neutral:
        # "repeated rows change nothing", "repeats do not matter", "make no difference".
        turned = [not s for s in said]
        verb_says_none = bool(neutral_verbs) and all(turned) and not nothing
        noun_says_none = bool(nothing) and not neutral_verbs
        noun_after_verb = bool(nothing) and bool(neutral_verbs) and all(said)
        if repeats and (verb_says_none or noun_says_none or noun_after_verb) and not once and not eachs:
            return [Claim("neutral")]
        return None
    copula = p.where(_set("is are")) and (separate or own or single)
    if not (verbs or including or copula):
        return None  # no verb: a fragment, not a statement of how rows count
    if against is not None:
        if once or twice or each_time:
            return None
        if against == "entity" and rows and p.t[rows[0]].kind in (ITEM, ROW):
            ctx.subject = "row"
            return [Claim("rows")]
        if against == "row" and ents:
            ctx.subject = "entity"
            return [Claim("once")]
        return None
    if owner:
        if twice or each_time:
            ctx.subject = "row"
            return [Claim("rows")]
        if once and not (own or separate or single):
            ctx.subject = "entity"
            return [Claim("once")]
        return None
    if twice:
        return None
    marked = bool(once or each_time or own or separate or single or repeats or including)
    if not marked:
        return None
    if ents and not rows and once and not each_time:
        ctx.subject = "entity"
        return [Claim("once")]
    if rows or repeats:
        if ents and once and not (each_time or own or separate or single):
            return None
        ctx.subject = "row"
        return [Claim("rows")]
    if ents and (each_time or own) and ctx.subject is None:
        return None
    return None


def _concession(toks: list[Tok], ctx: _Ctx) -> Claim | None:
    """ "even if the same batch appears in several rows", "even when the same station is checked
    several times", "even if it looks like a repeat of another row", "two rows look alike"."""
    p = _P(toks)
    if p.values() or p.kinds(CENTS, UNITS, BUDGET, UNITW, AREAN, REGIONN):
        return None
    if any(p.t[i].text not in ("one", "two", "three", "once") for i in p.numbers()):
        return None
    p.take(*p.kinds(ITEM, ROW, ROWID, ENT, DAY))
    p.take(
        *p.where(_REPEAT_N | _SEVERAL | _APPEAR | _LOOK | _PRONOUNS | _set("once times time than one two"))
    )
    p.take(*p.where(_DAYW))
    if any(p.w(i, _NEG) for i in range(p.n)):
        return None
    if not p.done(_set("or and for of")):
        return None
    if not (p.where(_REPEAT_N | _SEVERAL | _LOOK) or p.where(_set("once times"))):
        return None
    return Claim("concede")


def _edge_claim(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """One number on a bound counts or does not: "a row at exactly 0 cents does not", "exactly
    1,000 does not count", "a batch whose total is exactly 0 or below does not count"."""
    p = _P(toks)
    if p.values() or p.where(_ABSENT):
        return None
    numbers = p.numbers()
    zeros = p.where(_ZERO)
    if len(numbers) + len(zeros) != 1:
        return None
    at = (numbers or zeros)[0]
    n = 0 if zeros else int(p.t[at].value)  # type: ignore[arg-type]
    if numbers and p.t[at].kind == WORD and p.t[at].text == "one":
        return None
    p.take(at)
    exact = p.where(_EXACT)
    p.take(*exact)
    reach = None
    if p.w(at + 1, _set("or")) and (p.w(at + 2, _DOWN) or p.w(at + 2, _UP)):
        reach = "down" if p.w(at + 2, _DOWN) else "up"
        p.take(at + 1, at + 2)
    target = None
    field_name = None
    for i, t in enumerate(p.t):
        if t.kind in (ITEM, ROW, ROWID):
            target = target or "row"
            p.take(i)
        elif t.kind in (ENT, AREAN, REGIONN):
            target = "total"
            p.take(i)
        elif t.kind == CENTS or (t.kind == WORD and t.text == "cents"):
            field_name = "cents"
            p.take(i)
        elif t.kind == UNITW:
            field_name = "cents" if t.value == "cents" else "units"
            p.take(i)
        elif t.kind == UNITS:
            field_name = "units"
            p.take(i)
        elif t.kind == BUDGET:
            field_name = "budget"
            p.take(i)
        elif p.w(i, _EDGE_NOUN) and (t.text != "count" or p.w(i + 1, _set("of"))):
            if t.text in ("total", "sum"):
                target = "total"
            p.take(i)
    p.take(*p.where(_set("whose with at of on")))
    verdicts = [
        i
        for i in range(p.n)
        if p.w(i, _COUNTV)
        and not p.used[i]
        and not (p.t[i].text.endswith("ing") and i + 1 < p.n and p.t[i + 1].kind in (ITEM, ROW, ENT))
    ]
    outs = [i for i in range(p.n) if p.w(i, _EXCLV) and not p.used[i]]
    p.take(*verdicts, *outs)
    if p.w(p.n - 1, _set("not")) and p.w(p.n - 2, _set("does do is are")):
        # "a row at exactly 0 cents does not": the verdict of the clause before it.
        marks = [*verdicts, *outs, p.n - 1]
        p.take(p.n - 2, p.n - 1)
        said = p.polarity(marks[:-1]) if marks[:-1] else []
        if said is None or verdicts or outs:
            return None
        counts = False
    else:
        marks = sorted([*verdicts, *outs])
        said = p.polarity(marks)
        if said is None or len(marks) != 1:
            return None
        counts = said[0] if marks[0] in verdicts else not said[0]
    if not exact and target is None and field_name is None and reach is None:
        return None
    if not p.done():
        return None
    return [Claim("edge", (n, counts, target, field_name, reach))]


def _days(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """Named days of the month are part of the window, both ends count, or they count when they
    fall on the weekend."""
    p = _P(toks)
    if p.kinds(STATE, AREA, ZONE, FLAG, FLAGADJ, DATE, WINDOW, CENTS, UNITS, BUDGET):
        return None
    pairs: list[tuple[int, int]] = []
    for i, t in enumerate(p.t):
        if t.kind == NUM and isinstance(t.value, int) and 1 <= t.value <= 31:
            for k in (i - 1, i + 1):
                if p.w(k, frozenset(_MONTHS)):
                    pairs.append((_MONTHS[p.t[k].text], t.value))
                    p.take(i, k)
                    break
    rest = [i for i in p.numbers() if not p.used[i] and p.t[i].text not in ("two",)]
    if rest:
        return None
    both = p.where(_set("both two"))
    ends = p.where(_set("end ends endpoints"))
    p.take(*both, *ends, *p.where(_DAYW | _set("first last start")))
    counts = [i for i in range(p.n) if p.w(i, _forms("count include") | _set("inclusive included part"))]
    p.take(*counts)
    p.take(*p.where(_set("year window range period month")))
    weekend = [i for i in p.where(_set("weekend weekends")) if p.w(i - 1, _set("a the"))]
    fall = p.where(_forms("fall land") | _set("fell"))
    p.take(*weekend, *fall, *p.where(_PRONOUNS | _set("if when")))
    p.take(*p.kinds(WDAY))
    said = p.polarity(counts)
    if said is None or not counts or not all(said) or not p.done(_set("and or as counting")):
        return None
    out: list[Claim] = []
    if pairs:
        out.append(Claim("days_in", (tuple(pairs),)))
    elif both and (ends or p.where(_DAYW)):
        out.append(Claim("ends", ("incl",)))
    else:
        return None
    if weekend or p.kinds(WDAY):
        if not fall:
            return None
        out.append(Claim("weekend"))
    return out


def _span(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """A span is the later day minus the earlier one."""
    p = _P(toks)
    if p.values() or p.kinds(CENTS, UNITS, BUDGET, AREAN, REGIONN):
        return None
    if any(p.t[i].value not in (0, 1, 2) for i in p.numbers()):
        return None
    early = p.where(_EARLY)
    late = p.where(_LATE)
    days = p.where(_DAYW | _set("end ends endpoints")) + p.kinds(DAY)
    same = [i for i in p.where(_set("same same-day")) if p.w(i + 1, _DAYW) or p.t[i].text == "same-day"]
    minus = p.where(_set("minus"))
    adds = p.where(_ADD)
    zero = [i for i in p.numbers() if p.t[i].value == 0] + p.where(_ZERO)
    p.take(*early, *late, *days, *same, *minus, *adds, *zero)
    p.take(*p.kinds(ITEM, ROW, ENT))
    p.take(*[i for i in p.numbers() if p.t[i].value in (1, 2)])
    p.take(
        *p.where(
            _set(
                "one two both ends end from counting count counts counted give gives giving as is take taking"
            )
        )
    )
    p.take(*p.where(_set("in")))
    verbs = [i for i in adds if p.t[i].text not in ("extra", "additional", "plus")]
    said = p.polarity(verbs)
    if said is None or not p.done(_set("and for without to")):
        return None
    turned = [not s or p.w(v - 1, _set("without")) for v, s in zip(verbs, said, strict=True)]
    if adds and not (verbs and all(turned)):
        return None  # "add one" would be the span plus a day
    # A worked rule: two days named by order with a minus, or day 0 at the first day, or one day
    # not added, or the same day giving 0.
    shaped = (early and late and (minus or adds)) or (early and zero) or (same and zero) or (adds and days)
    if not shaped:
        return None
    if early and late and not minus and not adds and not zero:
        return None
    return [Claim("span", ("minus",))]


def _unit(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """The answer is a whole number of a unit, or nothing is rounded."""
    p = _P(toks)
    if p.values() or p.numbers() and not all(p.t[i].text == "one" for i in p.numbers()):
        return None
    rounding = p.where(_ROUND)
    if rounding:
        p.take(*rounding)
        said = p.polarity(rounding)
        if said is None or any(said) or not p.done(_set("without")) and not p.where(_set("without")):
            return None
        if not p.done(_set("without")):
            return None
        return [Claim("aside")]
    formats = p.where(_FORMAT | _set("one"))
    says = p.where(_SAY)
    p.take(*formats, *says, *p.where(_set("that the this sum total count number")))
    named: set[str] = set()
    for i, t in enumerate(p.t):
        if t.kind == ENT:
            named.add("entities")
        elif t.kind in (ITEM, ROW):
            named.add("rows")
        elif t.kind == UNITW:
            named.add("cents" if t.value == "cents" else "units")
        elif t.kind == UNITS:
            named.add("units")
        elif t.kind == CENTS or t.kind == BUDGET or (t.kind == WORD and t.text == "cents"):
            named.add("cents")
        elif t.kind == WORD and t.text in ("days", "day"):
            named.add("days")
        elif t.kind in (AREAN, REGIONN):
            named.add("places")
        else:
            continue
        p.take(i)
    if not (formats and (says or p.where(_set("as in")))) or len(named) > 1:
        return None
    if p.where(_NEG) or not p.done(_set("of with in")):
        return None
    return [Claim("unit", (next(iter(named), None),))]


def _scope(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """A dimension left open, all places, every row of an entity, dates as recorded."""
    p = _P(toks)
    if p.kinds(STATE, AREA, ZONE, FLAG, FLAGADJ, DATE, WINDOW, WDAY, OPENED) or p.numbers():
        return None
    # "ignore the sign and size of the dye cost": the field plays no part.
    ignore = p.where(_set("ignore ignoring disregard disregarding"))
    fields = [i for i, t in enumerate(p.t) if t.kind in (CENTS, UNITS)]
    if ignore:
        aspects = p.where(_ASPECT)
        if len(ignore) != 1 or ignore[0] != 0 or len(fields) != 1 or not aspects:
            return None
        p.take(*ignore, *aspects, *fields)
        if p.where(_NEG) or not p.done(_set("and of")):
            return None
        name = "cents" if p.t[fields[0]].kind == CENTS else "units"
        return [Claim("field_open", (name,))]
    # "use the check_day date as given, with no time zone shift".
    if p.kinds(DAY) and p.where(_AS_GIVEN | _set("calendar")) and p.w(0, _SAY | _set("taking take using")):
        p.take(0, *p.kinds(DAY), *p.where(_AS_GIVEN | _DAYW | _set("calendar")))
        if p.done(_set("as")):
            return [Claim("aside")]
        return None
    tz = p.where(_TZ)
    if tz and p.w(0, _set("with without")):
        p.take(0, *tz)
        if p.w(1, _set("no any")):
            p.take(1)
        if p.done():
            return [Claim("aside")]
        return None
    # "across all of its checks", "over all its treatment rows": every row of the entity.
    if p.w(0, _set("across over")) and p.w(1, _set("all every")):
        p.take(0, 1, *p.kinds(ITEM, ROW))
        if p.kinds(ITEM, ROW) and p.done(_set("of its their")):
            return [Claim("aside")]
        return None
    return None


def _ties_alone(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """ "stations tie freely here", "batches that tie on a total are each counted on their own",
    "every station above the bound counts" (said as the reason ties do not matter)."""
    p = _P(toks)
    if p.values() or p.numbers():
        return None
    ties = p.where(_TIE)
    if ties:
        p.take(*ties, *p.kinds(ENT, AREAN, REGIONN))
        p.take(*p.where(_set("freely here total each counted count own their on own")))
        if p.where(_NEG) or not p.done():
            return None
        return [Claim("ties", ("free",))]
    bound = p.where(_BOUND)
    above = p.where(_set("above over"))
    if bound and above and p.kinds(ENT):
        p.take(*bound, *above, *p.kinds(ENT), *p.where(_EACH | _COUNTV))
        if p.where(_NEG) or not p.done():
            return None
        return [Claim("kept_up")]
    return None


def _fill(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """ "a dye house with no rows has a total of 0 and still takes part", "work orders with no
    operations have a total of 0 and so do not qualify", "rows with 0 metres add nothing"."""
    p = _P(toks)
    if p.values():
        return None
    groups = p.kinds(ENT, AREAN, REGIONN)
    rows = p.kinds(ITEM, ROW)
    if ctx.subject == "zero" and len(groups) == 1 and not rows:
        # "... but still belong to their batch": the rows with 0 stay in their group.
        p.take(*groups, *p.where(_forms("belong") | _set("their its still")))
        if p.where(_forms("belong")) and not p.where(_NEG) and p.done():
            return [Claim("aside")]
        return None
    numbers = p.numbers()
    zero = [i for i in numbers if p.t[i].value == 0] + p.where(_ZERO)
    if len(numbers) != len([i for i in numbers if p.t[i].value == 0]):
        return None
    if rows and not groups:
        # "rows with 0 metres add nothing but still belong to their batch"
        fields = p.kinds(UNITS, UNITW, CENTS)
        if len(zero) != 1 or len(fields) != 1:
            return None
        p.take(*rows, *zero, *fields, *p.where(_set("with add adds nothing")))
        if not p.done():
            return None
        name = "cents" if p.t[fields[0]].kind == CENTS else "units"
        ctx.subject = "zero"
        return [Claim("zero_in", (name,))]
    if not groups:
        if ctx.subject in ("area", "region", "entity"):
            p.take(*p.where(_set("still takes take part in comparison ranking spread")))
            p.take(*p.where(_forms("qualify count")))
            said = p.polarity(p.where(_forms("qualify count") | _set("takes take")))
            if said is None or not p.done():
                return None
            if p.where(_set("part")) and all(said):
                return [Claim("fill", (ctx.subject,))]
            if p.where(_forms("qualify count")) and not any(said):
                return [Claim("zero_fails")]
        return None
    kind = {AREAN: "area", REGIONN: "region", ENT: "entity"}[p.t[groups[0]].kind]
    absent = [i for i in p.where(_set("no without")) if i > groups[0]]
    if len(groups) != 1 or not absent or len(zero) != 1 or not rows and not p.where(_set("rows")):
        return None
    p.take(
        groups[0],
        absent[0],
        *rows,
        *zero,
        *p.where(_set("total sum value count with qualifying matching such")),
    )
    p.take(*p.where(_set("has have gets get counts count as")))
    if not p.done():
        return None
    ctx.subject = kind
    return [Claim("fill", (kind,))]


def _measure(toks: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """ "meaning the signed sum of dye_cost_cents": the measure named again."""
    p = _P(toks)
    if p.values() or p.numbers():
        return None
    lead = p.where(_MEASURE_OF)
    fields = p.kinds(CENTS, UNITS)
    if not lead or lead[0] != 0 or len(fields) != 1:
        return None
    p.take(*lead, *fields, *p.where(_SIGNED | _set("sum total of")))
    if not p.where(_set("sum total")) or not p.done():
        return None
    name = "cents" if p.t[fields[0]].kind == CENTS else "units"
    if not p.where(_SIGNED) and name == "cents":
        return None
    return [Claim("measure", (name,))]


def _conditional(cond: list[Tok], then: list[Tok], ctx: _Ctx) -> list[Claim] | None:
    """An opener, a condition and a consequent."""
    k = 0
    while k < len(cond) and cond[k].kind == WORD and cond[k].text in ("and", "but", "so", "or"):
        k += 1
    if k >= len(cond) or cond[k].text not in _OPENERS:
        return None
    cond = cond[k + 1 :]
    then = [t for t in then if not (t.kind == WORD and t.text in ("then",))]
    value = _answer(then)
    c = _P(cond)
    named = tuple(t for t in cond if t.kind in (STATE, AREA, ZONE, WDAY, FLAG, FLAGADJ))
    if c.where(_TIE):
        return _tie_rule(c, then, value)
    places = c.kinds(AREA, ZONE)
    if places and c.where(_set("more larger higher greater")) and not c.where(_ABSENT):
        return _clamp(c, then, value)
    absent = c.where(_ABSENT) + [i for i in c.where(_set("not")) if c.w(i + 1, _set("any"))]
    if absent and value is not None:
        return _empty(c, value, named)
    return None


def _answer(then: list[Tok]) -> int | None:
    """The value a consequent gives: "answer 0", "the answer is also 0", "report 0", "give -1"."""
    p = _P(then)
    numbers = p.numbers() + p.where(_ZERO)
    if len(numbers) != 1:
        return None
    at = numbers[0]
    value = 0 if p.t[at].text == "zero" else int(p.t[at].value)  # type: ignore[arg-type]
    if (
        at
        and p.t[at - 1].kind == WORD
        and p.t[at - 1].text in ("minus", "negative")
        or (at and p.t[at - 1].kind == P and p.t[at - 1].text == "-")
    ):
        value = -value
        p.take(at - 1)
    p.take(at, *p.where(_SAY | _set("answer result figure count total value number also simply just")))
    p.take(*p.where(_set("minus negative")))
    if not p.done():
        return None
    return value


def _empty(c: _P, value: int, named: tuple[Tok, ...]) -> list[Claim] | None:
    """The condition says nothing is there."""
    c.take(*c.where(_ABSENT | _QUALIFY | _set("not any there")))
    c.take(*c.kinds(ITEM, ROW, ROWID, ENT, AREAN, REGIONN, STATE, AREA, ZONE, WDAY, FLAG, FLAGADJ, DAY))
    c.take(*c.where(_set("weekend at all qualifying such the that in range window period")))
    # "if none has a negative total": the bound the plan keeps, restated.
    restated: list[Claim] = []
    negative = c.where(_NEGATIVE)
    if negative:
        c.take(*negative, *c.where(_TOTAL))
        restated.append(Claim("edge", (0, False, "total", None, "up")))
    if c.numbers() or not c.done(_set("has have had")):
        return None
    if value != 0:
        return [Claim("empty_other", (value,))]
    return [Claim("empty", (0,), named), *restated]


def _clamp(c: _P, then: list[Tok], value: int | None) -> list[Claim] | None:
    """ "if Marsh has more, or the two are equal, answer 0": a difference held at 0."""
    c.take(*c.kinds(AREA, ZONE, ITEM, ROW, ENT))
    c.take(*c.where(_set("more larger higher greater two equal level same tied or has have had recorded")))
    if value is None or not c.done():
        return None
    if value == 0:
        return [Claim("clamp")]
    return None


def _tie_rule(c: _P, then: list[Tok], value: int | None) -> list[Claim] | None:
    """ "if two houses tie for highest or lowest", with what follows."""
    c.take(*c.where(_TIE | _DAYW), *c.kinds(ENT, AREAN, REGIONN, ITEM, ROW))
    c.take(
        *c.where(
            _set("two three more several or for the most fewest highest lowest top bottom largest smallest")
        )
    )
    c.take(*c.where(_set("there is a any")))
    if c.numbers() and not all(c.t[i].text in ("two", "three") for i in c.numbers()):
        return None
    if not c.done():
        return None
    if value is not None:
        return [Claim("ties", ("zero",))] if value == 0 else [Claim("empty_other", (value,))]
    t = _P(then)
    # "the gap is still (just) the highest total minus the lowest total", "the gap is still taken
    # between the highest and lowest totals".
    if t.where(_set("gap difference spread")) and (
        t.where(_set("minus between")) and t.where(_set("highest largest"))
    ):
        t.take(
            *t.where(_set("gap difference spread minus between highest lowest largest smallest total totals"))
        )
        t.take(*t.where(_set("taken still just and")))
        if t.done():
            return [Claim("ties", ("use",)), Claim("spread")]
        return None
    # "just use their shared value", "the figure is the same, so just give it", "use the tied
    # count".
    if t.where(_SHARED | _set("tied")) or (t.where(_set("same")) and t.where(_set("figure value total"))):
        t.take(*t.where(_SHARED | _set("tied use give it value figure total count so just their the")))
        if t.done():
            return [Claim("ties", ("use",))]
        return None
    # "the smaller id wins", "take the one with the earliest id", "alphabetical first".
    small = t.where(_SMALL)
    large = t.where(_LARGE)
    ids = t.where(_ORDER_ID) + t.kinds(ROWID) + [i for i in t.kinds(ENT) if t.t[i].text.endswith(" id")]
    names = t.where(_ORDER_NAME)
    if (small or large) and (ids or names) and len(small) + len(large) == 1:
        t.take(*small, *large, *ids, *names, *t.where(_WIN | _set("one with order in by goes come comes")))
        t.take(*t.kinds(ENT, AREAN, REGIONN))
        if not t.done():
            return None
        order = "asc" if small else "desc"
        return [Claim("ties", ("break", ("name" if names else "id", order)))]
    # "the later day wins": a tie broken by a day is no rule the plan family has.
    if (small or large) and (t.where(_DAYW) or t.kinds(DAY)):
        t.take(*small, *large, *t.where(_DAYW), *t.kinds(DAY), *t.where(_WIN | _set("one with goes")))
        t.take(*t.kinds(ENT, AREAN, REGIONN))
        if t.done():
            return [Claim("ties", ("day",))]
    return None


def _compare(words: list[Tok]) -> tuple[int, Claim] | None:
    """ "compare A with B (on ...)", "compare the three workshops": how far the opener reaches and
    what it claims."""
    k = 1 if words and words[0].kind == WORD and words[0].text in ("and", "so", "then") else 0
    if not (k < len(words) and words[k].kind == WORD and words[k].text in _CMP):
        return None
    i = k + 1
    places: list[str] = []
    count: int | None = None
    kinds: set[str] = set()
    while i < len(words):
        t = words[i]
        if t.kind in (AREA, ZONE):
            places.append(str(t.value))
            kinds.add(t.kind)
        elif t.kind in (AREAN, REGIONN):
            kinds.add(AREA if t.kind == AREAN else ZONE)
        elif t.kind == WORD and isinstance(t.value, int) and not isinstance(t.value, bool) and count is None:
            count = t.value
        elif t.kind == WORD and t.text in _VERSUS | _set("the all"):
            pass
        else:
            break
        i += 1
    if len(kinds) != 1 or (len(places) < 2 and count is None) or (places and count is not None):
        return None
    if i < len(words) and not (words[i].kind == WORD and words[i].text in _CMP_BY):
        return None
    if i < len(words) and i + 1 >= len(words):
        return None
    kind = "area" if AREA in kinds else "zone"
    return i, Claim("compare", (kind, tuple(sorted(places)), count))


def _compared(payload: tuple, view: View) -> bool:
    """Whether the plan compares the places the opener names."""
    kind, places, count = payload
    total = view.places[0] if kind == "area" else view.places[1]
    group = "area" if kind == "area" else "region"
    if places and view.shape == "gap":
        return set(view.pair) == set(places)
    if (len(places) if places else count) != total:
        return False
    # Every one of the places named is compared, one without rows too.
    return view.group == group and view.fills and view.shape in ("spread", "lead", "top", "peak")


def _over_rows(view: View) -> bool:
    """Whether the plan counts or adds rows, directly or in a stage."""
    if view.unit in ("rows", "units", "cents"):
        return True
    return any(what in ("rows", "units", "cents") for what, _, _ in view.bounds) or bool(
        view.summed & {"units", "cents"}
    )


def _edge(payload: tuple, view: View) -> bool:
    """Whether a number said to count or not agrees with every bound beside it of the kind it
    speaks of, and the plan has one."""
    n, counts, target, name, reach = payload
    beside: list[tuple[str, int]] = []
    for what, op, m in view.bounds:
        row = what.startswith("row:")
        if target == "row" and not row:
            continue
        if target == "total" and row:
            continue
        if name is not None and what.removeprefix("row:") not in (
            name,
            "budget" if name == "cents" else name,
        ):
            continue
        if abs(m - n) <= 1:
            beside.append((op, m))
    if not beside:
        return False
    probes = [n] + ([n - 1, n - 2] if reach == "down" else [n + 1, n + 2] if reach == "up" else [])
    return all(_HOLDS[op](v, m) == counts for op, m in beside for v in probes)


def _days_in(pairs: tuple[tuple[int, int], ...], view: View) -> bool:
    """Whether every named day of the month is a day of a bound of the plan that includes it."""
    ends = view.every_day
    if not ends:
        return False
    for month, day in pairs:
        if not any(
            op in ("ge", "le", "eq") and int(d[5:7]) == month and int(d[8:10]) == day for op, d in ends
        ):
            return False
    return True


def _named(values: tuple[Tok, ...], view: View) -> bool:
    """Every release value a claim names is a value of the plan."""
    for t in values:
        if t.kind == STATE and t.value not in view.states:
            return False
        if t.kind == AREA and t.value not in view.areas and view.group != "area":
            return False
        if t.kind == ZONE and t.value not in view.zones and view.group != "region":
            return False
        if t.kind in (FLAG, FLAGADJ) and not view.flagged:
            return False
        if t.kind == WDAY and not (isinstance(t.value, frozenset) and t.value <= view.every_weekday):
            return False
    return True
