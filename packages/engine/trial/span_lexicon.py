"""Source-linked lexical evidence for every span of one question. Audit only, never a decision.

The whole question is read once with the release linker. Every span gets one kind and the
release metadata or closed vocabulary that links it:

    value    a released state, place or parent region (the linker's own label)
    field    a released field noun (entity, item, place, day, quantity, amount, budget)
    number   a written integer, bound later by grounding with its comparator and unit
    cue      a closed operator cue (negation, alternative, peak, comparison, order, ...)
    neutral  closed vocabulary, or a harmless regular variant of it (synth_ground.known)
    mark     punctuation
    unknown  a run of words nothing above links

Linkage is "linked" or "unlinked", with a note for an unlinked span: an unread run, an
operation word, a calendar period or unclear time bound, or a released field the span path
does not read. An unknown run is kept whole, and the gap reader's listing of it is recorded as
`listed`, not as a verdict that it is a fact.

Successful linkage proves nothing about meaning, and an unlinked span is not an abstention:
which role each span plays, and whether a plan states it, is decided only by the shared reader
(span_reader) and the obligations of span_guard. This module never changes a route, a plan or a
verdict.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import span_gaps, stage_path
from trial.compose_mentions import _WEEKDAYS
from trial.relation_path import _ERRORS
from trial.stage_ground import DAY_WORDS, PUNCT
from trial.synth_ground import CUES, UNCLEAR_TIME, known

_VALUE = re.compile(r"@([sar])(0|[1-9][0-9]{0,4})")
_NUMBER = re.compile(r"[+-]?[0-9]+")
# Closed operation words: a calculation the program language does not state.
_OPERATIONS = frozenset(
    """
    average averages averaged mean median rate rates ratio ratios share shares percent percentage
    percentages proportion proportions variance deviation
    """.split()
)
# Fields the span path does not read.
_UNREAD_FIELDS = {"@note": "note", "@opened": "parent opening day", "@flag": "verified flag"}


@dataclass(frozen=True)
class Item:
    """One span of linked tokens with its kind, source and linkage."""

    start: int
    end: int
    words: str
    kind: str  # value, field, number, cue, neutral, mark or unknown
    source: str
    linkage: str  # linked or unlinked
    note: str = ""  # unread, operation, time or unsupported-field
    listed: bool = False  # the gap reader lists these words as a possible missing fact


@dataclass(frozen=True)
class Evidence:
    items: tuple[Item, ...]
    linkage: str  # linked when every span is linked, otherwise unlinked
    notes: tuple[str, ...]
    listed: tuple[str, ...]  # the gap reader's possible facts, exactly as it names them


def _fields(r: Release) -> dict[str, str]:
    e = r.detail if isinstance(r, RelatedRelease) else r
    out = {
        "@event": f"rows: one {e.item} each",
        "@entity": f"entity: {e.entity}",
        "@area": f"area: {e.fields[7]}",
        "@units": f"units: {e.fields[4]}",
        "@cents": f"cents: {e.fields[5]}",
    }
    if isinstance(r, RelatedRelease):
        out["@budget"] = f"budget: {r.parent_fields[2]} of each {e.entity}"
        out["@region"] = f"region: {r.parent_fields[3]}"
    for word in DAY_WORDS:
        out[word] = f"day: {e.fields[2]}"
    return out


def _value(token: str, r: Release) -> str | None:
    m = _VALUE.fullmatch(token)
    if m is None:
        return None
    e = r.detail if isinstance(r, RelatedRelease) else r
    kind, n = m[1], int(m[2])
    if kind == "s" and n < len(e.states):
        name, code = e.states[n]
        return f"released state {name} ({code})"
    if kind == "a" and n < len(e.permitted_areas):
        return f"released place {e.permitted_areas[n]}"
    if kind == "r" and isinstance(r, RelatedRelease) and n < len(r.permitted_zones):
        return f"released parent region {r.permitted_zones[n]}"
    return None


def _one(token: str, r: Release, fields: dict[str, str]) -> tuple[str, str, str, str] | None:
    """(kind, source, linkage, note) of one token, or None when nothing links it."""
    value = _value(token, r)
    if value is not None:
        return "value", value, "linked", ""
    if token in _UNREAD_FIELDS:
        return "field", f"released field {_UNREAD_FIELDS[token]}", "unlinked", "unsupported-field"
    if token in fields:
        return "field", "released field " + fields[token], "linked", ""
    if _NUMBER.fullmatch(token):
        return "number", "written integer", "linked", ""
    if token in PUNCT:
        return "mark", "clause mark", "linked", ""
    if token in _OPERATIONS:
        return "unknown", "operation word", "unlinked", "operation"
    if token in stage_path._PERIODS:
        return "cue", "calendar period", "unlinked", "time"
    if token in UNCLEAR_TIME:
        return "cue", "time bound without a stated strictness", "unlinked", "time"
    if token in _WEEKDAYS:
        return "value", "calendar weekday of the released day", "linked", ""
    if token in CUES:
        return "cue", "closed operator cue", "linked", ""
    if token.startswith("@"):
        return "field", "released field " + token, "linked", ""
    if known(token, r):
        return "neutral", "closed vocabulary or a regular variant of it", "linked", ""
    return None


def evidence(question: str, release: Release) -> Evidence:
    """The kind, source and linkage of every span of the question. Deterministic; no model."""
    r = _checked(release)
    try:
        tokens = stage_path._tokens(question, r)
    except _ERRORS:
        return Evidence((), "unlinked", ("unlinkable",), ())
    listed = span_gaps.missing(question, r)
    fields = _fields(r)
    items: list[Item] = []
    k = 0
    while k < len(tokens):
        found = _one(tokens[k], r, fields)
        if found is not None:
            kind, source, linkage, note = found
            items.append(Item(k, k + 1, tokens[k], kind, source, linkage, note))
            k += 1
            continue
        # An unknown run is kept whole, never dropped.
        j = k
        while j < len(tokens) and _one(tokens[j], r, fields) is None:
            j += 1
        words = " ".join(tokens[k:j])
        named = any(set(tokens[k:j]) & set(f.split()) for f in listed)
        items.append(Item(k, j, words, "unknown", "not in the release", "unlinked", "unread", named))
        k = j
    notes = tuple(sorted({x.note for x in items if x.linkage == "unlinked"}))
    return Evidence(tuple(items), "unlinked" if notes else "linked", notes, listed)


def summary(found: Evidence) -> dict:
    """The audit form: overall linkage, its notes, the listed runs, and each unlinked span."""
    return dict(
        linkage=found.linkage,
        notes=list(found.notes),
        listed=list(found.listed),
        spans=[
            dict(
                start=x.start,
                end=x.end,
                words=x.words,
                kind=x.kind,
                source=x.source,
                note=x.note,
                listed=x.listed,
            )
            for x in found.items
            if x.linkage == "unlinked"
        ],
        linked=sum(x.linkage == "linked" for x in found.items),
    )
