"""Tokens and units of the evidence reader. Pure: no model, no data.

The evidence reader does not read sentence patterns. It reads what a question contains. This
module turns the question into typed tokens and cuts it into units:

- The tokens of `span_staged_terms` (release terms, numbers, written days), with more terms that
  come from the release or the calendar alone: the row identifier, a measure named by the words
  of its field ("dye cost" for dye_cost_cents), a weekday, and a calendar period (a month, a
  quarter or a year) as a window of days.
- A unit is a sentence, a bracketed remark or a comma clause. Each unit is later read either as
  a clarification or as main content (span_evidence_notes, span_evidence_items).

Nothing here names a business: every term comes from the release or from the calendar.
"""

from __future__ import annotations

import re
from calendar import monthrange
from dataclasses import dataclass, replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.span_staged_terms import (
    _MONTHS,
    _NO_UNIT,
    AREAN,
    BUDGET,
    CENTS,
    DATE,
    ENT,
    ITEM,
    NUM,
    ROW,
    STATE,
    UNITS,
    UNITW,
    WORD,
    Terms,
    Tok,
    tokens,
)

P = "p"
ROWID = "ROWID"
WDAY = "WDAY"
WINDOW = "WINDOW"

_FIELD_KIND = {"units": UNITS, "cents": CENTS, "budget": BUDGET}
_WEEKDAYS = {
    name: i + 1 for i, name in enumerate("monday tuesday wednesday thursday friday saturday sunday".split())
}
_QUARTERS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "1st": 1, "2nd": 2, "3rd": 3, "4th": 4}
_PERIOD_LEAD = frozenset("in during for of throughout within year".split())
# A year written as an adjective of the rows or of a total: "its 2025 treatments", "whose 2025
# total".
_YEAR_OF = frozenset("its their whose the".split())
_YEAR_NOUNS = frozenset("total totals sum net".split())
_MONTH = "(?:" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\.?"
_ORD = r"(?:st|nd|rd|th)?"
_JOIN = r"(?:to|through|until|till|and|-|–|—)"
# A range of days that writes its year once: the year is repeated on the first day.
_SHARED = (
    (
        re.compile(
            rf"\b(\d{{1,2}}{_ORD}\s+{_MONTH})(\s+{_JOIN}\s+\d{{1,2}}{_ORD}\s+{_MONTH},?\s+(\d{{4}}))\b", re.I
        ),
        1,
    ),
    (
        re.compile(
            rf"\b({_MONTH}\s+\d{{1,2}}{_ORD})(\s+{_JOIN}\s+{_MONTH}\s+\d{{1,2}}{_ORD},?\s+(\d{{4}}))\b", re.I
        ),
        1,
    ),
    (re.compile(rf"\b(\d{{1,2}}{_ORD})(\s+{_JOIN}\s+\d{{1,2}}{_ORD}\s+({_MONTH})\s+(\d{{4}}))\b", re.I), 2),
)


@dataclass(frozen=True)
class Unit:
    """A run of tokens read as one piece: a sentence, a bracketed remark or a comma clause."""

    tokens: tuple[Tok, ...]
    sentence: int
    asks: bool  # the sentence ends with a question mark
    whole: bool  # a whole sentence or a whole bracketed remark


def singular(word: str) -> str:
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def lex(question: str, r: Release) -> list[Tok]:
    """Every token of the question, punctuation included. ValueError when out of bounds."""
    text = question
    if isinstance(text, str):
        for pattern, mode in _SHARED:
            if mode == 1:
                text = pattern.sub(lambda m: f"{m[1]} {m[3]}{m[2]}", text)
            else:
                text = pattern.sub(lambda m: f"{m[1]} {m[3]} {m[4]}{m[2]}", text)
        text = _plain(text, r)
    terms = Terms(r)
    return _calendar(_measures(_identifiers(_states(tokens(text, r), terms), terms), terms))


def _plain(text: str, r: Release) -> str:
    """The text without quotation marks, and with a term of the release written with hyphens
    ("recheck-needed") written with spaces, at the same length."""
    text = re.sub('["\u201c\u201d]', " ", text)
    event = r.detail if isinstance(r, RelatedRelease) else r
    names = [event.item, event.entity, event.flag, *(name for name, _ in event.states), *event.areas]
    for name in names:
        words = name.split()
        if len(words) > 1:
            pattern = r"(?<![\w-])" + "-".join(re.escape(w) for w in words) + r"(?![\w-])"
            text = re.sub(pattern, lambda m: m[0].replace("-", " "), text, flags=re.IGNORECASE)
    return text


