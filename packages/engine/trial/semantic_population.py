"""Fresh, reproducible inputs for the language study. No question or plan inputs."""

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
    "HOLD ",
    "hold",
    "one\nHOLD\ntwo",
    "HOLD\r\n",
    " HOLD",
    "hold\n",
    "HOLDING",
    "\t",
    "released",
    "ok\nHOLD",
)
_EDGES = ("2023-12-31", "2024-01-01", "2024-02-28", "2024-02-29", "2024-03-01")


def _counts(rng: Random, seed: int) -> list[int]:
    """Events per active entity, before shuffling identifiers and input order."""
    match seed:
        case 0:
            return []
        case 1:
            return [1, 2, rng.randint(1, 4)]
        case 2:
            return [rng.randint(15, 22) for _ in range(20)]
        case 3:
            return [rng.randint(135, 179)] + [rng.randint(1, 4) for _ in range(30)]
        case 4:
            return [rng.randint(4, 9)] * 15
        case 5:
            return [rng.randint(3, 11) for _ in range(17)]
        case 6:
            return [rng.randint(35, 67) for _ in range(6)]
        case _:
            return [rng.randint(1, 3) for _ in range(86)]


def _cents(rng: Random, i: int) -> int:
    # Keep both signs at multiple scales, including exact cancellation and zeros.
    if i % 97 == 96:
        return rng.choice((-1, 1)) * rng.randint(1_000_000, 20_000_000)
    if i % 5 == 0:
        return rng.choice((-1, 0, 1, -100, 100))
    return rng.randint(-350, 350) if i % 2 else rng.randint(-25_000, 25_000)


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    """Return approved tables and raw installation groups in dependency order."""
    release = binding(d)
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unknown fixture seed")
    event = release.detail if isinstance(release, RelatedRelease) else release
    index = 3350 + DOMAINS.index(d) * len(SEEDS) + seed
    rng = Random(index)
    counts = _counts(rng, seed)
    n = sum(counts)
    keys = rng.sample(range(100_000, 900_000), len(counts) + 3)
    row_ids = iter(rng.sample(range(1_000_000, 9_000_000), n + 3))
    codes = [code for _, code in event.states]
    if seed == 5:
        codes = rng.sample(codes, 2)

    def shuffled(values: tuple | list) -> list:
        pool = list(values)[:n]
        pool.extend(rng.choices(values, k=n - len(pool)))
        rng.shuffle(pool)
        return pool

    states = shuffled(codes)
    notes = shuffled(_NOTES)
    amounts = ([-1, 0, 1] + [_cents(rng, i) for i in range(3, n)])[:n]
    quantities = ([0, 250] + [rng.randint(0, 250) for _ in range(2, n)])[:n]
    rng.shuffle(amounts)
    rng.shuffle(quantities)
    days: list[str] = list(_EDGES[:n])
    for _ in range(len(days), n):
        day = date(2023, 10, 1) + timedelta(days=rng.randrange(550))
        days.append(rng.choice(_EDGES) if rng.random() < 0.3 else day.isoformat())
    rng.shuffle(days)
    if seed == 4:
        days = [rng.choice(_EDGES)] * n

    parents, details = [], []
    i = 0
    for j, count in enumerate(counts):
        key = keys[j]
        if isinstance(release, RelatedRelease):
            first = date.fromisoformat(min(days[i : i + count]))
            shift = (rng.randint(1, 14), -rng.randint(1, 14), 0)[j % 3]
            opened = (first + timedelta(days=shift)).isoformat()
            parents.append((key, opened, _cents(rng, j), rng.choice(release.permitted_zones)))
        for _ in range(count):
            area = rng.choice(event.permitted_areas)
            flag = is_flag(notes[i], event.definition)
            details.append(
                (next(row_ids), key, days[i], states[i], quantities[i], amounts[i], notes[i], area, flag)
            )
            i += 1

    # Probe both restrictions independently. A visible order may have only
    # excluded operations, or none at all. The empty snapshot has no visible orders.
    def sentinel(key: int, area: str, note: str) -> None:
        flag = is_flag(note, event.definition)
        details.append((next(row_ids), key, "2024-01-01", codes[0], 249, -30_000_001, note, area, flag))

    sentinel(keys[0], "Outside", "excluded area")
    sentinel(keys[-2], "Outside", "excluded area")
    if isinstance(release, RelatedRelease):
        for key in keys[-3:-1]:
            zone = rng.choice(release.permitted_zones) if n else "Outside"
            parents.append((key, rng.choice(_EDGES), _cents(rng, key), zone))
        parents.append((keys[-1], "2023-12-31", 30_000_001, "Outside"))
        sentinel(keys[-1], event.permitted_areas[0], "excluded order")
        rng.shuffle(parents)
        rng.shuffle(details)
        return project(release, parents, details), commands(release, parents, details, index)
    rng.shuffle(details)
    visible = sorted(row for row in details if row[7] in event.permitted_areas)
    predicate = scoped(event.fields[7], event.permitted_areas)
    return (visible,), [install(event.table, event.fields, TYPES, details, predicate, 2 * index)]
