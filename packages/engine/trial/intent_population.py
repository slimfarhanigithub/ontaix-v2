"""Independent, nested event histories for transfer across released business vocabularies."""

from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

_START = ("2024-06-29", "2024-09-30", "2023-12-31", "2024-02-28", "2024-12-30", "2025-02-27")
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
    "review\nHOLD\nagain",
    "HOLD\r\n",
    "HOLD\n",
    "operator's log",
)


def _counts(cohort: int, offset: int) -> list[int]:
    """Distinct workloads, one dominant entity, matched workloads, then short histories."""
    match cohort:
        case 0:
            return list(range(29, 35 + offset))
        case 1:
            return [156 + offset] + [4 + j % 3 for j in range(16 + offset)]
        case 2:
            return [16] * (14 + offset)
        case _:
            return [4 + j % 2 for j in range(54 + 3 * offset)]


def _charges(rng: Random) -> list[tuple[int, int]]:
    """One cent below, on and above exact rates, plus credit, reversal and fee cases."""
    rates = [
        (size, size * rate + delta)
        for size, rate in ((50, 2), (25, 5), (10, 10), (100, 25))
        for delta in (-1, 0, 1)
    ]
    rates += [(200 + i, 5000 + i) for i in (-1, 0, 1)]
    rates += [(-10, -100), (0, 300), (0, 0), (1, -1), (1, 1), (120, -5000)]
    rng.shuffle(rates)
    return rates


def population(domain: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    """Build the complete histories first. Each even seed observes only a subset of its partner."""
    release = binding(domain)
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unknown fixture seed")
    event = release.detail if isinstance(release, RelatedRelease) else release
    offset = DOMAINS.index(domain)
    index = 4400 + offset * len(SEEDS) + seed
    cohort, dense = divmod(seed, 2)
    rng = Random(index - dense)
    counts = _counts(cohort, offset)
    keys = rng.sample(range(3_000_000, 4_000_000), len(counts) + 3)
    ids = iter(rng.sample(range(30_000_000, 40_000_000), sum(counts) + 3))
    codes = [code for _, code in event.states]
    states = rng.sample(codes, len(codes))
    places = rng.sample(event.permitted_areas, len(event.permitted_areas))
    notes = list(_NOTES)
    rng.shuffle(notes)
    charges = _charges(rng)
    details: list[tuple] = []
    parents: list[tuple] = []
    first: list[tuple] = []

    for j, count in enumerate(counts):
        key = keys[j]
        twin = cohort == 2 and j == 1
        day = date.fromisoformat(_START[(0 if twin else j) % len(_START)])
        if isinstance(release, RelatedRelease):
            opened = day - timedelta(days=(0, 1, 7, 31)[j % 4])
            region = release.permitted_zones[j % len(release.permitted_zones)]
            amount = (-1, 0, 1)[j] if j < 3 else rng.randint(200, 15_000)
            parents.append((key, opened.isoformat(), amount, region))

        area = places.pop() if places else rng.choice(event.permitted_areas)
        rate = rng.choice((2, 4, 8, 12, 21, 50))
        history: list[tuple] = []
        for k in range(count):
            if twin:
                history.append((next(ids), key, *first[k][2:]))
                continue
            if j == 0 and k == 1:
                # Two independently keyed records can have identical business attributes.
                history.append((next(ids), *history[0][1:]))
                continue
            if k:
                day += timedelta(days=1 if k <= 2 else rng.choice((0, 0, 1, 1, 2, 7, 28)))
            if k and (j == 2 and k == 1 or rng.randrange(6) == 0):
                area = rng.choice([a for a in event.permitted_areas if a != area])
            if charges:
                units, cents = charges.pop()
            else:
                units = rng.choice((5, 15, 30, 45, 60, 120, rng.randint(1, 250)))
                cents = units * rate + rng.choice((-1, 0, 0, 0, 1))
                if rng.randrange(8) == 0:
                    cents = -cents
            state = states.pop() if k == 0 and states else rng.choice(codes)
            if units < 0:
                note = "reversal"
            else:
                note = notes.pop() if notes else rng.choice(_NOTES)
            history.append(
                (
                    next(ids),
                    key,
                    day.isoformat(),
                    state,
                    units,
                    cents,
                    note,
                    area,
                    is_flag(note, event.definition),
                )
            )
        if j == 0:
            first = history
        if dense:
            details.extend(history)
        elif cohort == 1 and j == 0:
            details.extend(history[:12])
        elif cohort == 2 or (cohort == 3 and j % 3 == 0):
            details.extend((history[0], history[-1]))
        else:
            details.append(history[0])

    def probe(key: int, area: str) -> None:
        note = "excluded"
        details.append(
            (
                next(ids),
                key,
                "2025-03-01",
                codes[0],
                900,
                -20_000_000,
                note,
                area,
                is_flag(note, event.definition),
            )
        )

    probe(keys[0], "Outside")
    probe(keys[-2], "Outside")
    if isinstance(release, RelatedRelease):
        # One order without operations, one with only excluded operations, and a denied parent.
        for key in keys[-3:-1]:
            parents.append((key, "2024-12-31", 1500, rng.choice(release.permitted_zones)))
        parents.append((keys[-1], "2025-02-28", 20_000_000, "Outside"))
        probe(keys[-1], event.permitted_areas[0])
        rng.shuffle(parents)
        rng.shuffle(details)
        return project(release, parents, details), commands(release, parents, details, index)
    rng.shuffle(details)
    visible = sorted(row for row in details if row[7] in event.permitted_areas)
    predicate = scoped(event.fields[7], event.permitted_areas)
    return (visible,), [install(event.table, event.fields, TYPES, details, predicate, 2 * index)]