def _states(toks: list[Tok], terms: Terms) -> list[Tok]:
    """A one-word state written without its capital directly before "one" or "ones", which
    stand for the row noun: "cancelled ones"."""
    out: list[Tok] = []
    for i, t in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        found = terms.table.get((t.text,)) if t.kind == WORD else None
        if found is not None and found[0] == STATE and nxt is not None and nxt.kind == WORD:
            if nxt.text in ("one", "ones"):
                out.append(Tok(STATE, t.text, found[1], t.start, t.end))
                continue
        out.append(t)
    return out


def _identifiers(toks: list[Tok], terms: Terms) -> list[Tok]:
    """The row identifier: its field name, or the item noun followed by "id"."""
    name = terms.event.fields[0].casefold()
    out: list[Tok] = []
    for t in toks:
        prev = out[-1] if out else None
        if t.kind == WORD and t.text in (name, name + "s"):
            out.append(replace(t, kind=ROWID))
        elif t.kind == WORD and t.text in ("id", "ids", "identifier", "identifiers") and prev is not None:
            if prev.kind in (ITEM, ROW):
                out[-1] = Tok(ROWID, prev.text + " " + t.text, None, prev.start, t.end)
            elif prev.kind == ENT:
                out[-1] = replace(prev, end=t.end)
            else:
                out.append(t)
        else:
            out.append(t)
    return out


def measure_words(terms: Terms) -> dict[str, tuple[set[str], set[str]]]:
    """Per measure: the words of its field name, and those of them no other term of the release
    uses (a run of field words names the measure only when it holds one of these)."""
    e = terms.event
    taken: set[str] = set()
    for phrase in (e.entity, e.item, e.flag, e.fields[3], e.fields[7], e.fields[2]):
        taken |= set(phrase.casefold().replace("_", " ").split())
    out: dict[str, tuple[set[str], set[str]]] = {}
    for name, words in terms.measure_words.items():
        others = set().union(*(w for n, w in terms.measure_words.items() if n != name))
        distinct = {w for w in words if w not in others and w not in taken and w not in _NO_UNIT}
        distinct -= {"cents", "cent"}
        # The verb of a field word names the field too: "invoiced" beside "invoice cents".
        verbs = {w + ("d" if w.endswith("e") else "ed") for w in distinct if len(w) >= 5}
        out[name] = (set(words) | verbs, distinct | verbs)
    return out


def _measures(toks: list[Tok], terms: Terms) -> list[Tok]:
    """A run of words of one measure field becomes that field; "of fabric" after its unit joins it."""
    table = measure_words(terms)
    out: list[Tok] = []
    i = 0
    while i < len(toks):
        t = toks[i]
        hit = None
        if t.kind == WORD:
            for name, (words, distinct) in table.items():
                j = i
                while j < len(toks) and toks[j].kind == WORD and singular(toks[j].text) in words:
                    j += 1
                if j > i and any(singular(x.text) in distinct for x in toks[i:j]):
                    hit = (name, j)
                    break
        if hit is not None:
            name, j = hit
            text = " ".join(x.text for x in toks[i:j])
            out.append(Tok(_FIELD_KIND[name], text, None, t.start, toks[j - 1].end))
            i = j
            continue
        prev = out[-1] if out else None
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if (
            t.kind == WORD
            and t.text == "of"
            and prev is not None
            and (prev.kind == UNITS or (prev.kind == UNITW and prev.value == "units"))
            and nxt is not None
            and nxt.kind == WORD
            and singular(nxt.text) in table["units"][0]
        ):
            out[-1] = replace(prev, end=nxt.end)
            i += 2
            continue
        out.append(t)
        i += 1
    return out


def _period(first: tuple[int, int], last: tuple[int, int], year: int) -> tuple[str, str] | None:
    try:
        a = f"{year:04d}-{first[0]:02d}-{first[1]:02d}"
        b = f"{year:04d}-{last[0]:02d}-{monthrange(year, last[0])[1]:02d}"
    except ValueError:
        return None
    return a, b


def _year(tok: Tok | None) -> int | None:
    if tok is None or tok.kind != NUM or not isinstance(tok.value, int):
        return None
    return tok.value if 1900 <= tok.value <= 2100 and len(tok.text) == 4 else None


