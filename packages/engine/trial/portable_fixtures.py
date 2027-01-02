"""Synthetic release bindings and offline populations for an independent language trial.

Detail fields are row ID, entity ID, observed day, status code, quantity, signed
cents, optional note, area and verified note condition. Work orders carry their
ID, opening day, authorised cents and service region. Dates use ISO calendar days.
"""

from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

DOMAINS = (51, 52, 53)
SEEDS = tuple(range(8))

_DYE_HOUSES = ("Amber", "Madder", "Lichen", "Flax")
_WORKSHOPS = ("Spindle", "Pulley", "Piston")
_NETWORKS = ("Dune", "Marsh", "Ridge", "Prairie", "Estuary")
_DENIED_AREAS = {51: "Woad", 52: "Gasket", 53: "Mesa"}
_REGIONS = ("Iron Valley", "Basin", "Orchard", "Heath")

_DYE = EventRelease(
    table="memory.ops.portable_51_dye_treatments",
    revision="textiles-01",
    scope="approved-dye-houses",
    item="dye treatment",
    entity="fabric batch",
    fields=(
        "treatment_id",
        "batch_id",
        "treatment_day",
        "process_code",
        "fabric_metres",
        "dye_cost_cents",
        "colour_note",
        "dye_house",
        "hold_instruction",
    ),
    states=(("Scoured", "S"), ("Bleached", "B"), ("Tinted", "T"), ("Rinsed", "R"), ("Fixed", "X")),
    areas=_DYE_HOUSES,
    permitted_areas=_DYE_HOUSES,
    flag="hold instruction",
    definition="line",
)

_MAINTENANCE = bind(
    EventRelease(
        table="memory.ops.portable_52_maintenance_operations",
        revision="operations-01",
        scope="approved-workshops",
        item="maintenance operation",
        entity="work order",
        fields=(
            "operation_id",
            "work_order_id",
            "operation_day",
            "outcome_code",
            "labour_minutes",
            "charge_cents",
            "technician_note",
            "workshop",
            "undocumented",
        ),
        states=(("Queued", "Q"), ("Started", "A"), ("Paused", "P"), ("Completed", "C"), ("Cancelled", "K")),
        areas=_WORKSHOPS,
        permitted_areas=_WORKSHOPS,
        flag="undocumented operation",
        definition="blank",
    ),
    "portable_52_work_orders",
    ("work_order_id", "request_day", "authorised_cents", "service_region"),
    _REGIONS,
    "maintenance-01",
)

