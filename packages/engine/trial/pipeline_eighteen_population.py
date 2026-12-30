"""Synthetic activity histories of the fourteenth multistage study for the three releases 84 to 86.

A population depends on the business and the seed and nothing else. It is built in two passes.
`_calendar` gives every entity its day offsets from the origin day of the population;
`population` then writes one row per offset. The rows carry what a calculation can trip over:

    opening rows  every status at every place of the release, before the entities follow their
                  routes, so that no pair of a status and a place is empty
    entity 0      a posting, the same posting again on the same day, its reversal, and a last row
                  that closes the entity at a fixed net total
    entity 1      a row of zeros first, and a last row that closes at the same net total as
                  entity 0 over another number of rows
    every entity  a home place that it leaves on some rows; signed quantities and amounts
    the notes     every kind of note in turn: absent, empty, white space, the marker, the marker
                  on a line of its own, and notes that differ from it by case, white space or
                  more letters
    outside rows  a row at a place outside the release on entity 0 and on an entity with no other
                  row; for a release with parents, a parent without rows, a parent with that
                  outside row only, and a parent of a region outside the release with a row at a
                  permitted place
    every year    a group of yearly entities with one to three rows of every status at every
                  place in each year of `YEARS`, each row on a day of the year and of an entity
                  drawn at random, so that a filter on a year, a place and a status meets rows in
                  every population, and counts and totals differ from place to place; their parent
                  amounts spread over a wide range, with ties
"""

from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.related import RelatedRelease
from trial.pipeline_eighteen_fixtures import DOMAINS, SEEDS, binding
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

