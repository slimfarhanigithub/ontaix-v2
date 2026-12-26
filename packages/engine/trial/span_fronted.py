"""Question frames, detached population clauses and total phrases, restated in the forms the span
path reads.

Each rule is closed, reads only the checked release's own labels and closed grammar words, and
records its source range. What it does not prove is left as written.

- "question-frame": a fronted or existential frame of an entity count is the plain count.

      On how many weather stations did a Drift check happen more than once on a single day?
      ->  How many weather stations recorded a Drift check more than once on a single day?
      At how many weather stations were there two Leak checks ...  ->  ... recorded two Leak checks ...
      At how many weather stations was a Leak check recorded ...   ->  ... recorded a Leak check ...

  The frame is a preposition (on, at, in, for, across, among), "how many", the release's
  entity, then do-support with an occurrence verb after its event phrase ("did a Drift check
  happen / occur / take place"), "was / were there", or a passive of "record" or of a verb of
  occurrence after its event phrase. The event phrase is an article ("the" and "any" are its
  generic "a"), a comparator with a number, or "multiple", before one linked event phrase. Any
  other frame (a negation, two events, an unknown word) is left as written.
- "detached-population": a clause that restricts the entities, written apart from the head with
  "counting only", "considering only", "only counting", "including only", "looking only at",
  "only for", "only among", "limited to" or "restricted to", then the release's entity and a
  qualifier opener ("that", "which", "who", "whose", "with", "having", "where"), is the
  population clause "for <entities> that ...", trailing (after a comma) or leading.
- "total-phrase": "total of <the amount or quantity>" is "total <label>", "net total" is a total
  of the signed amount (a sign restatement of it), and "total number of <quantity noun>" is the
  total of a quantity field whose label is "<noun> count".
"""

from __future__ import annotations

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.semantic_terms import _name
from trial.span_normal import (
    _AFTER,
    OCCURRENCE_PAST,
    Edit,
    _ahead,
    _bare,
    _linked,
    _number,
    _Word,
    measure_run,
)

_FRAME_PREP = frozenset({"on", "at", "in", "for", "across", "among"})
_DO = frozenset({"did", "does", "do"})
_BE = frozenset({"was", "were", "is", "are"})
_HAPPEN = frozenset({"happen", "occur"})
_PASSIVE = OCCURRENCE_PAST | frozenset({"recorded", "logged", "run"})
_GENERIC = frozenset({"the", "any"})
_ARTICLE = frozenset({"a", "an"})
_MAX_PHRASE = 8
_DETACHED_LEADS: tuple[tuple[str, ...], ...] = (
    ("counting", "only"),
    ("considering", "only"),
    ("only", "counting"),
    ("only", "considering"),
    ("including", "only"),
    ("looking", "only", "at"),
    ("only", "for"),
    ("only", "among"),
    ("limited", "to"),
    ("restricted", "to"),
)
_OPENERS = frozenset({"that", "which", "who", "whose", "with", "having", "where"})
_QUANTITY_HEADS = frozenset({"count", "number", "quantity"})
_ARTICLES = frozenset({"the", "a", "an"})


