"""Fresh, deterministic candidate populations built from the release schemas."""

from collections.abc import Iterator
from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.integer_requests import DOMAINS, PAIRED, linked, release, spec
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_requests import TYPES

_ANCHORS = (
    date(2030, 6, 30),
    date(2031, 12, 31),
    date(2036, 2, 29),
    date(2040, 2, 29),
    date(2035, 1, 1),
    date(2034, 3, 1),
)
_NOTES = (
    None,
    "",
    " ",
    "\t",
    " \t \t",
    "HOLD",
    "HOLD\nHOLD",
    "HOLD ",
    "hold",
    "équipe\nHOLD",
    "HOLD\n雪",
    "\nHOLD\n",
    "\u00a0",
    "\u2003",
    " HOLD",
    "held\nHOLD\t",
    "HOLDING",
    "HOLD\n",
    "O'Brien",
    "0",
    "✓",
    "HОLD",
)
_GAPS = (-105, -60, -59, -58, -28, -14, -13, -7, -6, -1, 0)


def _flag(definition: str, note: str | None) -> bool:
    if definition == "blank":
        return note is None or not note.strip(" \t")
    if definition == "line":
        return note is not None and "HOLD" in note.split("\n")
    if definition == "marker":
        return note == "HOLD"
    raise ValueError("Unsupported note definition")


def _events(
    seed: int, rng: Random, ids: list[int], codes: list[str], areas: tuple[str, ...]
) -> Iterator[tuple]:
    """Generate activity independently of row keys and insertion order."""
    if seed == 0:
        return
    if seed == 1:
        # Sparse coverage on both sides of a year boundary.
        for i, (entity, day, units, cents) in enumerate(
            (
                (0, -22, 0, 501),
                (1, 0, 19, -31),
                (0, 1, 19, -501),
                (2, 9, 0, 0),
                (1, 0, 2, 29),
                (1, 1, 19, -15),
                (0, 1, 3, 11),
            )
        ):
            yield ids[entity], day, codes[(2 * i) % len(codes)], units, cents, _NOTES[i], areas[i % 2]
        return
    if seed == 2:
        # Each pair shares a day, area, entity and quantity. The two
        # entries differ in their signs, flags and sometimes their status.
        for i, area in enumerate(areas):
            for j, code in enumerate(codes):
                group = ids[(i + j) % len(ids)]
                day = (-13, -7, -6, 0, 0)[j]
                units = (7, 0, 7, 21, 21)[j]
                cents = (63, -91, 222, -222, 91)[j]
                yield group, day, code, units, cents, _NOTES[j], area
                yield group, day, codes[(j + i) % len(codes)], units, -cents + i, _NOTES[5 + j], area
        return

    size = {3: 83, 4: 397, 5: 193}[seed]
    notes = list(_NOTES)
    rng.shuffle(notes)
    for i in range(size):
        # Cover the full sets once before adding random repetitions.
        entity = ids[i] if i < len(ids) else rng.choice(ids)
        code = codes[i] if i < len(codes) else rng.choice(codes)
        area = areas[i] if i < len(areas) else rng.choice(areas)
        note = notes[i] if i < len(notes) else rng.choice(notes)
        if seed == 3:
            day = _GAPS[i] if i < len(_GAPS) else rng.choice(_GAPS)
            units = rng.choice((0, 0, 1, 3, 53, 89, 89, 144, 233))
            cents = rng.choice((-1024, -511, -103, -1, 0, 1, 103, 511, 1024))
        elif seed == 4:
            day = rng.randint(-26, 19)
            units = rng.randint(0, 365)
            cents = rng.randint(-15_000, 15_000)
        else:
            # A few much busier entities mixed with many one-off records.
            if i >= len(ids):
                entity = rng.choice(ids[:5])
            day = rng.choice((-40, -21, -20, -8, -7, -1, 0, 0, 0, 6, 7, 20))
            units = rng.choice((0, 1, 12, 501, 997, 999, 1000))
            cents = rng.choice((-99_999, -99_998, -70_001, -1, 0, 1, 70_001, 99_998, 99_999))
        yield entity, day, code, units, cents, note, area


def _population(d: int, seed: int) -> tuple[list[tuple], list[tuple]]:
    _check(d in DOMAINS and seed in range(6))
    r = release(d)
    denied = spec(d)["excluded"]
    codes = [code for _, code in r.states]
    areas = r.permitted_areas
    rng = Random(87_169 * d + 2_087 * seed)
    n = (0, 3, len(areas), 17, 53, 79)[seed]
    ids = rng.sample(range(1001, 50_000), n)

    def day(delta: int) -> str:
        return (_ANCHORS[seed] + timedelta(days=delta)).isoformat()

    events = list(_events(seed, rng, ids, codes, areas))
    # Excluded activity includes a late record and a record coinciding
    # with a visible date. It must remain confined to the raw sources.
    events.extend(
        [
            (ids[0] if ids else 801, 80, codes[-1], 997, -99_997, "HOLD", denied[-1]),
            (ids[-1] if ids else 802, 0, codes[0], 991, 99_997, None, denied[-1]),
        ]
    )
    parents = []
    if d in PAIRED:
        zones = linked(d).permitted_zones
        parents.append((801, day(-11), -92_301, denied[0]))
        events.extend(
            [
                (801, 24, codes[0], 969, 51_227, "\nHOLD", areas[0]),
                (803, 19, codes[-1], 921, -73_301, None, areas[-1]),
            ]
        )
        if seed:
            # 804 has only an excluded entry. 805 has no entries.
            events.append((804, -1, codes[1], 884, 987, None, denied[-1]))
            for i, key in enumerate([*ids, 804, 805]):
                booking = rng.choice((-21, -7, -1, 0, 1, 8, 24))
                cents = rng.randint(-99_999, 99_999) if seed >= 4 else (301, -177, 301, 0)[i % 4]
                parents.append((key, day(booking), cents, zones[i % len(zones)]))

    keys = rng.sample(range(10_000, 900_000), len(events))
    details = [
        (key, entity, day(delta), code, count, cents, note, area, _flag(r.definition, note))
        for key, (entity, delta, code, count, cents, note, area) in zip(keys, events, strict=True)
    ]
    rng.shuffle(parents)
    rng.shuffle(details)
    _check(0 < len(details) <= 420)
    _check(all(0 <= row[4] <= 1000 and abs(row[5]) <= 99_999 for row in details))
    return parents, details


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    """Return only scoped rows alongside the corresponding installation commands."""
    parents, details = _population(d, seed)
    number = 9000 + d * 10 + seed
    if d in PAIRED:
        b = linked(d)
        rows = project(b, parents, details)
        parts = commands(b, parents, details, number)
    else:
        r = release(d)
        rows = (sorted(row for row in details if row[7] in r.permitted_areas),)
        parts = [
            install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
        ]
    _check(bool(rows[-1]) == bool(seed))
    return rows, parts
