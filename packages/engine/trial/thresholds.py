"""Development inputs for testing integer rounding at the reporting boundary."""

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.integer_requests import DOMAINS, PAIRED, linked, release, spec
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

# Weights in the selected subset and the full eligible population. The
# first two cases distinguish an empty view from an empty denominator.
_TILES = ((0, 0), (0, 0), (5, 11), (402, 457), (938, 2501), (5, 32))
_CRATES = ((0, 0), (0, 0), (5, 21), (99, 202), (769, 1003), (3332, 9997))
_MINUTES = ((0, 0), (0, 0), (17, 21), (103, 202), (672, 1003), (3299, 9997))

# Larger mathematical stress cases still fit the release's BIGINT fields.
# Exactly one unit above and below a threshold, then a tie and a normal case.
_TILES += tuple((20_000_000_000_000, 400_000_000_000_000_000 + delta) for delta in (1, -1, 0, 9_999))
_CRATES += tuple((40_000_000_000_000, 400_000_000_000_000_000 + delta) for delta in (1, -1, 0, 9_999))
_MINUTES += tuple((4_000_000_000_000_000, 400_000_000_000_000_000 + delta) for delta in (1, -1, 0, 9_999))

# Each tuple gives matches and group size, for inspections then other
# actions. Include both signs near a half and exactly on a half.
_LINES = (
    (0, 0, 0, 0),
    (5, 32, 0, 0),
    (3, 7, 2, 9),
    (2, 11, 2, 3),
    (18, 19, 14, 27),
    (3, 8, 17, 32),
    (1, 5, 7, 32),
    (7, 32, 1, 5),
    (2, 10, 7, 32),
    (7, 32, 2, 10),
)


def _day(offset):
    return (date(2028, 2, 23) + timedelta(days=offset)).isoformat()


def _split(total, groups):
    """Split an integer weight without losing its remainder."""
    whole, extra = divmod(total, groups)
    return [whole + int(i < extra) for i in range(groups)]


def _kilns(seed):
    if seed:
        yield 1, 2, "D", 541, -88, None, "Alto"
        yield 2, 2, "R", 336, 17, "done", "Snow"
        selected, total = _TILES[seed]
        for weight, notes in (
            (selected, (None, " ", "\t", " \t ", "")),
            (total - selected, ("0", "done", " \t0", "ok ", " HOLD")),
        ):
            for i, count in enumerate(_split(weight, len(notes))):
                yield 1 + i % 3, 3 + i, "FG"[i % 2], count, i - 2, notes[i], ("Indigo", "Violet")[i % 2]
    yield 1, 15, "F", 751, 813, None, "Cobalt"


def _manifests(seed, rng):
    parents = [(97, _day(0), 707, "Western")]
    entries = [
        (97, 2, "I", 651, 602, "HOLD", "Thistle"),
        (98, 3, "L", 752, -403, "HOLD", "Spruce"),
        (1 if seed else 97, 9, "L", 883, 704, "ok", "Calder"),
    ]
    if not seed:
        return parents, entries
    parents.extend(
        [
            (1, _day(0), 51, "Canal"),
            (2, _day(2), -8, "Delta"),
            (3, _day(5), -11, "Canal"),
            (4, _day(2), 121, "Upland"),
        ]
    )
    hit_i, size_i, hit_o, size_o = _LINES[seed]
    matches = ("HOLD", "ok\nHOLD\nend", "HOLD\n", "HOLD\nHOLD", "seal\nHOLD")
    misses = (None, " HOLD", "hold", "ON HOLD", "ok\nhold", "HOLD ", "ok\nHOLDING")
    actions = []
    for codes, hits, size in (("I", hit_i, size_i), ("ALR", hit_o, size_o)):
        for i in range(size):
            notes = matches if i < hits else misses
            actions.append((codes[i % len(codes)], notes[(i if i < hits else i - hits) % len(notes)]))
    rng.shuffle(actions)
    early, total = _CRATES[seed]
    # One pre-booking distraction. The remaining records alternate
    # between the first week (including both edges) and later arrivals.
    first = iter(_split(early, len(actions) // 2))
    later = iter(_split(total - early, (len(actions) - 1) // 2))
    for i, (code, note) in enumerate(actions):
        entity = 1 + i % 3
        booking = (0, 2, 5)[entity - 1]
        if i == 0:
            lag, crates = -1, 403
        elif i % 2:
            lag, crates = (0, 6, 3)[(i // 2) % 3], next(first)
        else:
            lag, crates = (7, 9)[(i // 2) % 2], next(later)
        quay = ("Spruce", "Sable", "Thistle")[(i // 3) % 3]
        entries.append((entity, booking + lag, code, crates, 7 * i - 17, note, quay))
    return parents, entries


def _rentals(seed):
    if seed:
        yield 1, 0, "S", 555, -403, "HOLD", "Atrium"
        below, total = _MINUTES[seed]
        # Equal pairs around each station's distinct mean and one
        # session exactly at that mean. All minutes remain integral.
        n = 4 if seed >= 6 else max(2, 2 * ((max(below, total - below) + 1999) // 2000))
        tied = 1 if total else 0
        low = _split(below, n)
        high = _split(total - below - 2 * tied, n)
        for i in range(n):
            station, mean = (("Forum", 31), ("Park", -18))[i % 2]
            margin = i + seed + 1
            yield i + 1, i, "HT"[i % 2], low[i], mean - margin, "HOLD ", station
            yield i + 1, i + 1, "RS"[i % 2], high[i], mean + margin, None, station
            if i < 2:
                yield 9, 6, "H", tied, mean, "HOLD", station
    yield 1, 14, "H", 725, -120, "HOLD", "Museum"


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    """Return visible rows and the matching raw installation commands."""
    _check(d in DOMAINS and seed in range(10))
    rng = Random(721_703 + d * 41 + seed)
    r = release(d)
    parents = []
    if d in PAIRED:
        parents, entries = _manifests(seed, rng)
    else:
        entries = _kilns(seed) if d == 38 else _rentals(seed)
    details = [
        (81 + i * 7, entity, _day(day), code, count, cents, note, area, is_flag(note, r.definition))
        for i, (entity, day, code, count, cents, note, area) in enumerate(entries)
    ]
    rng.shuffle(details)
    rng.shuffle(parents)
    _check(all(0 <= row[4] <= (1000 if seed < 6 else 2**63 - 1) for row in details))
    _check(all(row[3] in dict(r.states).values() for row in details))
    excluded = spec(d)["excluded"][-1]
    _check(any(row[7] == excluded for row in details))
    number = 5000 + 10 * d + seed
    if d in PAIRED:
        b = linked(d)
        rows = project(b, parents, details)
        parts = commands(b, parents, details, number)
    else:
        rows = (sorted(row for row in details if row[7] in r.permitted_areas),)
        parts = [
            install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
        ]
    _check(bool(rows[-1]) == bool(seed))
    return rows, parts
