"""Synthetic activity histories of the third multistage study for the three released business schemas.

Each population is built in two passes. `_calendar` gives every entity its day offsets from the
origin day of the population; `population` then writes one row per offset. The rows carry what a
calculation can trip over:

    entity 0      a posting, the same posting again on the same day, its reversal, and a last row
                  that closes the entity at a fixed net total
    entity 1      a row of zeros first, and a last row that closes at the same net total as
                  entity 0 over another number of rows
    every entity  a home place that it leaves on some rows; signed quantities and amounts
    the notes     every kind of note in turn, those that count as the flag and those that do not
    outside rows  a row at a place outside the release on entity 0 and on an entity with no other
                  row; for a release with parents, a parent without rows, a parent with that
                  outside row only, and a parent of a region outside the release with a row at a
                  permitted place
"""

from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

_BASE = 7500
_NOTES = (
    None,
    "HOLD",
    "HOLD ",
    "recheck\nHOLD\nagain",
    " \t",
    "Hold",
    "HOLD\n",
    "",
    "HOLDING",
    " HOLD",
    "\n",
    "HOLD\r\n",
    "second operator's copy",
)
# The states an entity passes through after the opening rows of a population, by business.
_ROUTES = {
    51: ("SBBTRX", "STX", "BRTRX", "SRRX"),
    52: ("QAC", "QAPPAC", "QK", "APAK"),
    53: ("VDV", "LEWV", "VWWL", "DEV"),
}
# The origin day and the number of entities of each population.
_ORIGINS = (
    date(2018, 12, 28),
    date(2024, 2, 26),
    date(2026, 12, 21),
    date(2021, 3, 30),
    date(2022, 6, 27),
    date(2019, 10, 7),
    date(2025, 2, 24),
    date(2022, 11, 30),
)
_ENTITIES = (5, 9, 10, 15, 19, 11, 44, 8)
_UNITS = (-22, -6, 0, 3, 7, 16, 33, 60, 110)
_WAITS = (0, 2, 0, 5, 11, 1, 19)
_OUTSIDE_AREA = "Depot"
_OUTSIDE_ZONE = "Highlands"


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    """Return sorted scoped tables and the raw installation plans in dependency order."""
    release = binding(d)
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unknown fixture seed")
    event = release.detail if isinstance(release, RelatedRelease) else release
    business = DOMAINS.index(d)
    index = _BASE + seed * len(DOMAINS) + business
    rng = Random(index)
    origin = _ORIGINS[seed]
    calendar = _calendar(seed, business)
    block = index * 10_000
    keys = rng.sample(range(block, block + 1000), len(calendar) + 3)
    ids = iter(rng.sample(range(block + 1000, block + 10_000), 250))
    sites = rng.sample(event.permitted_areas, len(event.permitted_areas))
    codes = [code for _, code in event.states]
    rng.shuffle(codes)
    size = 7 + 3 * business + seed
    fee = 120 * size + 17
    parents: list[tuple] = []
    details: list[tuple] = []
    written = 0

    def record(key, day, status, units, cents, note, site):
        details.append(
            (
                next(ids),
                key,
                day.isoformat(),
                status,
                units,
                cents,
                note,
                site,
                is_flag(note, event.definition),
            )
        )

    for j, (key, offsets) in enumerate(zip(keys, calendar, strict=False)):
        days = [origin + timedelta(days=n) for n in offsets]
        if isinstance(release, RelatedRelease):
            opened = days[0] - timedelta(days=_WAITS[j % len(_WAITS)])
            budget = (fee, 0, fee - 1, -480, 5600, fee, 9900)[j % 7]
            parents.append(
                (key, opened.isoformat(), budget, release.permitted_zones[j % len(release.permitted_zones)])
            )
        route = _ROUTES[d][j % len(_ROUTES[d])]
        home = j % len(sites)
        units_left, cents_left = size, fee
        for k, day in enumerate(days):
            if j == 0 and k == 1:
                # The same posting a second time: every value of the row before, on the same day.
                record(key, day, *details[-1][3:8])
                units_left -= size
                cents_left -= fee
                continue
            last = k == len(days) - 1
            if j < 2 and last:
                units, cents = units_left, cents_left
            elif j == 0:
                units, cents = (size, fee) if k == 0 else (-size, -fee) if k == 2 else _values(rng)
            elif j == 1 and k == 0:
                units, cents = 0, 0
            else:
                units, cents = _values(rng)
            units_left -= units
            cents_left -= cents
            # The opening rows of a population walk through every state of the release.
            status = codes[written] if written < len(codes) else route[k % len(route)]
            moved = k // 2 if j % 2 == 0 else k // 3
            site = sites[(home + moved) % len(sites)]
            record(key, day, status, units, cents, _NOTES[written % len(_NOTES)], site)
            written += 1

    idle, restricted, denied = keys[-3:]
    first = date.fromisoformat(details[0][2])
    record(keys[0], first, _ROUTES[d][1][0], -730, 65219, "HOLD", _OUTSIDE_AREA)
    record(restricted, origin + timedelta(days=1), _ROUTES[d][2][0], 520, -41803, None, _OUTSIDE_AREA)
    if isinstance(release, RelatedRelease):
        parents.append((idle, origin.isoformat(), 2700, release.permitted_zones[2]))
        parents.append((restricted, origin.isoformat(), 0, release.permitted_zones[3]))
        parents.append((denied, origin.isoformat(), 76093, _OUTSIDE_ZONE))
        record(denied, origin + timedelta(days=2), _ROUTES[d][0][-1], 310, 28411, None, sites[-1])
        rng.shuffle(parents)
        rng.shuffle(details)
        return project(release, parents, details), commands(release, parents, details, index)
    rng.shuffle(details)
    visible = sorted(row for row in details if row[7] in event.permitted_areas)
    scope = scoped(event.fields[7], event.permitted_areas)
    return (visible,), [install(event.table, event.fields, TYPES, details, scope, index * 2)]