_WEATHER = EventRelease(
    table="memory.ops.portable_53_instrument_checks",
    revision="weather-01",
    scope="approved-networks",
    item="instrument check",
    entity="weather station",
    fields=(
        "check_id",
        "station_id",
        "check_day",
        "diagnosis_code",
        "reading_count",
        "adjustment_cents",
        "observer_note",
        "network_name",
        "exact_hold",
    ),
    states=(("Passed", "V"), ("Signal loss", "L"), ("Drift", "D"), ("Power fault", "E"), ("Leak", "W")),
    areas=_NETWORKS,
    permitted_areas=_NETWORKS,
    flag="exact hold marker",
    definition="marker",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """Return a validated release containing only its approved locations."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {51: _DYE, 52: _MAINTENANCE, 53: _WEATHER}[d]


# Visible counts per entity for textile, maintenance and weather respectively.
# Each seed covers the same scenario with a different distribution per business.
_COUNTS = (
    ((), (), ()),
    ((1, 1), (1, 1, 1), (2, 1, 1)),
    (tuple(range(5, 16)) * 2, (4, 6, 9, 13, 16) * 5, tuple(range(13, 21)) * 2),
    ((64,) + (1,) * 14, (48,) + (1, 1, 2) * 5, (96,) + (2,) * 8),
    ((4,) * 12, (2, 3, 5) * 4, (7,) * 8),
    ((2, 3, 7, 9, 11), (4, 5, 7, 8, 10), (6,) * 6),
    ((1, 2, 4, 8, 16, 32, 64), (1, 3, 9, 27, 81), (3, 6, 12, 24, 48, 96)),
    ((1, 2, 2, 3, 4, 5) * 5, (1, 1, 1, 2, 3, 4) * 6, (1, 2, 4, 6) * 7),
)
_NOTES = (None, "", " ", "\t", " \t", "\n", "HOLD", "HOLD ", "hold", "review\nHOLD\nagain", "HOLD\r\n", "ok")
_CENTS = (-1250, -1, 0, 0, 1, 125, 125, 4999, 5000, 5001, 7200)
_UNITS = (0, 1, 2, 9, 10, 11, 12, 12, 25, 40)
_START = date(2023, 12, 30)


def _raw(d: int, seed: int, release: EventRelease | RelatedRelease) -> tuple[list[tuple], list[tuple]]:
    """Generate shuffled inputs, including rows excluded by each independent restriction."""
    r = release.detail if isinstance(release, RelatedRelease) else release
    counts = _COUNTS[seed][DOMAINS.index(d)]
    rng = Random(100 * d + seed)
    keys = rng.sample(range(10000, 99999), len(counts) + 3)
    identifiers = iter(rng.sample(range(100000, 999999), sum(counts) + 3))
    codes = [code for _, code in r.states]
    if seed == 5:
        codes = rng.sample(codes, 2)
    parents, details = [], []

    def add(key: int, area: str, offset: int) -> None:
        note = rng.choice(_NOTES)
        day = (_START + timedelta(days=offset)).isoformat()
        details.append(
            (
                next(identifiers),
                key,
                day,
                rng.choice(codes),
                rng.choice(_UNITS),
                rng.choice(_CENTS),
                note,
                area,
                is_flag(note, r.definition),
            )
        )

    for key, n in zip(keys[: len(counts)], counts, strict=True):
        for _ in range(n):
            # Include ties, the turn of the year and leap day. IDs never encode time.
            offset = 61 if seed == 4 else rng.choice((0, 1, 2, 60, 61, 62, 120))
            add(key, rng.choice(r.permitted_areas), offset)

    # A denied row on an active entity and another on an otherwise empty entity.
    add(keys[0], _DENIED_AREAS[d], 0)
    add(keys[-2], _DENIED_AREAS[d], 120)
    if isinstance(release, RelatedRelease):
        if counts:
            # Base requests on the first raw operation, including excluded workshops.
            earliest = {}
            for _, key, when, *_ in details:
                earliest[key] = min(earliest.get(key, when), when)
            # Include one order with no operations and one with only excluded operations.
            for i, key in enumerate(keys[:-1]):
                first = date.fromisoformat(earliest[key]) if key in earliest else _START
                wait = 0 if i % 3 == 1 else rng.randrange(1, 10)
                opened = (first - timedelta(days=wait)).isoformat()
                parents.append((key, opened, rng.choice(_CENTS), _REGIONS[i % len(_REGIONS)]))
        else:
            parents.extend((key, _START.isoformat(), 0, "Foothills") for key in keys[:-1])
        parents.append((keys[-1], _START.isoformat(), 3000, "Foothills"))
        add(keys[-1], r.permitted_areas[0], 61)
        rng.shuffle(parents)
    rng.shuffle(details)
    return parents, details


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    """Return sorted visible tables and matching install groups, parent first when present."""
    r = binding(d)
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unknown fixture seed")
    parents, details = _raw(d, seed, r)
    # Reserve two raw inputs per population. commands() uses 2 * index and its successor.
    index = 2550 + DOMAINS.index(d) * len(SEEDS) + seed
    if isinstance(r, RelatedRelease):
        return project(r, parents, details), commands(r, parents, details, index)
    visible = sorted(row for row in details if row[7] in r.permitted_areas)
    predicate = scoped(r.fields[7], r.permitted_areas)
    return (visible,), [install(r.table, r.fields, TYPES, details, predicate, 2 * index)]
