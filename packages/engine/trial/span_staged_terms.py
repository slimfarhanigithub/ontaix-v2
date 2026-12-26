"""Release terms and tokens for the staged reader. Pure: no model, no data.

A question is cut into sentences and each sentence into tokens. A token is a plain word, a whole
number, a calendar date, or a release term: the entity noun, the item noun, a released field
written with underscores or spaces, a state, a permitted area, a permitted parent region, the
flag. Every term comes from the release; nothing here names a business.

Sentence ends are ".", "?", "!" and ";". A discourse marker that opens a new stage ("then",
"finally", "Step 2:", "Second,") also ends the sentence before it, and so does ", and" before an
instruction verb. Commas, dashes, colons and brackets carry no meaning of their own and are
dropped once the sentences are cut.

A word the lexer cannot type (a decimal, a currency sign, a date without a year or in a numeric
format) becomes a token of kind "bad", which no grammar rule accepts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release

MAX_QUESTION = 1500
MAX_SENTENCES = 12
MAX_TOKENS = 90

# Token kinds of release terms.
ENT = "ENT"
ITEM = "ITEM"
ROW = "ROW"
UNITS = "UNITS"
CENTS = "CENTS"
DAY = "DAY"
STATUS = "STATUS"
AREAN = "AREAN"
FLAG = "FLAG"
FLAGADJ = "FLAGADJ"
OPENED = "OPENED"
BUDGET = "BUDGET"
REGIONN = "REGIONN"
GROUPADJ = "GROUPADJ"
STATE = "STATE"
AREA = "AREA"
ZONE = "ZONE"
UNITW = "UNITW"
NUM = "NUM"
DATE = "DATE"
WORD = "w"
BAD = "bad"

_MONTHS = {
    name: i + 1
    for i, names in enumerate(
        (
            ("january", "jan"),
            ("february", "feb"),
            ("march", "mar"),
            ("april", "apr"),
            ("may",),
            ("june", "jun"),
            ("july", "jul"),
            ("august", "aug"),
            ("september", "sep", "sept"),
            ("october", "oct"),
            ("november", "nov"),
            ("december", "dec"),
        )
    )
    for name in names
}
_MONTH = "(" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\.?"
_DATES = (
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), "ymd"),
    (re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + _MONTH + r",?\s+(\d{4})\b", re.I), "dmy"),
    (re.compile(r"\b" + _MONTH + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", re.I), "mdy"),
)
_NUMBER_WORDS = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
        "sixteen seventeen eighteen nineteen twenty".split()
    )
}
_SUFFIXES = (" name", " code", " id", " label", " key")
# Last words of a quantity field that are no unit of their own.
_NO_UNIT = frozenset("count number quantity total amount value size level score qty".split())
# Words that open a new stage of a staged question.
_ORDINALS = {
    "first": 1,
    "firstly": 1,
    "second": 2,
    "secondly": 2,
    "third": 3,
    "thirdly": 3,
    "fourth": 4,
    "fifth": 5,
}
_NEXT = frozenset("then next afterwards finally lastly".split())
_LAST = frozenset({"finally", "lastly"})
# Verbs that open an instruction after ", and".
_INSTRUCT = frozenset(
    """
    tell give report return count keep add sum total compute calculate find work show let take how what
    retain select drop discard exclude tally determine state answer
    """.split()
)
_PIECE = re.compile(
    r"\x00\d+\x00|[A-Za-z][A-Za-z0-9_]*(?:['-][A-Za-z]+)*|\d[\d,]*(?:\.\d+)?|>=|<=|[<>=]|[.?!;:,()\-]|\S"
)


@dataclass(frozen=True)
class Tok:
    """One token: its kind, its lower-case text, and the value of a release term, number or date."""

    kind: str
    text: str
    value: object = None
    start: int = 0
    end: int = 0


@dataclass(frozen=True)
class Sentence:
    """The tokens of one sentence and the stage marker that opened it.

    `step` is the number of a "Step N" or ordinal marker (0 when none), `later` is set by "then"
    or "next", and `last` by "finally" or "lastly".
    """

    tokens: tuple[Tok, ...]
    step: int = 0
    later: bool = False
    last: bool = False
    start: int = 0
    end: int = 0


class Terms:
    """The vocabulary of one release: every form of every term, longest first."""

    def __init__(self, r: Release):
        e = r.detail if isinstance(r, RelatedRelease) else r
        self.related = isinstance(r, RelatedRelease)
        self.event = e
        table: dict[tuple[str, ...], set[tuple[str, object]]] = {}

        def put(forms: set[tuple[str, ...]], kind: str, value: object = None) -> None:
            for f in forms:
                if f:
                    table.setdefault(f, set()).add((kind, value))

        def weak(forms: set[tuple[str, ...]], kind: str) -> None:
            """A field name without its suffix names the field unless the word names another term:
            "scan" of scan_code stays the item noun of "parcel scan"."""
            put({f for f in forms if f not in table}, kind)

        entity, item = e.entity.casefold().split(), e.item.casefold().split()
        put(_forms(e.entity), ENT)
        put(_forms(e.item), ITEM)
        if entity[-1] != item[-1]:
            # The head noun alone names the entity or the item when it names only one of them.
            put(_forms(entity[-1]), ENT)
            put(_forms(item[-1]), ITEM)
        put(_field_forms(e.fields[1]), ENT)
        put({("row",), ("rows",), ("record",), ("records",)}, ROW)
        put(_field_forms(e.fields[4]), UNITS)
        put(_field_forms(e.fields[5]), CENTS)
        put(_field_forms(e.fields[2]) | _day_forms(e.fields[2]), DAY)
        put(_field_forms(e.fields[3]) | {("status",)}, STATUS)
        put(_field_forms(e.fields[7]), AREAN)
        flag = e.flag.casefold().split()
        if len(flag) > 1 and flag[-1] in _plural(item[-1]) | {item[-1]}:
            # "undocumented operation": the flag is an adjective of the item noun.
            put({tuple(flag[:-1])}, FLAGADJ)
            put({(e.fields[8].casefold(),)}, FLAGADJ if e.fields[8].casefold() == flag[0] else FLAG)
        else:
            put(_forms(e.flag) | _field_forms(e.fields[8]), FLAG)
        last = e.fields[4].casefold().split("_")[-1]
        if last not in _NO_UNIT:
            put({(w,) for w in _plural(last) | {last.removesuffix("s")}}, UNITW, "units")
        put({("cent",), ("cents",)}, UNITW, "cents")
        words = e.fields[4].casefold().split("_")
        if last in _NO_UNIT and len(words) > 1:
            # "parcels" counts what parcel_count counts, unless the word names another term.
            stem = words[-2]
            put({(w,) for w in _plural(stem) | {stem} if (w,) not in table}, UNITW, "units")
        for name, code in e.states:
            put({tuple(name.casefold().split())}, STATE, code)
        for area in e.permitted_areas:
            put({tuple(area.casefold().split())}, AREA, area)
        if isinstance(r, RelatedRelease):
            for zone in r.permitted_zones:
                put({tuple(zone.casefold().split())}, ZONE, zone)
        weak(_forms(_stripped(e.fields[3])), STATUS)
        weak(_forms(_stripped(e.fields[7])), AREAN)
        self.area_nouns = {f[-1] for f in _forms(_stripped(e.fields[7]))}
        self.region_nouns: set[str] = set()
        if isinstance(r, RelatedRelease):
            key, opened, budget, region = r.parent_fields
            put(_field_forms(key), ENT)
            put(_field_forms(opened) | _day_forms(opened), OPENED)
            put(_field_forms(budget), BUDGET)
            put(_field_forms(region), REGIONN)
            weak(_forms(_stripped(region)), REGIONN)
            self.region_nouns = {f[-1] for f in _forms(_stripped(region))}
        # The last word of a place noun names the place when no other term uses that word.
        taken = {f for f in table if len(f) == 1}
        for nouns, kind in ((self.area_nouns, AREAN), (self.region_nouns, REGIONN)):
            for noun in sorted(nouns):
                if (noun,) not in taken:
                    put({(noun,)}, kind)
        # An adjective of a place noun: "regional", "network-level", "depot-wise".
        for nouns, value in ((self.area_nouns, "area"), (self.region_nouns, "region")):
            for noun in sorted(nouns):
                for adj in (noun + "al", noun + "-level", noun + "-wise", noun + "wise"):
                    if (adj,) not in table:
                        put({(adj,)}, GROUPADJ, value)
        # A form that two terms share names neither.
        self.table = {f: next(iter(v)) for f, v in table.items() if len(v) == 1}
        self.longest = max((len(f) for f in self.table), default=1)
        # Words of each measure field: a noun built on one of them refers to that measure.
        self.measure_words = {
            "units": {w for w in e.fields[4].casefold().split("_")},
            "cents": {w for w in e.fields[5].casefold().split("_")},
        }
        if isinstance(r, RelatedRelease):
            self.measure_words["budget"] = {w for w in r.parent_fields[2].casefold().split("_")}


def sentences(question: str, r: Release) -> tuple[Sentence, ...]:
    """The sentences of a question with their stage markers, or ValueError when it is out of
    bounds or its markers are out of order."""
    if not isinstance(question, str) or not 0 < len(question) <= MAX_QUESTION:
        raise ValueError("Question out of bounds")
    toks = _link(_pieces(question), Terms(r))
    if len(toks) > 4 * MAX_TOKENS:
        raise ValueError("Question out of bounds")
    runs: list[list[Tok]] = [[]]
    i = 0
    while i < len(toks):
        t = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        after = toks[i + 2] if i + 2 < len(toks) else None
        if t.kind == "p" and t.text in ".?!;":
            runs.append([])
        elif (
            _is(t, ",")
            and _is(nxt, "and", "but")
            and after is not None
            and after.kind == WORD
            and after.text in _NEXT | _INSTRUCT | set(_ORDINALS)
        ):
            runs.append([])
            i += 1  # the conjunction
        elif _is(t, ",") and nxt is not None and nxt.kind == WORD and nxt.text in _NEXT:
            runs.append([])
        elif _is(t, "and") and nxt is not None and nxt.kind == WORD and nxt.text in _NEXT and runs[-1]:
            runs.append([])
        else:
            runs[-1].append(t)
        i += 1
    out: list[Sentence] = []
    pending = 0
    for run in runs:
        step, later, last = pending, False, False
        pending = 0
        body = list(run)
        if len(body) == 1 and body[0].kind == NUM and not step:
            pending = int(str(body[0].value))  # "1." before its sentence
            continue
        if len(body) >= 2 and body[0].text == "step" and body[1].kind == NUM:
            # "Step 2" opens a stage even where "step" is also a noun of the release.
            step, body = int(str(body[1].value)), body[2:]
        elif len(body) >= 2 and body[0].kind == NUM and _is(body[1], ")"):
            step, body = int(str(body[0].value)), body[2:]
        elif len(body) >= 3 and _is(body[0], "(") and body[1].kind == NUM and _is(body[2], ")"):
            step, body = int(str(body[1].value)), body[3:]
        elif body and body[0].kind == WORD and body[0].text in _ORDINALS and not step:
            step, body = _ORDINALS[body[0].text], body[1:]
        elif body and body[0].kind == WORD and body[0].text in _NEXT:
            later, last = True, body[0].text in _LAST
            body = body[1:]
        body = [t for t in body if not (t.kind == "p" and t.text in ",:()-")]
        if not body:
            if step or later:
                raise ValueError("A stage marker without a sentence")
            continue
        if len(body) > MAX_TOKENS:
            raise ValueError("Sentence out of bounds")
        out.append(Sentence(tuple(body), step, later, last, body[0].start, body[-1].end))
    if not out or len(out) > MAX_SENTENCES:
        raise ValueError("Question out of bounds")
    numbered = [s.step for s in out if s.step]
    if numbered and numbered != list(range(1, len(numbered) + 1)):
        raise ValueError("Stage markers out of order")
    if numbered and out[0].step != 1:
        raise ValueError("Stage markers out of order")
    if out[0].later:
        raise ValueError("Stage markers out of order")
    return tuple(out)


def tokens(question: str, r: Release) -> list[Tok]:
    """Every token of the question in order, punctuation included, with release terms linked."""
    if not isinstance(question, str) or not 0 < len(question) <= MAX_QUESTION:
        raise ValueError("Question out of bounds")
    return _link(_pieces(question), Terms(r))


def month_words() -> frozenset[str]:
    return frozenset(_MONTHS)


def _plural(word: str) -> set[str]:
    out = {word}
    if word.endswith("y") and len(word) > 2 and word[-2] not in "aeiou":
        out.add(word[:-1] + "ies")
    elif word.endswith(("s", "x", "z", "ch", "sh")):
        out.add(word + "es")
    else:
        out.add(word + "s")
    return out


def _forms(phrase: str) -> set[tuple[str, ...]]:
    """A phrase and its regular plural, as word tuples."""
    words = phrase.casefold().replace("_", " ").split()
    if not words:
        return set()
    return {(*words[:-1], last) for last in _plural(words[-1])}


def _field_forms(name: str) -> set[tuple[str, ...]]:
    """A released field name: as written, with spaces, and the regular plural of its last word."""
    return {(name.casefold(),)} | _forms(name)


def _stripped(name: str) -> str:
    spaced = name.casefold().replace("_", " ")
    for s in _SUFFIXES:
        if spaced.endswith(s) and spaced != s.strip():
            return spaced.removesuffix(s)
    return spaced


def _day_forms(name: str) -> set[tuple[str, ...]]:
    """A day field also written with "date": "check date" for check_day."""
    words = name.casefold().split("_")
    if words[-1] not in ("day", "date"):
        return set()
    return {(*words[:-1], w) for w in ("day", "date", "days", "dates")}


def _date_tokens(text: str) -> tuple[str, dict[int, str | None]]:
    """The text with every written date replaced by a numbered mark, and each mark's ISO day
    (None when the written date is no calendar day)."""
    found: dict[int, str | None] = {}

    def mark(kind: str):
        def put(m: re.Match[str]) -> str:
            try:
                if kind == "ymd":
                    day = date(int(m[1]), int(m[2]), int(m[3]))
                elif kind == "dmy":
                    day = date(int(m[3]), _MONTHS[m[2].casefold()], int(m[1]))
                else:
                    day = date(int(m[3]), _MONTHS[m[1].casefold()], int(m[2]))
                found[len(found)] = day.isoformat()
            except (ValueError, KeyError):
                found[len(found)] = None
            return f" \x00{len(found) - 1}\x00 "

        return put

    for pattern, kind in _DATES:
        text = pattern.sub(mark(kind), text)
    return text, found


def _pieces(question: str) -> list[Tok]:
    """Typed pieces of the question before release terms are linked; punctuation is kept."""
    text = question.replace("’", "'").replace("‘", "'").replace("–", " - ").replace("—", " - ")
    text = text.replace("−", "-")
    text = re.sub(r"\b(i\.e\.|e\.g\.)", lambda m: m[1].replace(".", ""), text, flags=re.I)
    text, dates = _date_tokens(text)
    out: list[Tok] = []
    for m in _PIECE.finditer(text):
        raw = m[0]
        a, b = m.span()
        if raw.startswith("\x00"):
            iso = dates[int(raw.strip("\x00"))]
            out.append(Tok(DATE if iso else BAD, raw, iso, a, b))
        elif raw[0].isdigit():
            if re.fullmatch(r"\d+|\d{1,3}(?:,\d{3})+", raw):
                value = int(raw.replace(",", ""))
                if out and out[-1].text == "-" and out[-1].end == a and (len(out) < 2 or out[-2].end < a - 1):
                    out.pop()
                    value = -value
                out.append(Tok(NUM, raw, value, a, b))
            elif re.fullmatch(r"\d[\d,]*", raw) and raw.endswith(","):
                # "2000," : a number followed by a comma.
                digits = raw.rstrip(",")
                if re.fullmatch(r"\d+|\d{1,3}(?:,\d{3})+", digits):
                    out.append(Tok(NUM, digits, int(digits.replace(",", "")), a, a + len(digits)))
                    out.append(Tok("p", ",", None, b - 1, b))
                else:
                    out.append(Tok(BAD, raw, None, a, b))
            else:
                out.append(Tok(BAD, raw, None, a, b))
        elif raw[0].isalpha():
            if raw.casefold().endswith("'s"):
                out.append(Tok(WORD, raw[:-2], None, a, b - 2))
                out.append(Tok(WORD, "'s", None, b - 2, b))
            else:
                out.append(Tok(WORD, raw, None, a, b))
        elif raw in ".?!;:,()-" or raw in (">=", "<=", "<", ">", "="):
            out.append(Tok("p", raw, None, a, b))
        else:
            out.append(Tok(BAD, raw, None, a, b))
    return out


def _link(pieces: list[Tok], terms: Terms) -> list[Tok]:
    """Release terms linked longest first. A one-word state, area or region needs its capital,
    except a state written directly before the item noun or a day field."""
    out: list[Tok] = []
    i = 0
    n = len(pieces)
    while i < n:
        hit = None
        if pieces[i].kind == WORD:
            for size in range(min(terms.longest, n - i), 0, -1):
                run = pieces[i : i + size]
                if any(p.kind != WORD for p in run):
                    continue
                form = tuple(p.text.casefold() for p in run)
                found = terms.table.get(form)
                if found is None:
                    continue
                kind, value = found
                if size == 1 and kind in (STATE, AREA, ZONE) and not run[0].text[0].isupper():
                    nxt = _next_form(pieces, i + 1, terms)
                    if not (kind == STATE and nxt in (ITEM, ROW, DAY)):
                        continue
                hit = (size, kind, value)
                break
        if hit is None:
            p = pieces[i]
            if p.kind == WORD:
                low = p.text.casefold()
                out.append(Tok(WORD, low, _NUMBER_WORDS.get(low), p.start, p.end))
            else:
                out.append(p)
            i += 1
            continue
        size, kind, value = hit
        text = " ".join(p.text.casefold() for p in pieces[i : i + size])
        out.append(Tok(kind, text, value, pieces[i].start, pieces[i + size - 1].end))
        i += size
    return out


def _next_form(pieces: list[Tok], i: int, terms: Terms) -> str | None:
    """The kind of the release term that starts at piece i, if any."""
    for size in range(min(terms.longest, len(pieces) - i), 0, -1):
        run = pieces[i : i + size]
        if any(p.kind != WORD for p in run):
            continue
        found = terms.table.get(tuple(p.text.casefold() for p in run))
        if found is not None:
            return found[0]
    return None


def _is(tok: Tok | None, *words: str) -> bool:
    return tok is not None and tok.kind in (WORD, "p") and tok.text in words