def _calendar(toks: list[Tok]) -> list[Tok]:
    """Weekdays, and calendar periods as windows of days: "January 2024", "the first quarter of
    2024", "Q1 2024", "in 2024"."""
    out: list[Tok] = []
    i = 0
    n = len(toks)

    def at(k: int) -> Tok | None:
        return toks[k] if k < n else None

    while i < n:
        t = toks[i]
        if t.kind != WORD:
            out.append(t)
            i += 1
            continue
        low = t.text
        stem = low[:-1] if low.endswith("s") else low
        if stem in _WEEKDAYS:
            out.append(Tok(WDAY, low, frozenset({_WEEKDAYS[stem]}), t.start, t.end))
            i += 1
            continue
        if stem == "weekend":
            out.append(Tok(WDAY, low, frozenset({6, 7}), t.start, t.end))
            i += 1
            continue
        if low in _MONTHS:
            k = i + 2 if (nxt := at(i + 1)) is not None and nxt.kind == WORD and nxt.text == "of" else i + 1
            year = _year(at(k))
            if year is not None:
                month = _MONTHS[low]
                window = _period((month, 1), (month, 1), year)
                out.append(Tok(WINDOW, low, window, t.start, toks[k].end))
                i = k + 1
                continue
        quarter = None
        size = 0
        if low in _QUARTERS and (nxt := at(i + 1)) is not None and nxt.text == "quarter":
            quarter, size = _QUARTERS[low], 2
        elif re.fullmatch(r"q[1-4]", low):
            quarter, size = int(low[1]), 1
        if quarter is not None:
            k = i + size
            if (nxt := at(k)) is not None and nxt.kind == WORD and nxt.text == "of":
                k += 1
            year = _year(at(k))
            if year is not None:
                window = _period((3 * quarter - 2, 1), (3 * quarter, 1), year)
                out.append(Tok(WINDOW, "quarter", window, t.start, toks[k].end))
                i = k + 1
                continue
        if low in _YEAR_OF and (year := _year(at(i + 1))) is not None and (after := at(i + 2)) is not None:
            if after.kind in (ITEM, ROW) or (after.kind == WORD and after.text in _YEAR_NOUNS):
                out.append(t)
                out.append(
                    Tok(WINDOW, "year-of", _period((1, 1), (12, 1), year), toks[i + 1].start, toks[i + 1].end)
                )
                i += 2
                continue
        if low in _PERIOD_LEAD and (year := _year(at(i + 1))) is not None:
            after = at(i + 2)
            if after is None or after.kind not in (UNITW, UNITS, CENTS, BUDGET, ITEM, ROW, ENT, AREAN):
                if low != "year":
                    out.append(t)
                out.append(
                    Tok(WINDOW, "year", _period((1, 1), (12, 1), year), toks[i + 1].start, toks[i + 1].end)
                )
                i += 2
                continue
        out.append(t)
        i += 1
    return out


def units(toks: list[Tok]) -> list[Unit]:
    """The units of a question, in order. A sentence is one whole unit when it holds neither a
    bracket nor a comma; otherwise the whole sentence comes first and its pieces follow, so the
    reader can take the whole or the pieces."""
    out: list[Unit] = []
    sentences: list[tuple[list[Tok], bool]] = [([], False)]
    for t in toks:
        if t.kind == P and t.text in ".?!;":
            sentences[-1] = (sentences[-1][0], t.text == "?")
            sentences.append(([], False))
        else:
            sentences[-1][0].append(t)
    number = 0
    for body, asks in sentences:
        if not any(t.kind != P for t in body):
            continue
        out.append(Unit(tuple(body), number, asks, True))
        number += 1
    return out


def pieces(unit: Unit) -> list[Unit]:
    """A sentence cut at its brackets: the host without them, then each bracketed remark."""
    host: list[Tok] = []
    remarks: list[list[Tok]] = []
    depth = 0
    for t in unit.tokens:
        if t.kind == P and t.text == "(":
            depth += 1
            if depth == 1:
                remarks.append([])
                host.append(t)
                continue
        elif t.kind == P and t.text == ")":
            depth = max(0, depth - 1)
            if depth == 0:
                continue
        if depth:
            remarks[-1].append(t)
        else:
            host.append(t)
    out = [Unit(tuple(host), unit.sentence, unit.asks, True)]
    out += [Unit(tuple(x), unit.sentence, False, True) for x in remarks if x]
    return out


def clauses(unit: Unit) -> list[Unit]:
    """A unit cut at its commas, colons and dashes. A comma inside a list of values, numbers or
    days is no cut."""
    runs: list[list[Tok]] = [[]]
    toks = unit.tokens
    for i, t in enumerate(toks):
        if t.kind == P and t.text in ",:-(":
            prev = toks[i - 1] if i else None
            nxt = next((x for x in toks[i + 1 :] if not (x.kind == WORD and x.text in ("and", "or"))), None)
            listed = (
                t.text == ","
                and prev is not None
                and nxt is not None
                and prev.kind == nxt.kind
                and prev.kind not in (WORD, P, NUM, DATE)
            )
            if listed:
                runs[-1].append(t)
            else:
                runs.append([])
        else:
            runs[-1].append(t)
    return [Unit(tuple(x), unit.sentence, unit.asks, False) for x in runs if x]
