"""An opt-in controlled English subset for exact confirmation of business selections."""

from __future__ import annotations

import re
from typing import Self

from pydantic import Field, model_validator

from ontaix_engine.analytics.business_query import (
    Access,
    Binding,
    Checked,
    Filter,
    Identity,
    Key,
    Member,
    Period,
    Selection,
    authorize,
    checked,
    unique,
)

_BOUNDARIES = {"by", "where", "from", "top"}


class Wording(Checked):
    """Approved business labels and member keys for a particular release. No physical identifiers."""

    tenant: Identity
    source: Key
    revision: Identity
    metrics: tuple[tuple[Key, str], ...] = Field(min_length=1, max_length=128)
    dimensions: tuple[tuple[Key, str], ...] = Field(max_length=128)
    members: tuple[tuple[Key, tuple[Member, ...]], ...] = Field(max_length=128)

    @model_validator(mode="after")
    def unambiguous(self) -> Self:
        pairs = self.metrics + self.dimensions
        unique(k for k, _ in pairs)
        unique(text.lower() for _, text in pairs)
        for _, text in pairs:
            if len(text) > 120 or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9]*( [a-zA-Z0-9]+)*", text):
                raise ValueError("Expected plain business names")
            if set(text.lower().split()) & (_BOUNDARIES | {"show", "and", "is", "or", "to"}):
                raise ValueError("Ambiguous label")
        unique(k for k, _ in self.members)
        for k, codes in self.members:
            if k not in dict(self.dimensions) or not 1 <= len(codes) <= 1024:
                raise ValueError("Unbound members")
            unique(codes)
            if any(c.lower() in _BOUNDARIES | {"is", "and", "or"} for c in codes):
                raise ValueError("Ambiguous member")
        return self


def _lookup(words: list[str], names: dict[str, str]) -> str:
    name = " ".join(words).lower()
    if name not in names:
        raise ValueError("Unknown or ambiguous label")
    return names[name]


def _split(words: list[str], delimiter: str) -> list[list[str]]:
    groups: list[list[str]] = [[]]
    for token in words:
        if token.lower() == delimiter:
            groups.append([])
        else:
            groups[-1].append(token)
    if not all(groups):
        raise ValueError("Incomplete clause")
    return groups


def _sections(question: str):
    if (
        not isinstance(question, str)
        or not question.strip()
        or len(question) > 2000
        or not question.isascii()
    ):
        raise ValueError("Expected a bounded explicit English request")
    words = re.sub(r"[?.]$", "", question.strip()).split()
    if words and words[0].lower() == "show":
        words = words[1:]
    result: dict[str, list[str]] = {"metric": []}
    current = "metric"
    order = ("metric", "by", "where", "from", "top")
    for word in words:
        token = word.lower()
        if token in _BOUNDARIES:
            if order.index(token) <= order.index(current):
                raise ValueError("Repeated or out-of-order clause")
            current = token
            result[current] = []
        else:
            result[current].append(word)
    if not all(result.values()):
        raise ValueError("Incomplete request")
    return result


def resolve(question: str, binding: Binding, access: Access, wording: Wording) -> Selection:
    """Consume the whole request. Unrecognized or missing words require clarification."""
    b, a, w = Binding.model_validate(binding), Access.model_validate(access), Wording.model_validate(wording)
    authorize(b, a)
    if (b.tenant, b.source, b.revision) != (w.tenant, w.source, w.revision):
        raise ValueError("Wording is not approved for this release")
    fields = {d.key: d.kind for d in b.dimensions}
    if not {k for k, _ in w.metrics} <= {m.key for m in b.metrics} or not {k for k, _ in w.dimensions} <= set(
        fields
    ):
        raise ValueError("Unbound vocabulary")
    if any(fields[k] != "member" for k, _ in w.members):
        raise ValueError("Invalid member key")
    metrics = {name.lower(): k for k, name in w.metrics if k in a.allowed_metrics}
    attrs = {name.lower(): k for k, name in w.dimensions if k in a.allowed_dimensions}
    sections = _sections(question)
    metric = _lookup(sections["metric"], metrics)
    groups = ()
    if "by" in sections:
        groups = tuple(_lookup(words, attrs) for words in _split(sections["by"], "and"))
    filters = []
    if "where" in sections:
        allowed = {key: set(codes) for key, codes in w.members}
        for restriction in a.scope:
            if restriction.key in allowed:
                allowed[restriction.key].intersection_update(restriction.members)
        for clause in _split(sections["where"], "and"):
            parts = _split(clause, "is")
            if len(parts) != 2:
                raise ValueError("Expected a membership condition")
            key = _lookup(parts[0], attrs)
            values = tuple(" ".join(part) for part in _split(parts[1], "or"))
            if key not in allowed or not set(values) <= allowed[key]:
                raise ValueError("Unavailable member")
            filters.append(Filter(key=key, members=values))
    period = None
    if "from" in sections:
        dates = [key for key, kind in fields.items() if kind == "date"]
        values = sections["from"]
        if len(dates) != 1 or dates[0] not in attrs.values() or len(values) != 3 or values[1].lower() != "to":
            raise ValueError("Expected an unambiguous date range")
        period = Period(key=dates[0], start=values[0], end=values[-1])
    top = None
    if "top" in sections:
        limit = sections["top"]
        if len(limit) != 1 or not re.fullmatch(r"[1-9][0-9]{0,2}", limit[0]):
            raise ValueError("Invalid top count")
        top = int(limit[0])
    selection = Selection(metric=metric, group_by=groups, filters=tuple(filters), period=period, top=top)
    checked(selection, b, a)
    return selection


def confirm(
    question: str, proposal: Selection, binding: Binding, access: Access, wording: Wording
) -> Selection:
    """Do not add or remove a filter, rank or grouping to make a draft fit."""
    actual = Selection.model_validate(proposal)
    expected = resolve(question, binding, access, wording)

    def canonical(s: Selection):
        return (s.metric, s.group_by, {f.key: frozenset(f.members) for f in s.filters}, s.period, s.top)

    if canonical(actual) != canonical(expected):
        raise ValueError("Proposal differs from the explicit request")
    return expected


def phrase(selection: Selection, binding: Binding, access: Access, wording: Wording) -> str:
    """Render only requested choices for review. Never copy implicit policy into the request."""
    s = Selection.model_validate(selection)
    b, a, w = Binding.model_validate(binding), Access.model_validate(access), Wording.model_validate(wording)
    checked(s, b, a)
    labels = dict(w.dimensions)
    try:
        text = dict(w.metrics)[s.metric]
        if s.group_by:
            text += " by " + " and ".join(labels[key] for key in s.group_by)
        if s.filters:
            text += " where " + " and ".join(
                labels[f.key] + " is " + " or ".join(f.members) for f in s.filters
            )
    except KeyError:
        raise ValueError("Missing approved wording") from None
    if s.period:
        text += f" from {s.period.start} to {s.period.end}"
    if s.top is not None:
        text += f" top {s.top}"
    confirm(text, s, b, a, w)
    return text
