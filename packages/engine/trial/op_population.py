"""Nested synthetic event populations with distinct timing and settlement patterns."""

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
    "\t ",
    "HOLD",
    "hold",
    "HOLD ",
    "ok\nHOLD\nok",
    "HOLD\r\n",
    "\n",
    "operator's note",
    " HOLD",
    "HOLDING",
    "HOLD\n",
    "HOLD\nHOLD",
    "\t\t",
    "on hold",
)
_AMOUNTS = (
    (-1, -1),
    (0, 0),
    (1, 1),
    (0, 250),
    (-10, 300),
    (8, -1),
    (40, 4999),
    (50, 5000),
    (50, 5001),
    (125, -12499),
    (100, 0),
    (-65, -1001),
    (7, 700),
    (12, 1199),
    (50, -5000),
    (11, 1101),
)


def _calendar(cohort: int, j: int) -> tuple[date, list[int]]:
    """Return all dates as offsets from the entity's first activity."""
    if cohort == 0:
        # Many events share a date. All entities follow the same calendar.
        return date(2024, 2, 28), [0] * 3 + [1] * 5 + [2] * 3 + list(range(305, 313)) + [312, 312, 312]
    if cohort == 1:
        # Overlapping daily runs around the 53rd ISO week. The two
        # observations on the first date need independent event IDs.
        return date(2020, 12, 23) + timedelta(days=7 * (j % 4)), [0, 0, *range(1, 19)]
    if cohort == 2:
        # Entries and their reversals can post together or in later periods.
        return date(2024, 3, 28) + timedelta(days=30 * j), [
            0,
            0,
            1,
            1,
            2,
            2,
            3,
            3,
            4,
            5,
            6,
            7,
            30,
            31,
            32,
            63,
        ]
    return date(2022 + j % 4, 1, 31), [0, 0, 1, 14, 28, 90, 365]


def _sparse(cohort: int, j: int, k: int) -> bool:
    if cohort == 0:
        return k in (0, 3, 11)
    if cohort == 1:
        return k in (0, 8, 15)
    if cohort == 2:
        return k in (0, 2, 4, 8)
    return j < 6 and k in (0, 2, 4)


def _values(rng: Random, cohort: int, j: int, k: int) -> tuple[int, int]:
    if cohort == 2:
        u, c = _AMOUNTS[(8 * j + k // 2) % len(_AMOUNTS)]
        if k % 2:
            # Even profiles cancel exactly, others retain a positive or
            # negative penny. The final posting can fall in another month.
            delta = (0, 1, 0, -1)[j % 4] if k == 15 else 0
            return -u, -c + delta
        return u, c
    if j < 4:
        return _AMOUNTS[(j * 6 + k) % len(_AMOUNTS)]
    units = rng.choice((-75, -5, 0, 1, 10, 20, 20, 50, 100, 150, rng.randrange(251)))
    cents = units * rng.choice((3, 7, 10, 16, 25)) + rng.choice((-1, 0, 0, 1))
    return units, cents if rng.randrange(6) else -cents


def population(domain: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    """One sparse subset per full history. Scope the raw installations on both axes."""
    release = binding(domain)
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unknown fixture seed")
    event = release.detail if isinstance(release, RelatedRelease) else release
    offset = DOMAINS.index(domain)
    index = 4800 + offset * len(SEEDS) + seed
    cohort, dense = divmod(seed, 2)
    pair = index - dense
    rng = Random(pair)
    size = (9 + offset, 11 + offset, 14 + offset, 28 + 3 * offset)[cohort]
    # Allocate independent, nonoverlapping blocks of identifiers. Never sort by time.
    block = (pair - 4800) * 1000
    keys = rng.sample(range(70_000_000 + block, 70_001_000 + block), size + 3)
    ids = iter(rng.sample(range(80_000_000 + block, 80_001_000 + block), 300))
    areas = rng.sample(event.permitted_areas, len(event.permitted_areas))
    codes = rng.sample([code for _, code in event.states], len(event.states))
    parents: list[tuple] = []
    details: list[tuple] = []
    notes = rng.sample(_NOTES, len(_NOTES))

    for j, key in enumerate(keys[:size]):
        start, offsets = _calendar(cohort, j)
        if isinstance(release, RelatedRelease):
            opened = start - timedelta(days=(0, 1, 6, 7, 8, 28)[j % 6])
            zone = release.permitted_zones[j % len(release.permitted_zones)]
            amount = (-1, 0, 1, 250, 5000, 10000, 30000, 5000)[j % 8]
            parents.append((key, opened.isoformat(), amount, zone))
        history: list[tuple] = []
        for k, delta in enumerate(offsets):
            if j == 0 and k == 1 and cohort != 2:
                history.append((next(ids), *history[0][1:]))
                continue
            if cohort == 2 and j == 0 and k in (2, 3):
                # Duplicate both sides to preserve net zero.
                history.append((next(ids), *history[k - 2][1:]))
                continue
            when = (start + timedelta(days=delta)).isoformat()
            units, cents = _values(rng, cohort, j, k)
            state = rng.choice(codes[:2] if cohort == 3 and _sparse(cohort, j, k) else codes)
            area = rng.choice(areas[:-1] if cohort == 2 and _sparse(cohort, j, k) else areas)
            note = notes[(j * 5 + k) % len(notes)] if j < 5 else rng.choice(notes)
            history.append(
                (next(ids), key, when, state, units, cents, note, area, is_flag(note, event.definition))
            )
        # Always draw the complete history first, including entries not yet visible.
        details.extend(row for k, row in enumerate(history) if dense or _sparse(cohort, j, k))

    def probe(key: int, area: str, when: str) -> None:
        note = "HOLD"
        details.append(
            (next(ids), key, when, codes[0], 25000, -45_000_001, note, area, is_flag(note, event.definition))
        )

    probe(keys[0], "Outside", _calendar(cohort, 0)[0].isoformat())
    probe(keys[-2], "Outside", "2024-12-31")
    if isinstance(release, RelatedRelease):
        # One idle parent, one with only excluded activity, one denied parent with a visible site.
        for key in keys[-3:-1]:
            parents.append((key, "2024-12-01", 5000, rng.choice(release.permitted_zones)))
        parents.append((keys[-1], "2019-12-31", -40_000_000, "Outside"))
        probe(keys[-1], areas[0], "2020-01-01")
        rng.shuffle(parents)
        rng.shuffle(details)
        return project(release, parents, details), commands(release, parents, details, index)
    rng.shuffle(details)
    visible = sorted(row for row in details if row[7] in event.permitted_areas)
    predicate = scoped(event.fields[7], event.permitted_areas)
    return (visible,), [install(event.table, event.fields, TYPES, details, predicate, 2 * index)]
