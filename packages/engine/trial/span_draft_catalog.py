"""The release catalog as the drafting route sees it: sources, columns, types and stored values.

A plan names only what stands here. Four sources come from a release:

    rows      one row per detail record the release permits (its place is a permitted place; on
              a release with a parent table its parent is a permitted parent). On a release with
              a parent table every row also carries the columns of its parent.
    parents   one row per permitted parent record (only on a release with a parent table)
    places    one row per permitted place
    regions   one row per permitted parent region (only on a release with a parent table)

The free-text note of a release is no column of any source: the marker column carries what the
release reads from it.

`text` renders the catalog for a request. Every word of it comes from the release.
"""

from __future__ import annotations

from dataclasses import dataclass

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release

# Column types.
INT = "int"
REAL = "real"
DATE = "date"
BOOL = "bool"
STATE = "state"
PLACE = "place"
REGION = "region"
CATEGORIES = (STATE, PLACE, REGION)

ROWS = "rows"
PARENTS = "parents"
PLACES = "places"
REGIONS = "regions"

_NOTE = {
    "absent": "the note {note} is missing",
    "blank": "the note {note} is missing, empty or only spaces",
    "marker": "the note {note} is exactly the marker HOLD",
    "line": "the note {note} holds a line that is exactly HOLD",
}


@dataclass(frozen=True)
class Column:
    name: str
    kind: str
    role: str  # id, entity, day, status, units, cents, area, flag, opened, budget, region
    about: str


@dataclass(frozen=True)
class Catalog:
    """The sources of one release and what a plan may name in them."""

    release: Release
    item: str
    entity: str
    detail: tuple[Column, ...]
    parent: tuple[Column, ...]
    states: tuple[tuple[str, str], ...]  # (name, stored code)
    places: tuple[str, ...]
    regions: tuple[str, ...]

    @property
    def related(self) -> bool:
        return bool(self.parent)

    def role(self, role: str) -> Column:
        return next(c for c in (*self.detail, *self.parent) if c.role == role)

    def columns(self, source: str) -> dict[str, Column]:
        """The columns of a base source by name."""
        if source == ROWS:
            found = {c.name: c for c in self.detail}
            found.update({c.name: c for c in self.parent if c.role != "key"})
            return found
        if source == PARENTS and self.related:
            entity = self.role("entity")
            found = {entity.name: entity}
            found.update({c.name: c for c in self.parent if c.role != "key"})
            return found
        if source == PLACES:
            return {self.role("area").name: self.role("area")}
        if source == REGIONS and self.related:
            return {self.role("region").name: self.role("region")}
        raise ValueError("Unknown source")

    def sources(self) -> tuple[str, ...]:
        return (ROWS, PARENTS, PLACES, REGIONS) if self.related else (ROWS, PLACES)

    def key(self, source: str) -> tuple[str, ...]:
        """The columns that identify one row of a base source."""
        role = {ROWS: "id", PARENTS: "entity", PLACES: "area", REGIONS: "region"}[source]
        return (self.role(role).name,)

    def domain(self, kind: str) -> dict[str, str]:
        """The values a plan may write for a column type, each with what is stored."""
        if kind == STATE:
            found = {name: code for name, code in self.states}
            found.update({code: code for _, code in self.states if code not in found})
            return found
        if kind == PLACE:
            return {p: p for p in self.places}
        if kind == REGION:
            return {z: z for z in self.regions}
        return {}


