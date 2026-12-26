"""Four nested sparse/dense pairs per release, independent of questions and targets."""

from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

_NOTES = (
    None,
    "",
    " \t",
    "\n",
    "HOLD",
    "hold",
    "HOLD ",
    " HOLD",
    "HOLDING",
    "one\nHOLD\ntwo",
    "HOLD\r\n",
    "HOLD\n",
    "operator's note",
)
_DAYS = ("2023-12-31", "2024-01-01", "2024-02-28", "2024-02-29", "2024-03-01")
_CENTS = (-5000, -1, 0, 1, 4999, 5000, 5001, 2_500_001, -2_500_001)
_UNITS = (0, 1, 9, 10, 11, 24, 25, 26, 49, 50, 51, 99, 100, 101, 249, 250)


def _counts(rng: Random, cohort: int, offset: int) -> list[int]:
    """Dense counts for the same entities as the sparse cohort."""
    match cohort:
        case 0:  # Few entities with long histories.
            return [rng.randint(30, 45) for _ in range(5 + offset)]
        case 1:  # One entity accounts for a majority of observations.
            return [rng.randint(155, 175)] + [rng.randint(2, 7) for _ in range(15 + offset)]
        case 2:  # Equal frequency and date ties.
            return [16] * (12 + offset)
        case _:  # Many short histories.
            return [rng.randint(3, 6) for _ in range(60 + 4 * offset)]


def population(domain: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    """Return scoped sorted tables and installation groups, parent first when present."""
    release = binding(domain)
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unknown fixture seed")
    event = release.detail if isinstance(release, RelatedRelease) else release
    offset = DOMAINS.index(domain)
    cohort, dense = divmod(seed, 2)
    index = 4100 + offset * len(SEEDS) + seed
    rng = Random(index - dense)
    counts = _counts(rng, cohort, offset)
    keys = rng.sample(range(1_000_000, 2_000_000), len(counts) + 3)
    ids = iter(rng.sample(range(10_000_000, 20_000_000), sum(counts) + 3))
    codes = [code for _, code in event.states]

    def edge_first(values: tuple | list) -> list:
        pool = list(values)
        rng.shuffle(pool)
        return pool

    states = edge_first(codes)
    places = edge_first(event.permitted_areas)
    dates = edge_first(_DAYS)
    notes = edge_first(_NOTES)
    quantities = edge_first(_UNITS)
    amounts = edge_first(_CENTS)
    details = []
    parents = []

    # Generate the shared prefix before adding any dense-only events.
    def add(key: int) -> None:
        if cohort == 2:
            day = "2024-02-29"
        elif dates:
            day = dates.pop()
        elif rng.randrange(3) == 0:
            day = rng.choice(_DAYS)
        else:
            day = (date(2023, 11, 1) + timedelta(days=rng.randrange(520))).isoformat()
        state = states.pop() if states else rng.choice(codes)
        area = places.pop() if places else rng.choice(event.permitted_areas)
        note = notes.pop() if notes else rng.choice(_NOTES)
        units = quantities.pop() if quantities else rng.choice((rng.randrange(251), rng.choice(_UNITS)))
        cents = amounts.pop() if amounts else rng.choice((rng.randint(-9999, 9999), rng.choice(_CENTS)))
        details.append(
            (next(ids), key, day, state, units, cents, note, area, is_flag(note, event.definition))
        )

    for j in range(len(counts)):
        add(keys[j])
        if isinstance(release, RelatedRelease):
            first = date.fromisoformat(details[-1][2])
            opened = first + timedelta(days=(-1, 0, 1)[j % 3])
            budget = (-1, 0, 1)[j] if j < 3 else rng.randint(-2000, 10_000)
            zone = release.permitted_zones[j % len(release.permitted_zones)]
            parents.append((keys[j], opened.isoformat(), budget, zone))

    def probe(key: int, area: str, note: str) -> None:
        flag = is_flag(note, event.definition)
        details.append((next(ids), key, "2024-02-29", codes[0], 249, -30_000_001, note, area, flag))

    probe(keys[0], "Outside", "excluded area")
    probe(keys[-2], "Outside", "excluded area")
    if isinstance(release, RelatedRelease):
        # One visible parent without details and one with only excluded details.
        for key in keys[-3:-1]:
            parents.append((key, rng.choice(_DAYS), rng.choice(_CENTS), rng.choice(release.permitted_zones)))
        parents.append((keys[-1], "2023-12-31", 30_000_001, "Outside"))
        probe(keys[-1], event.permitted_areas[0], "excluded order")
        rng.shuffle(parents)

    # Keep some cross-day histories in the sparse inputs, too.
    shared = [1] * len(counts)
    if cohort == 1:
        shared[0] = 9
    elif cohort == 3:
        for j in range(0, len(counts), 4):
            shared[j] = 2
    for j, count in enumerate(shared):
        for _ in range(count - 1):
            add(keys[j])
    if dense:
        for j, count in enumerate(counts):
            for k in range(shared[j], count):
                if j == 0 and k == shared[j]:
                    # Distinct events can coincide in every non-key field.
                    details.append((next(ids), *details[0][1:]))
                else:
                    add(keys[j])
    rng.shuffle(details)
    if isinstance(release, RelatedRelease):
        return project(release, parents, details), commands(release, parents, details, index)
    visible = sorted(row for row in details if row[7] in event.permitted_areas)
    predicate = scoped(event.fields[7], event.permitted_areas)
    return (visible,), [install(event.table, event.fields, TYPES, details, predicate, 2 * index)]
