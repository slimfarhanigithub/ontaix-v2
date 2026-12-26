"""Disputed mappings in datasets that retain superseded fields alongside current records."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, PropertyCandidate
from ontaix_engine.models.catalog import TableRef


@dataclass(frozen=True)
class _Schema:
    table: TableRef
    concept: str
    # The current record key, public code and two event times in business order.
    bindings: tuple[tuple[str, str], ...]
    # The imported code, imported first timestamp, scheduled timestamp and one audit field.
    other_columns: tuple[str, str, str, str]


_SCHEMAS = (
    _Schema(
        TableRef(source="swimming", schema_name="timing", table="race_heat"),
        "Swimming heat",
        (
            ("Heat identifier", "h_pk"),
            ("Heat number", "raceHeatNo"),
            ("Start time", "padOnUTC"),
            ("Finish time", "padOffUTC"),
        ),
        ("heat_number", "start_time", "scheduled_start", "import_batch"),
    ),
    _Schema(
        TableRef(source="theatre", schema_name="stage", table="showLog"),
        "Performance",
        (
            ("Show ID", "perfKey"),
            ("Programme code", "bill_ref"),
            ("Curtain up", "cue_01_ts"),
            ("Curtain down", "cue_99_ts"),
        ),
        ("programmeCode", "curtain_up", "house_open_ts", "editor_uid"),
    ),
    _Schema(
        TableRef(source="library", schema_name="archive", table="copy_events"),
        "Library copy",
        (
            ("Copy identifier", "rec_id"),
            ("Shelf mark", "classLoc"),
            ("Check-in date", "dtReturn"),
            ("Check-out date", "dtIssue"),
        ),
        ("shelf_mark", "check_in_date", "due_back_dt", "last_sync"),
    ),
    _Schema(
        TableRef(source="ecology", schema_name="field", table="nest_watch"),
        "Nesting observation",
        (
            ("Observation ID", "obs_pk"),
            ("Nest tag", "bandNo"),
            ("First sighting", "seenFrom"),
            ("Last sighting", "seenUntil"),
        ),
        ("nestTag", "firstSighting", "survey_starts", "revision"),
    ),
)

type _Choices = tuple[int | None, ...]
type _Case = tuple[str, DiscoveryResult, DiscoveryResult, dict[tuple[str, str], str]]

# Indices into the physical schema. None omits only that source's suggestion.
_CURRENT = (0, 1, 2, 3)
_LEGACY = (0, 4, 5, 3)
_MODES = (
    ("literal-legacy", _LEGACY, _CURRENT),
    ("unopposed-legacy", _LEGACY, (0, None, None, 3)),
    ("sole-incomplete", (0, 4, None, 3), (None,) * 4),
    ("alternate-time", (0, 1, 6, 3), _CURRENT),
    ("event-swap", (0, 1, 3, 2), _CURRENT),
    ("collision", (0, 0, 2, 2), _CURRENT),
    ("split-errors", (0, 1, 5, 2), (1, 4, 2, 3)),
    ("wrong-agreement", _LEGACY, _LEGACY),
)


def _offer(engine: str, schema: _Schema, choices: _Choices) -> DiscoveryResult:
    columns = tuple(column for _, column in schema.bindings) + schema.other_columns
    parent = ConceptCandidate(concept=schema.concept, table=schema.table, key=(columns[0],))
    return DiscoveryResult(
        engine=engine,
        concepts=(parent,),
        properties=tuple(
            PropertyCandidate(
                concept=parent.concept, property=label, table=parent.table, column=columns[index]
            )
            for (label, _), index in zip(schema.bindings, choices, strict=True)
            if index is not None
        ),
    )


def cases() -> Iterator[_Case]:
    """The source in each title supplies the first variant of the named disagreement."""
    for schema in _SCHEMAS:
        for mode, first, second in _MODES:
            variants = (
                (("both", first, second),)
                if first == second
                else (("nvidia", first, second), ("native", second, first))
            )
            for side, vendor, native in variants:
                yield (
                    f"{schema.table.source}/{side}/{mode}",
                    _offer("nvidia-auto-ontology", schema, vendor),
                    _offer("native", schema, native),
                    {(schema.concept, label): column for label, column in schema.bindings},
                )