def catalog(release: Release) -> Catalog:
    """The catalog of a checked release."""
    event = release.detail if isinstance(release, RelatedRelease) else release
    i, k, d, s, u, c, n, a, f = event.fields
    states = ", ".join(name for name, _ in event.states)
    places = ", ".join(event.permitted_areas)
    marker = _NOTE[event.definition].format(note=n)
    detail = (
        Column(i, INT, "id", f"whole number, the unique identifier of one {event.item}"),
        Column(k, INT, "entity", f"whole number, the {event.entity} the {event.item} belongs to"),
        Column(d, DATE, "day", f"date of the {event.item}"),
        Column(s, STATE, "status", f"state, one of: {states}"),
        Column(u, INT, "units", "whole number, a quantity per row"),
        Column(
            c,
            INT,
            "cents",
            "whole number, an amount in cents per row; a correction or a credit is a row with a "
            "negative amount, so a plain sum is the net amount",
        ),
        Column(a, PLACE, "area", f"place, one of: {places}"),
        Column(f, BOOL, "flag", f"true or false: {event.flag} (true when {marker})"),
    )
    parent: tuple[Column, ...] = ()
    regions: tuple[str, ...] = ()
    if isinstance(release, RelatedRelease):
        pk, opened, budget, region = release.parent_fields
        regions = release.permitted_zones
        parent = (
            Column(pk, INT, "key", f"whole number, the unique identifier of one {event.entity}"),
            Column(opened, DATE, "opened", f"date, the day of the {event.entity} itself"),
            Column(
                budget,
                INT,
                "budget",
                f"whole number, the amount of the {event.entity} itself in cents, once per "
                f"{event.entity}; it may be negative",
            ),
            Column(region, REGION, "region", f"region, one of: {', '.join(regions)}"),
        )
    return Catalog(
        release, event.item, event.entity, detail, parent, event.states, event.permitted_areas, regions
    )


def text(cat: Catalog) -> str:
    """The catalog in plain lines, for a request."""
    lines = [f"Source rows: one row per {cat.item}."]
    lines += [f"  {c.name}: {c.about}" for c in cat.detail]
    area = cat.role("area").name
    if cat.related:
        own = [c for c in cat.parent if c.role != "key"]
        entity = cat.role("entity").name
        lines.append(
            f"  every row also carries {', '.join(c.name for c in own)} of its {cat.entity} "
            f"(a {cat.entity} can have no row at all)"
        )
        lines.append(f"Source parents: one row per {cat.entity}.")
        lines.append(f"  {entity}: whole number, the unique identifier of the {cat.entity}")
        lines += [f"  {c.name}: {c.about}" for c in own]
        lines.append(f"Source places: one row per {area} listed above, with the column {area}.")
        region = cat.role("region").name
        lines.append(f"Source regions: one row per {region} listed above, with the column {region}.")
    else:
        lines.append(f"  a {cat.entity} exists only through its rows")
        lines.append(f"Source places: one row per {area} listed above, with the column {area}.")
    lines.append(
        "Only the places, regions and states listed exist for you. Nothing else is recorded: no "
        "other field, person, time of day, reason or category."
    )
    return "\n".join(lines)


def facts(cat: Catalog) -> str:
    """What holds for the data of a release whatever the question, in plain lines: the reader of
    a rendered plan needs them to compare the plan with a question."""
    ident = next(c.name for c in cat.detail if c.role == "id")
    area, entity = cat.role("area").name, cat.role("entity").name
    lines = [
        f"There is one row per {cat.item} and {ident} is unique: a row is never counted twice and "
        f"a count of rows is a count of {ident} values.",
        f"Every row belongs to one {cat.entity} ({entity}).",
        f"The approved {area} values are {', '.join(cat.places)}. Rows of any other {area} do not exist "
        "here, so the calculation never has to restrict to the approved ones.",
    ]
    for c in cat.detail:
        if c.role in ("status", "units", "cents", "flag"):
            lines.append(f"{c.name}: {c.about}.")
    if cat.related:
        region = cat.role("region").name
        own = [c for c in cat.parent if c.role != "key"]
        lines.append(
            f"The approved {region} values are {', '.join(cat.regions)}; a {cat.entity} of any other "
            f"{region} does not exist here, nor do its rows."
        )
        lines.append(
            f"Every row carries {', '.join(c.name for c in own)} of its own {cat.entity}; these are "
            f"values of the {cat.entity}, not of the row. A {cat.entity} can have no row at all."
        )
        lines += [f"{c.name}: {c.about}." for c in own]
    else:
        lines.append(f"A {cat.entity} exists only through its rows: one without any row does not exist.")
    lines.append("When the question states no default, 0 is the agreed answer where nothing matches.")
    return "\n".join(lines)