def frames(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """The fronted or existential frame of an entity count, restated as the plain count."""
    if len(ws) < 6 or lows[0] not in _FRAME_PREP or lows[1:3] != ("how", "many"):
        return []
    unit = _entity(question, ws, 3, r)
    if unit is None:
        return []
    j = 3 + unit
    if j + 1 >= len(ws):
        return []
    aux = lows[j]
    head = "How many " + question[ws[3].start : ws[j - 1].end] + " recorded"
    why = (
        "a fronted or existential frame of an entity count asks how many of the entities recorded "
        "the event phrase it names"
    )
    if aux in _BE and lows[j + 1] == "there":
        end = j + 2
        if end >= len(ws) or not _condition_starts(question, ws, lows, end, r):
            return []
        return [_edit(question, ws, 0, end, head, "existential")]
    if aux in _DO:
        verbs = (_HAPPEN, (("take", "place"),))
    elif aux in _BE:
        verbs = (_PASSIVE, (("carried", "out"),))
    else:
        return []
    found = _verb(lows, j + 1, verbs[0], verbs[1])
    if found is None:
        return []
    v, v_end = found
    lead = _phrase(question, ws, lows, j + 1, v, r)
    if lead is None:
        return []
    edits = [
        Edit(ws[0].start, ws[j].end, question[ws[0].start : ws[j].end], head, "question-frame", aux, why)
    ]
    if lead == "generic":
        edits.append(
            Edit(
                ws[j + 1].start,
                ws[j + 1].end,
                ws[j + 1].text,
                "a",
                "question-frame",
                "generic article",
                "in a question over every entity, the event phrase names any one such event",
            )
        )
    start, stop = ws[v - 1].end, ws[v_end - 1].end
    edits.append(
        Edit(
            start,
            stop,
            question[start:stop],
            "",
            "question-frame",
            "occurrence verb",
            "the verb only states that the event took place; the frame's connector records it",
        )
    )
    return edits


def _edit(question: str, ws: list[_Word], a: int, b: int, text: str, binding: str) -> Edit:
    return Edit(
        ws[a].start,
        ws[b - 1].end,
        question[ws[a].start : ws[b - 1].end],
        text,
        "question-frame",
        binding,
        "an existential frame of an entity count asks how many of the entities recorded what it names",
    )


def _entity(question: str, ws: list[_Word], j: int, r: Release) -> int | None:
    """The number of words of the release's entity noun starting at word j, or None."""
    for m in (3, 2, 1):
        if j + m > len(ws) or not all(w.text.isalpha() for w in ws[j : j + m]):
            continue
        if _linked(question[ws[j].start : ws[j + m - 1].end], r) == ["@entity"]:
            return m
    return None


def _verb(
    lows: tuple[str, ...], start: int, single: frozenset[str], pairs: tuple[tuple[str, str], ...]
) -> tuple[int, int] | None:
    """(index, index past it) of the first verb of the frame after its event phrase."""
    for v in range(start + 1, min(len(lows), start + 1 + _MAX_PHRASE)):
        if lows[v] in single:
            return v, v + 1
        if any(lows[v : v + 2] == p for p in pairs):
            return v, v + 2
    return None


def _phrase(question: str, ws: list[_Word], lows: tuple[str, ...], a: int, b: int, r: Release) -> str | None:
    """How the event phrase of words a..b is led ("article", "generic", "bound"), or None when it
    is not one linked event phrase."""
    if not all(w.text.isalnum() for w in ws[a:b]):
        return None
    lead = None
    k = a
    if lows[k] in _ARTICLE:
        lead, k = "article", k + 1
    elif lows[k] in _GENERIC:
        lead, k = "generic", k + 1
    elif lows[k] == "multiple":
        lead, k = "bound", k + 1
    elif _ahead(lows, k) is not None or _number(lows[k]) is not None:
        ahead = _ahead(lows, k)
        if ahead is not None:
            k = ahead[1]
        n = _number(lows[k]) if k < b else None
        if n is None:
            return None
        k += 1
        if ahead is None:
            after = next((op for words, op in _AFTER if lows[k : k + len(words)] == words), None)
            if after is None:
                return None  # a bare number: exact or at least is not written
            k += 2
        lead = "bound"
    else:
        lead = "plain"
    if k >= b:
        return None
    tokens = _linked(question[ws[k].start : ws[b - 1].end], r)
    if tokens is None or not _bare(tokens):
        return None
    statuses = [t for t in tokens if t.startswith("@s")]
    if tokens.count("@event") != 1 and not ("@event" not in tokens and len(statuses) == 1):
        return None
    return lead


def _condition_starts(question: str, ws: list[_Word], lows: tuple[str, ...], k: int, r: Release) -> bool:
    """Whether an event phrase with its quantity starts at word k after "there"."""
    if lows[k] in _ARTICLE or lows[k] in ("no", "any", "multiple") or _number(lows[k]) is not None:
        return True
    if _ahead(lows, k) is not None:
        return True
    first = _linked(ws[k].text, r) or []
    return bool(first) and first[0].startswith(("@event", "@s"))


def detached(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """A detached clause restricting the entities, restated as the population clause "for ..."."""
    edits: list[Edit] = []
    for k in range(len(ws)):
        lead = next((p for p in _DETACHED_LEADS if lows[k : k + len(p)] == p), None)
        if lead is None:
            continue
        j = k + len(lead)
        if lows[j : j + 1] in (("the",), ("those",)):
            j += 1
        unit = _entity(question, ws, j, r)
        if unit is None or j + unit >= len(ws) or lows[j + unit] not in _OPENERS:
            continue
        why = (
            "a detached clause that keeps only the entities meeting a qualifier restricts the "
            "population exactly as a population clause does"
        )
        if k == 0:
            start, text = ws[0].start, "For"
        elif lows[k - 1] in (",", ";"):
            start, text = ws[k].start, "for"
        elif lows[k - 1].isalnum():
            start, text = ws[k - 1].end, ", for"
        else:
            continue
        stop = ws[j - 1].end
        edits.append(
            Edit(start, stop, question[start:stop], text, "detached-population", " ".join(lead), why)
        )
    return edits


def totals(question: str, ws: list[_Word], lows: tuple[str, ...], r: Release) -> list[Edit]:
    """Total phrases of a released measure: "total of the adjustments", "net total of
    adjustments", "total number of readings" for a quantity labelled "reading count"."""
    e = r.detail if isinstance(r, RelatedRelease) else r
    label = _name(e.fields[4]).split()
    plural = None
    if len(label) >= 2 and label[-1] in _QUANTITY_HEADS:
        noun = label[:-1]
        plural = (*noun[:-1], noun[-1] + "s")
    edits: list[Edit] = []
    for k in range(len(ws)):
        net = lows[k] == "net" and lows[k + 1 : k + 2] in (("total",), ("sum",))
        j = k + 1 if net else k
        if lows[j : j + 1] not in (("total",), ("sum",)):
            continue
        m = j + 1
        if (
            plural is not None
            and lows[m : m + 2] == ("number", "of")
            and lows[m + 2 : m + 2 + len(plural)] == plural
        ):
            if net:
                continue  # a net total of an unsigned quantity is not one of these phrases
            end = m + 2 + len(plural)
            text = "total " + " ".join(label)
            binding = "total @units"
        elif lows[m : m + 1] == ("of",):
            m += 1
            if m < len(ws) and lows[m] in _ARTICLES:
                m += 1
            found = measure_run(question, ws, m, r)
            if found is None or (net and found[1] != "@cents"):
                continue
            end = m + found[0]
            text = "total " + question[ws[m].start : ws[end - 1].end]
            binding = "total " + found[1]
        elif net:
            found = measure_run(question, ws, m, r)
            if found is None or found[1] != "@cents":
                continue
            end = j + 1
            text = "total"
            binding = "total @cents"
        else:
            continue
        edits.append(
            Edit(
                ws[k].start,
                ws[end - 1].end,
                question[ws[k].start : ws[end - 1].end],
                text,
                "total-phrase",
                binding,
                "a total of a released measure written as a phrase is that total; a net total of the "
                "signed amount is its signed total",
            )
        )
    return edits