def _values(rng: Random) -> tuple[int, int]:
    """A signed quantity and an amount that follows it, a fixed fee, nothing or a free amount."""
    units = rng.choice(_UNITS)
    cents = rng.choice((units * 41, units * 89, 2499, -275, 0, 5200, rng.randrange(-540, 8300)))
    return units, cents


def _calendar(seed: int, business: int) -> list[list[int]]:
    """The day offsets of every entity of a population, a day repeated for each row on it.

    Entity 0 always starts with three rows on one day, and entity 1 has another number of rows
    than entity 0.
    """
    count = _ENTITIES[seed] + business
    out: list[list[int]] = []
    for j in range(count):
        match seed:
            case 0:  # A handful of rows around a year end.
                days = ([0, 0, 0, 3], [1, 3, 4], [2, 2, 5], [4, 6], [7, 8])[j] if j < 5 else [j + 4]
            case 1:  # A working week that holds a leap day, and a late return.
                days = [0, 0, 0, 3, 4, 10][: 6 - j % 3]
            case 2:  # Daily rows across the last week of a year of 53 weeks, with days off.
                rows = 21 - business - (j == 1)
                days = [0, 0, 0] + [n for n in range(1, 40) if (n + j) % 5][: rows - 3]
            case 3:  # Month-end visits over two quarter ends.
                days = [0, 0, 0, 31, 61, 92, 122][: 7 - j % 4]
            case 4:  # Fortnightly shifts with one back-to-back pair.
                days = [0, 0, 0, 14, 28, 29, 42][: 7 - j % 3]
            case 5:  # One entity with a long history beside short ones.
                if j == 2:
                    days = [n // 2 + n // 10 * 4 for n in range(64 + business * 6)]
                else:
                    days = [0, 0, 0, 1, 5, 8, 12][: 7 - j % 5]
            case 6:  # A few regulars among many entities seen once or twice.
                days = [0, 0, 0, 3, 10, 17, 24, 31][: 8 - j % 2] if j < 5 else [0, 5][: 1 + j % 7 // 5]
            case _:  # Returns a year and two years after the first visit.
                days = [0, 0, 0, 2, 31, 32, 200, 365, 366, 400, 731, 733][: 12 - j % 4]
        shift = j * (business + 3) % 7
        out.append([shift + day for day in days])
    return out
