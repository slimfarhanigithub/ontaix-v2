"""Synthetic discovery inputs. The answer sheet stays separate from both proposal sets."""

from __future__ import annotations

from collections.abc import Iterator

from ontaix_engine.models.candidates import ConceptCandidate, DiscoveryResult, PropertyCandidate
from ontaix_engine.models.catalog import TableRef

# Each independent schema has three adjacent pairs of the same type (identifiers,
# timestamps, measurements). A plausible substitute need not be the right field.
_SCHEMAS = (
    (
        "Radio transmission",
        TableRef(source="broadcast", schema_name="playout", table="air_log"),
        "tx_uid",
        (
            ("Transmission identifier", "tx_uid"),
            ("Programme identifier", "prog_uid"),
            ("Scheduled start", "start_plan_utc"),
            ("Actual start", "start_air_utc"),
            ("Peak level in dB", "peak_db"),
            ("Mean level in dB", "avg_db"),
        ),
    ),
    (
        "Glacier reading",
        TableRef(source="climate", schema_name="ice", table="series_17"),
        "k02",
        (
            ("Sensor number", "k01"),
            ("Reading number", "k02"),
            ("Recorded at", "t09"),
            ("Received at", "t04"),
            ("Surface temperature", "x13"),
            ("Core temperature", "x12"),
        ),
    ),
    (
        "Railway call",
        TableRef(source="mobility", schema_name="timetable", table="stops"),
        "call_id",
        (
            ("Service code", "service_id"),
            ("Call number", "call_id"),
            ("Arrival at platform", "arr_ts"),
            ("Departure from platform", "dep_ts"),
            ("Distance from origin", "km_elapsed"),
            ("Distance to terminus", "km_left"),
        ),
    ),
    (
        "Telescope exposure",
        TableRef(source="sky", schema_name="observatory", table="frames"),
        "frame_id",
        (
            ("Exposure number", "frame_id"),
            ("Camera number", "sensor_id"),
            ("Recorded at", "shutter_open"),
            ("Archived at", "ingestion_time"),
            ("Right ascension", "ra_deg"),
            ("Declination", "dec_deg"),
        ),
    ),
)

type _Columns = tuple[int | None, ...]
type _Case = tuple[str, DiscoveryResult, DiscoveryResult, dict[tuple[str, str], str]]

# Indices into each local schema. None withholds a suggestion, never a truth label.
_ALL = (0, 1, 2, 3, 4, 5)
_GAPS = (0, None, 2, 3, None, 5)
_SCENARIOS = (
    ("agreement", _ALL, _ALL),
    ("same-type", _ALL, (1, 0, 3, 2, 5, 4)),
    ("mixed", (1, 0, 2, 3, 4, 5), (0, 1, 3, 2, 4, 5)),
    ("collision", (0, 0, 2, 3, 5, 5), _ALL),
    ("withheld", _GAPS, _GAPS),
    ("one-sided", _ALL, (None,) * 6),
    ("complementary", (0, None, 2, None, 4, None), (None, 1, None, 3, None, 5)),
)


def _proposals(
    engine: str, parent: ConceptCandidate, fields: tuple[tuple[str, str], ...], indices: _Columns
) -> DiscoveryResult:
    return DiscoveryResult(
        engine=engine,
        concepts=(parent,),
        properties=tuple(
            PropertyCandidate(
                concept=parent.concept, property=label, table=parent.table, column=fields[index][1]
            )
            for (label, _), index in zip(fields, indices, strict=True)
            if index is not None
        ),
    )


def cases() -> Iterator[_Case]:
    """Mirror every asymmetric pair without changing the model or the expected columns."""
    for concept, table, key, fields in _SCHEMAS:
        parent = ConceptCandidate(concept=concept, table=table, key=(key,))
        expected = {(concept, label): column for label, column in fields}
        for name, first, second in _SCENARIOS:
            for side, (left, right) in enumerate(((first, second), (second, first))):
                if side and first == second:
                    continue
                yield (
                    f"{table.source}-{name}-{side}",
                    _proposals("nvidia-auto-ontology", parent, fields, left),
                    _proposals("native", parent, fields, right),
                    expected.copy(),
                )
