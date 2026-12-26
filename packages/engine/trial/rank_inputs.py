"""Development fixtures for reporting a different measure after selecting winners."""

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.integer_requests import DOMAINS, PAIRED, linked, release, spec
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

# Adjacent fractions (n - 1)/(2n - 1) and n/(2n + 1) have cross-products
# exactly one unit apart. Seed 5 needs exact arithmetic beyond BIGINT
# to compare them, although every individual sum fits in a BIGINT.
_N = 100_000_000_000_000_000


def _kilns(seed):
    # Each step specifies its lot, stage, tiles, variance, log and kiln.
    cases = (
        (),
        (
            (1, "R", 0, 105, None, "Alto"),
            (2, "F", 0, -24, "dry", "Violet"),
        ),
        (
            (1, "R", 3, 915, None, "Violet"),
            (2, "D", 6, 12, "ok", "Violet"),
            (2, "R", 4, 51, "bad", "Snow"),
            (3, "G", 8, 41, "", "Snow"),
            (3, "R", 2, 73, "check", "Indigo"),
            (3, "W", 4, -602, "redo", "Indigo"),
            (1, "R", 1, 21, "bad", "Alto"),
            (4, "F", 2, -48, "done", "Alto"),
            (4, "D", 0, -9, "\t ", "Alto"),
        ),
        (
            (1, "D", 0, -721, "ok", "Alto"),
            (1, "F", 17, -56, "ok", "Violet"),
            (2, "W", 8, 7, None, "Snow"),
            (2, "G", 15, 11, "\t", "Snow"),
        ),
        (
            (1, "R", 332, -73, "mark", "Indigo"),
            (2, "G", 665, 415, "glaze", "Indigo"),
            (1, "R", 201, 140, None, "Violet"),
            (3, "R", 132, -11, "bad", "Violet"),
            (2, "W", 667, -313, "redo", "Violet"),
            (4, "F", 0, 7, "done", "Violet"),
            (3, "R", 479, 82, None, "Alto"),
            (2, "D", 997, 23, "ok", "Alto"),
        ),
        (
            (1, "R", _N - 1, 616, "fault", "Alto"),
            (2, "D", _N, 30, "ok", "Alto"),
            (3, "R", _N, -903, "\t", "Snow"),
            (4, "W", _N + 1, 55, "redo", "Snow"),
        ),
    )
    return [*cases[seed], (3, "R", 991, 815, "hidden", "Cobalt")]


def _day(offset):
    return (date(2029, 12, 27) + timedelta(days=offset)).isoformat()


def _manifests(seed):
    # Parents 1 and 2 have equal retainers. Parent 6 has only a hidden
    # entry and parent 7 has none. Large crate counts predate booking.
    parents = [(91, _day(0), -561, "Western")]
    if seed:
        districts = ("Canal", "Delta", "North Shore", "Upland")
        for key, cents in enumerate((41, 41, -103, 17, -73, 711, 938), 1):
            parents.append((key, _day(20 if seed == 5 else key), cents, districts[key % 4]))

    # Each quay lists (consignment, crates) once per entry. Repeated
    # keys require grouping before ranking. Only participants can tie at zero.
    cases = (
        (),
        (("Spruce", [(1, 0), (2, 0)]),),
        (
            ("Sable", [(1, 3), (2, 9), (1, 6)]),
            ("Spruce", [(1, 11), (3, 8), (3, 3)]),
            ("Thistle", [(2, 0), (3, 0), (4, 0)]),
        ),
        (
            ("Sable", [(1, 19), (3, 11), (3, 10)]),
            ("Thistle", [(2, 27), (3, 31), (5, 28)]),
        ),
        (
            ("Sable", [(1, 5), (1, 3), (2, 7), (4, 8)]),
            ("Spruce", [(4, 3), (5, 4), (5, 4), (3, 7)]),
            ("Thistle", [(2, 6), (3, 5), (4, 2), (4, 3)]),
        ),
        (
            ("Sable", [(3, _N), (2, _N), (2, 1)]),
            ("Spruce", [(3, _N - 1), (4, _N), (5, _N - 3), (5, 3)]),
            ("Thistle", [(4, _N), (3, _N - 1)]),
        ),
    )
    entries: list[tuple[int, str, int, int, str | None, str]] = [
        (91, "L", 982, -784, "HOLD", "Spruce"),
        (92, "I", 993, 821, "ok", "Sable"),
        (6 if seed else 91, "A", 988, 123, "HOLD", "Calder"),
    ]
    for quay, records in cases[seed]:
        for i, (key, units) in enumerate(records):
            note = (None, "seal\nHOLD", "HOLD ", "ok")[i % 4]
            entries.append((key, "ARIL"[i % 4], units, 17 * i - 21, note, quay))
    return parents, entries