_BASE = 9700
# The years every population holds rows in, and the span the authoring brief states.
YEARS = tuple(range(2019, 2027))
_NOTES = (
    None,
    "HOLD",
    "",
    "HOLD ",
    "check\nHOLD\nlater",
    " ",
    "hold",
    "\nHOLD",
    "\t",
    " HOLD",
    "HOLD\n",
    " \t",
    "Hold",
    "HOLDING",
    "\n",
    "HOLD\r\n",
    "noted on the run sheet",
)
# The stride through the notes, prime to their number, so that every note comes in turn.
_STRIDE = 3
# The states an entity passes through after the opening rows of a population, by business.
_ROUTES = {
    84: ("PSSO", "SOU", "PRUUO", "OSP"),
    85: ("QED", "QEEDC", "QJ", "EDCD"),
    86: ("AWD", "WAL", "AFWDL", "DAW"),
}
# The origin day and the number of entities of each population.
_ORIGINS = (
    date(2020, 12, 28),
    date(2020, 2, 17),
    date(2020, 12, 17),
    date(2025, 11, 30),
    date(2023, 3, 20),
    date(2025, 1, 13),
    date(2026, 10, 5),
    date(2021, 6, 14),
)
_ENTITIES = (10, 9, 9, 12, 13, 10, 44, 9)
_UNITS = (-13, -7, 0, 5, 9, 16, 25, 30, 51, 77)
_WAITS = (0, 6, 0, 3, 5, 1, 14)
_DEPOSITS = (0, -730, 6900, 13500)
# The number of yearly entities that share the rows of every year, before the business adds its own.
_YEARLY = 12
_OUTSIDE_AREA = "Foyerside"
_OUTSIDE_ZONE = "Farbrook"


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
    yearly = _YEARLY + 2 * business
    block = index * 10_000
    keys = rng.sample(range(block, block + 1000), len(calendar) + yearly + 3)
    rows = sum(map(len, calendar)) + 3 * len(YEARS) * len(event.states) * len(event.permitted_areas) + 3
    ids = iter(rng.sample(range(block + 1000, block + 10_000), rows))
    sites = rng.sample(event.permitted_areas, len(event.permitted_areas))
    codes = [code for _, code in event.states]
    pairs = [(code, site) for code in codes for site in sites]
    rng.shuffle(pairs)
    size = 12 + 3 * business + seed
    fee = 133 * size + 43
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
            deposit = (fee, *_DEPOSITS, fee, fee + 1)[j % 7]
            zone = release.permitted_zones[j % len(release.permitted_zones)]
            parents.append((key, opened.isoformat(), deposit, zone))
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
            if written < len(pairs):
                status, site = pairs[written]
            else:
                moved = k // 2 if j % 2 == 0 else k // 3
                status, site = route[k % len(route)], sites[(home + moved) % len(sites)]
            record(key, day, status, units, cents, _NOTES[written * _STRIDE % len(_NOTES)], site)
            written += 1

    # Every year: one to three rows of every status at every place, each on a day of the year and
    # of a yearly entity drawn at random.
    seasonal = keys[len(calendar) : len(calendar) + yearly]
    for j, key in enumerate(seasonal):
        if isinstance(release, RelatedRelease):
            # Parent amounts over a wide range, and in one case of three a fixed amount of the release.
            wide = rng.randrange(-3000, 32000)
            deposit = rng.choice((fee, *_DEPOSITS)) if rng.randrange(3) == 0 else wide
            zone = release.permitted_zones[j % len(release.permitted_zones)]
            parents.append((key, date(YEARS[0], 1, 1).isoformat(), deposit, zone))
    for year in YEARS:
        start, length = date(year, 1, 1), (date(year + 1, 1, 1) - date(year, 1, 1)).days
        for status, site in rng.sample(pairs, len(pairs)):
            for _ in range(1 + rng.randrange(3)):
                day = start + timedelta(days=rng.randrange(length))
                units, cents = _values(rng)
                note = _NOTES[written * _STRIDE % len(_NOTES)]
                record(rng.choice(seasonal), day, status, units, cents, note, site)
                written += 1

    idle, restricted, denied = keys[-3:]
    first = date.fromisoformat(details[0][2])
    record(keys[0], first, _ROUTES[d][1][0], -515, 57470, "HOLD", _OUTSIDE_AREA)
    record(restricted, origin + timedelta(days=1), _ROUTES[d][2][0], 375, -36947, None, _OUTSIDE_AREA)
    if isinstance(release, RelatedRelease):
        zones = release.permitted_zones
        parents.append((idle, origin.isoformat(), 4100, zones[2 % len(zones)]))
        parents.append((restricted, origin.isoformat(), 0, zones[3 % len(zones)]))
        parents.append((denied, origin.isoformat(), 79123, _OUTSIDE_ZONE))
        record(denied, origin + timedelta(days=2), _ROUTES[d][0][-1], 245, 30859, None, sites[-1])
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
    cents = rng.choice((units * 29, units * 117, 2650, -315, 0, 3950, rng.randrange(-580, 9500)))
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
            case 0:  # A handful of rows on each side of a year end.
                days = (
                    ([0, 0, 0, 4], [1, 2, 5], [2, 3, 3, 6], [3, 7], [5, 6])[j]
                    if j < 5
                    else [j + 3, j + 4, j + 6]
                )
            case 1:  # A working week that holds a leap day, and a late return.
                days = [0, 0, 0, 1, 5, 12][: 6 - j % 3]
            case 2:  # Daily rows across the last week of a year of 53 weeks, with days off.
                rows = 22 - business - (j == 1)
                days = [0, 0, 0] + [n for n in range(1, 45) if (n + j) % 6][: rows - 3]
            case 3:  # Month-end visits over two quarter ends.
                days = [0, 0, 0, 31, 62, 90, 121, 151][: 8 - j % 4]
            case 4:  # Fortnightly shifts with one back-to-back pair.
                days = [0, 0, 0, 14, 15, 28, 42, 56][: 8 - j % 3]
            case 5:  # One entity with a long history beside short ones.
                if j == 3:
                    days = [n // 2 + n // 8 * 3 for n in range(70 + business * 5)]
                else:
                    days = [0, 0, 0, 2, 6, 9, 13][: 7 - j % 5]
            case 6:  # A few regulars among many entities seen once or twice.
                days = [0, 0, 0, 4, 11, 18, 25, 32][: 8 - j % 2] if j < 4 else [0, 6][: 1 + j % 5 // 4]
            case _:  # Returns a year and two years after the first visit.
                days = [0, 0, 0, 3, 30, 31, 190, 366, 367, 420, 731, 735][: 12 - j % 4]
        shift = j * (business + 2) % 6
        out.append([shift + day for day in days])
    return out
