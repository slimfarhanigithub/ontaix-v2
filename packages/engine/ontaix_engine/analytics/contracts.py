"""Opt-in selection contract. Release objects come from trusted authorization code."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Literal

import sqlglot
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlglot import exp
from sqlglot.errors import SqlglotError


@lru_cache(maxsize=256)
def _check_identifiers(table: str, fields: tuple[str, ...]) -> None:
    # A lexically valid bare word may resolve to a session expression in Trino.
    if any(
        n.startswith("current_")
        or n in {"if", "all", "localtime", "localtimestamp", "session_user", "system_user"}
        for n in fields
    ):
        raise ValueError("Reserved expression in release")
    try:
        stmt = sqlglot.parse_one("SELECT " + ", ".join(fields) + " FROM " + table, read="trino")
    except SqlglotError as exc:
        raise ValueError("Unsupported binding") from exc
    if not isinstance(stmt, exp.Select) or len(stmt.expressions) != len(fields):
        raise ValueError("Unsupported binding")
    for col, name in zip(stmt.expressions, fields, strict=True):
        if not isinstance(col, exp.Column) or col.name != name or col.table:
            raise ValueError("Expected an unqualified column binding")
    source = stmt.find(exp.Table)
    if source is None or [source.catalog, source.db, source.name] != table.split("."):
        raise ValueError("Expected an exact release table binding")


class Contract(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")


class EventRelease(Contract):
    table: str
    revision: str = Field(min_length=1)
    scope: str = Field(min_length=1)
    item: str
    entity: str
    fields: tuple[str, ...]
    states: tuple[tuple[str, str], ...]
    areas: tuple[str, ...]
    permitted_areas: tuple[str, ...]
    flag: str
    definition: Literal["absent", "blank", "marker", "line"]

    @model_validator(mode="after")
    def check_release(self):
        if not self.revision.strip() or not self.scope.strip():
            raise ValueError("Missing approval scope or revision")
        names = self.table.split(".")
        if (
            len(names) != 3
            or len(set(self.fields)) != len(self.fields)
            or len(self.fields) != 9
            or any(not re.fullmatch("[a-z][a-z0-9_]{0,62}", n) for n in (*names, *self.fields))
        ):
            raise ValueError("Invalid binding")
        _check_identifiers(self.table, self.fields)
        codes = {v for _, v in self.states}
        if (
            len(codes) != len(self.states)
            or not codes
            or any(not re.fullmatch("[A-Z]", v) for v in codes)
            or len(set(self.areas)) != len(self.areas)
            or not self.permitted_areas
            or not set(self.permitted_areas) <= set(self.areas)
            or any(not a or a == "all" for a in self.areas)
        ):
            raise ValueError("Invalid scope or state")
        return self

    def glossary(self) -> str:
        i, k, d, s, u, c, n, a, f = self.fields
        meanings = {
            "absent": "NULL",
            "blank": "NULL or empty or solely ASCII spaces and tabs",
            "marker": "exactly HOLD as entire value",
            "line": "a full LF-delimited line exactly HOLD",
        }
        return (
            f"Each row is one {self.item}, uniquely identified by {i}. {k} groups rows by {self.entity}. "
            f"First/last days use observed {d}. {s} is status. {u} is quantity "
            f"and {c} is total cents per row. "
            f"{a} is per row. Areas: {', '.join(self.permitted_areas)}. "
            f"Boolean {f} is the verified condition '{self.flag}' ({n} is {meanings[self.definition]}). "
            "Other than the note, values are non-null. Area filters precede selection. Empty sums are zero."
        )


class Selection(Contract):
    mode: Literal["rows", "first", "last", "first_day", "last_day", "groups", "rate"]
    measure: Literal["events", "entities", "units", "cents"]
    condition: str = "any"
    area: str = "all"
    filter_first: bool = False
    qualify: Literal["none", "twice", "once", "all", "two_days", "both", "same_day"] = "none"
    other: str | None = None
    min_units: int | None = Field(default=None, ge=0, le=2147483647)
    below_cents: int | None = Field(default=None, ge=0, le=2147483647)
    scale: int | None = Field(default=None, ge=1, le=1000000)

    @model_validator(mode="after")
    def check_combination(self):
        group = self.mode == "groups"
        if group != (self.qualify != "none") or (self.other is not None) != (
            self.qualify in {"both", "same_day"}
        ):
            raise ValueError("Group criteria required only for group selection")
        if self.filter_first and self.mode not in {"first", "last"}:
            raise ValueError("Filter order applies to selecting one event")
        if self.mode != "rows" and (self.min_units is not None or self.below_cents is not None):
            raise ValueError("Unsupported threshold placement")
        if self.mode == "rate":
            if self.measure not in {"events", "entities"} or self.scale is None or self.condition == "any":
                raise ValueError("Specify a rate and denominator")
        elif self.scale is not None:
            raise ValueError("No rate requested")
        return self

    def authorize(self, release: EventRelease) -> None:
        if self.area != "all" and self.area not in release.permitted_areas:
            raise ValueError("Unknown area")
        codes = {v for _, v in release.states}
        if self.condition not in codes | {"any", "flag", "unflagged"}:
            raise ValueError("Unknown condition")
        if self.other is not None and (
            self.other not in codes or self.condition not in codes or self.other == self.condition
        ):
            raise ValueError("Two distinct states required")