def _rentals(seed):
    cases = (
        (),
        (
            (1, "H", 0, 913, None, "Atrium"),
            (2, "H", 18, 826, "HOLD", "Park"),
            (1, "R", 2, -310, "ok", "Atrium"),
            (2, "R", 2, 220, "HOLD", "Park"),
        ),
        (
            (1, "H", 6, -3, "ok", "Park"),
            (2, "H", 4, -2, " HOLD", "Market"),
            (2, "H", 8, -8, None, "Atrium"),
            (3, "H", 0, 4, "HOLD\n", "Atrium"),
            (3, "R", 1, 52, "ok", "Park"),
            (4, "R", 3, 29, None, "Market"),
            (4, "R", 5, 23, "ok", "Atrium"),
            (4, "R", 7, -70, "HOLD", "Atrium"),
        ),
        (
            (1, "H", 3, 74, "HOLD ", "Old Mill"),
            (1, "S", 9, 277, None, "Old Mill"),
            (2, "H", 5, 11, "ok", "Forum"),
            (2, "R", 3, -107, "HOLD", "Forum"),
            (2, "R", 2, 281, None, "Park"),
        ),
        (
            (1, "H", 997, -332, None, "Park"),
            (2, "H", 1000, -333, "ok", "Forum"),
            (3, "H", 10, 801, "HOLD", "Forum"),
            (2, "H", 0, 910, None, "Atrium"),
            (4, "H", 1, -3, "hold", "Old Mill"),
            (4, "R", 4, 90, "HOLD", "Park"),
            (1, "R", 7, -13, "checked", "Park"),
            (2, "R", 3, -557, None, "Forum"),
            (5, "T", 10, -183, None, "Park"),
        ),
        (
            (1, "H", 2 * _N + 1, -_N, "HOLDING", "Atrium"),
            (2, "H", 2 * _N - 1, 1 - _N, None, "Old Mill"),
            (1, "R", 1, -71, None, "Atrium"),
            (2, "R", 2, 338, "HOLD", "Old Mill"),
            (2, "R", 5, 15, None, "Old Mill"),
        ),
    )
    return [
        *cases[seed],
        (7, "H", 1, 998, None, "Museum"),
        (7, "R", 2, -534, "HOLD", "Museum"),
    ]


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    """Return scoped rows and installation commands for one development input."""
    _check(d in DOMAINS and seed in range(6))
    r = release(d)
    parents = []
    if d in PAIRED:
        parents, entries = _manifests(seed)
    else:
        entries = _kilns(seed) if d == 38 else _rentals(seed)
    details = [
        (17 + 3 * i, key, _day(i), code, count, cents, note, area, is_flag(note, r.definition))
        for i, (key, code, count, cents, note, area) in enumerate(entries)
    ]
    number = 7000 + d * 10 + seed
    rng = Random(number)
    rng.shuffle(parents)
    rng.shuffle(details)

    excluded = spec(d)["excluded"]
    _check(0 < len(details) <= 420 and len({row[0] for row in details}) == len(details))
    _check(any(row[7] == excluded[-1] for row in details))
    for key, entity, day, code, count, cents, note, area, flag in details:
        _check(all(type(v) is int and 0 < v < 2**63 for v in (key, entity)))
        _check(date.fromisoformat(day).isoformat() == day and code in dict(r.states).values())
        _check(type(count) is type(cents) is int and 0 <= count < 2**63 and abs(cents) < 2**63)
        _check(area in r.permitted_areas or area == excluded[-1])
        _check((note is None or type(note) is str) and flag is is_flag(note, r.definition))
    _check(sum(row[4] for row in details) < 2**63 and sum(abs(row[5]) for row in details) < 2**63)
    if d in PAIRED:
        b = linked(d)
        for key, day, cents, district in parents:
            _check(type(key) is int and 0 < key < 2**63 and date.fromisoformat(day).isoformat() == day)
            _check(type(cents) is int and abs(cents) < 2**63)
            _check(district in b.permitted_zones or district == excluded[0])
        hidden = {p[0] for p in parents if p[3] == excluded[0]}
        all_ids = {p[0] for p in parents}
        refs = {row[1] for row in details if row[7] in r.permitted_areas}
        _check(bool(hidden & refs) and bool(refs - all_ids))
        rows = project(b, parents, details)
        parts = commands(b, parents, details, number)
    else:
        rows = (sorted(row for row in details if row[7] in r.permitted_areas),)
        parts = [
            install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
        ]
    _check(bool(rows[-1]) == bool(seed))
    return rows, parts
