"""An opt-in logical selection, separated from policy and physical bindings."""

from __future__ import annotations

import json
from datetime import date
from typing import Annotated, Literal, Self

from pydantic import ConfigDict, Field, model_validator

from ontaix_engine.analytics.contracts import Contract
from ontaix_engine.native.chat_model import ChatModel

type Key = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,62}$")]
type Member = Annotated[str, Field(pattern=r"^[A-Z0-9][A-Z0-9_-]{0,63}$")]
type Identifier = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_ ]{0,95}$")]
type Identity = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")]


class Checked(Contract):
    # Revalidate existing instances too, including objects copied with updates.
    model_config = ConfigDict(revalidate_instances="always", allow_inf_nan=False)


def unique(items):
    values = list(items)
    if len(set(values)) != len(values):
        raise ValueError("Duplicate key")


class Filter(Checked):
    key: Key
    members: tuple[Member, ...] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def distinct(self) -> Self:
        unique(self.members)
        return self


class Period(Checked):
    key: Key
    start: str
    end: str

    @model_validator(mode="after")
    def dates(self) -> Self:
        for text in (self.start, self.end):
            value = date.fromisoformat(text)
            if value.isoformat() != text or value.year < 1901:
                raise ValueError("Expected an ISO day after 1900")
        if self.end < self.start:
            raise ValueError("Reversed dates")
        return self


class Selection(Checked):
    metric: Key
    group_by: tuple[Key, ...] = Field(default=(), max_length=4)
    filters: tuple[Filter, ...] = Field(default=(), max_length=8)
    period: Period | None = None
    top: int | None = Field(default=None, ge=1, le=500)

    @model_validator(mode="after")
    def shape(self) -> Self:
        unique(self.group_by)
        unique(f.key for f in self.filters)
        if self.top is not None and not self.group_by:
            raise ValueError("Ranking needs grouping keys")
        return self


class Attribute(Checked):
    key: Key
    column: Identifier
    kind: Literal["member", "date"] = "member"


class Measure(Checked):
    key: Key
    field: Identifier
    operation: Literal["sum", "count"]


class Binding(Checked):
    """Trusted, approved mappings. Data types and key equivalence require release verification."""

    tenant: Identity
    revision: Identity
    source: Key
    target: Key
    connection: Identity
    verified_filters: bool = False
    delegated_scope: bool = False
    table: Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_ .]{0,190}$")]
    dimensions: tuple[Attribute, ...] = Field(min_length=1, max_length=128)
    metrics: tuple[Measure, ...] = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def check_keys(self) -> Self:
        unique(item.key for item in (*self.dimensions, *self.metrics))
        unique(item.column.casefold() for item in self.dimensions)
        unique(item.field.casefold() for item in self.metrics)
        names = [self.table, *(a.column for a in self.dimensions), *(m.field for m in self.metrics)]
        if any(s.strip() != s or s.casefold() == "__value" for s in names):
            raise ValueError("Ambiguous identifier")
        return self


class Access(Checked):
    """Live capabilities from the data plane. Never accept these from the model."""

    tenant: Identity
    principal: Identity
    target: Key
    connection: Identity
    scope_mode: Literal["independent", "prescoped"]
    revision: Identity
    source: Key
    allowed_metrics: tuple[Key, ...] = Field(min_length=1, max_length=128)
    allowed_dimensions: tuple[Key, ...] = Field(max_length=128)
    scope: tuple[Filter, ...] = Field(min_length=1, max_length=8)
    delegated: bool
    read_only: bool

    @model_validator(mode="after")
    def distinct(self) -> Self:
        unique(self.allowed_dimensions)
        unique(self.allowed_metrics)
        unique(f.key for f in self.scope)
        return self


def authorize(binding: Binding, access: Access) -> None:
    if (binding.tenant, binding.revision, binding.source) != (
        access.tenant,
        access.revision,
        access.source,
    ) or not access.read_only:
        raise ValueError("No matching read grant")
    if (binding.target, binding.connection) != (access.target, access.connection):
        raise ValueError("Unapproved destination")
    fields = {f.key: f.kind for f in binding.dimensions}
    if not set(access.allowed_dimensions) <= fields.keys() or not set(access.allowed_metrics) <= {
        m.key for m in binding.metrics
    }:
        raise ValueError("Unbound grant")
    if any(fields.get(f.key) != "member" for f in access.scope):
        raise ValueError("Invalid row scope")


def checked(selection: Selection, binding: Binding, access: Access) -> tuple[Filter, ...]:
    authorize(binding, access)
    needed = set(selection.group_by) | {f.key for f in selection.filters}
    kinds = {d.key: d.kind for d in binding.dimensions}
    if selection.period:
        needed.add(selection.period.key)
        if kinds.get(selection.period.key) != "date":
            raise ValueError("Expected a date field")
    if selection.metric not in access.allowed_metrics or not needed <= set(access.allowed_dimensions):
        raise ValueError("Selection unavailable")
    if any(kinds.get(f.key) != "member" for f in selection.filters):
        raise ValueError("Expected member keys")
    restrictions = {f.key: f.members for f in access.scope}
    for item in selection.filters:
        if item.key in restrictions and not set(item.members) <= set(restrictions[item.key]):
            raise ValueError("Unavailable member")
        restrictions[item.key] = item.members
    return tuple(Filter(key=k, members=tuple(sorted(v))) for k, v in sorted(restrictions.items()))


def _draft_selection(question: str, binding: Binding, access: Access, model: ChatModel) -> Selection:
    """One optional proposal with no statement, policy, identity or execution ability."""
    binding, access = Binding.model_validate(binding), Access.model_validate(access)
    authorize(binding, access)
    if not isinstance(question, str) or not question.strip() or len(question) > 2000:
        raise ValueError("Expected a short question")
    catalog = dict(
        metrics=[m.key for m in binding.metrics if m.key in access.allowed_metrics],
        dimensions={d.key: d.kind for d in binding.dimensions if d.key in access.allowed_dimensions},
    )
    system = (
        "Select one approved metric. Never write SQL, DAX or a formula. "
        "Return a JSON object with metric, optional group_by array, filters array of objects "
        "with key and members (uppercase member values), optional period with key, start and end ISO days, "
        "and optional integer top for highest values with group keys ascending to break ties. "
        "Dates are inclusive. Use only explicit choices. If unavailable or ambiguous return {}."
    )
    result = model.complete_json(
        system, json.dumps(dict(catalog=catalog, question=question), ensure_ascii=True)
    )
    try:
        selection = Selection.model_validate_json(json.dumps(result, allow_nan=False))
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("Invalid or ambiguous selection") from exc
    checked(selection, binding, access)
    return selection
