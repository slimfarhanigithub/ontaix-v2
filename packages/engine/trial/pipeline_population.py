"""Independent synthetic activity histories for the three released business schemas."""

from datetime import date, timedelta
from random import Random

from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

_NOTES = (
    "HOLD",
    "check\nHOLD\nrepeat",
    None,
    "HOLD\r\n",
    "",
    " HOLD",
    "\t \t",
    "HOLD ",
    "hold",
    "\n",
    "operator's copy",
    "HOLD\n",
    "HOLDER",
)
_ROUTES = {
    51: ("SBTTRX", "STRTX", "SBRX"),
    52: ("QAPAC", "QAC", "QAPK"),
    53: ("VLDV", "VEWV", "DDLV"),
}
_STARTS = (
    date(2025, 5, 30),
    date(2024, 9, 27),
    date(2025, 12, 21),
    date(2024, 1, 29),
    date(2015, 12, 27),
    date(2023, 10, 1),
    date(2024, 6, 28),
    date(2023, 12, 29),
)


def _schedule(seed: int, j: int, business: int) -> list[int]:
    """Offsets from the snapshot origin, retaining repeated observations on one day."""
    shift = j * (business + 1)
    match seed:
        case 0:  # Few active entities around a weekend and month end.
            days = [0, 0, 2, 3, 10] if j < 2 else [1, 4, 11] if j == 2 else [j]
        case 1:  # Two bursts separated by a quiet fortnight.
            days = [0, 0, 0, 1, 2, 17, 17, 18, 19, 20][: 10 - j % 4]
        case 2:  # Daily shifts across the ISO year with occasional missed days.
            days = [0, 0] + [n for n in range(1, 23) if (n + j) % 6]
        case 3:  # Monthly revisits, including a leap-day catch-up.
            days = [0, 0, 2, 30, 31, 32, 60, 92][: 8 - j % 5]
        case 4:  # Separate work on Sundays, Mondays and the end of ISO week 53.
            days = [0, 0, 1, 7, 8, 14, 15][: 7 - j % 4]
        case 5:  # One long-running job alongside short histories.
            if j == 2:
                return [n // 3 + n // 15 * 7 for n in range(68 + business * 9)]
            days = [0, 0, 1, 5, 6, 7, 12][: 7 - j % 6]
        case 6:  # A few steady customers in a large cohort of one-off arrivals.
            days = [0, 0, 1, 8, 15, 22, 23, 24, 50] if j < 6 else [0] * (1 + j % 5 // 3)
        case 7:  # Comparable windows a year apart, with intervening visits.
            days = [0, 0, 1, 2, 3, 4, 5, 80, 182, 365, 366, 366, 367, 368, 369, 370, 371][: 17 - j % 5]
        case _:
            raise ValueError("Unknown fixture seed")
    if j == 1 and seed in (0, 2, 6):
        days = days[1:]
    return [shift % 9 + day for day in days]


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    """Return sorted scoped tables and the raw installation plans in dependency order."""
    release = binding(d)
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unknown fixture seed")
    event = release.detail if isinstance(release, RelatedRelease) else release
    business = DOMAINS.index(d)
    index = 7100 + business * len(SEEDS) + seed
    rng = Random(index)
    count = (5, 9, 10, 18, 22, 12, 41, 11)[seed] + business
    start = _STARTS[seed]
    block = index * 10_000
    keys = rng.sample(range(block, block + 1000), count + 3)
    ids = iter(rng.sample(range(block + 1000, block + 10_000), 250))
    sites = rng.sample(event.permitted_areas, len(event.permitted_areas))
    parents: list[tuple] = []
    details: list[tuple] = []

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

    # Two equal totals with different dates, statuses, number of rows and locations.
    # One history repeats an entire posting except for the unique event ID.
    size = 6 + business + seed
    fee = 100 * size + 7
    for j, key in enumerate(keys[:count]):
        offsets = _schedule(seed, j, business)
        if isinstance(release, RelatedRelease):
            wait = (0, 2, 7, 14, 1, 35, 6)[j % 7]
            opened = start + timedelta(days=offsets[0] - wait)
            budget = (fee, fee - 1, 0, -900, 5000, 7000)[j % 6]
            zone = release.permitted_zones[j % len(release.permitted_zones)]
            parents.append((key, opened.isoformat(), budget, zone))
        route = _ROUTES[d][j % 3]
        units_left, cents_left = size, fee
        for k, delta in enumerate(offsets):
            last = k == len(offsets) - 1
            if j < 2 and last:
                units, cents = units_left, cents_left
            elif j == 0 and k < 3:
                units, cents = (size, fee) if k < 2 else (-size, -fee)
            elif j == 1 and k == 0:
                units, cents = 0, 0
            else:
                units = rng.choice((-12, -3, 0, 1, 9, 17, 36, 90, 120))
                cents = rng.choice((units * 47, units * 101, 2499, -275, 0, 5000, rng.randrange(-730, 8100)))
            units_left -= units
            cents_left -= cents
            serial = max(0, len(details) - 1)
            note = _NOTES[serial % len(_NOTES)] if j < 5 else rng.choice(_NOTES)
            step = max(0, k - 1) if j == 0 else k
            status = route[-1] if last and k >= 2 else route[step % len(route)]
            site = sites[(j + (k // 2 if j % 3 else 0)) % len(sites)]
            record(key, start + timedelta(days=delta), status, units, cents, note, site)

    # Excluded activity on both an active entity and an otherwise empty one.
    idle, restricted, denied = keys[-3:]
    record(keys[0], start, _ROUTES[d][0][0], -840, 86127, "HOLD", "Remote")
    record(restricted, start, _ROUTES[d][1][0], 780, -36012, None, "Remote")
    if isinstance(release, RelatedRelease):
        parents.append((idle, start.isoformat(), 2900, release.permitted_zones[0]))
        parents.append((restricted, start.isoformat(), 0, release.permitted_zones[1]))
        parents.append((denied, start.isoformat(), 98612, "Overseas"))
        record(denied, start, "C", 370, 27013, None, sites[0])
        rng.shuffle(parents)
        rng.shuffle(details)
        return project(release, parents, details), commands(release, parents, details, index)
    rng.shuffle(details)
    visible = sorted(row for row in details if row[7] in event.permitted_areas)
    scope = scoped(event.fields[7], event.permitted_areas)
    return (visible,), [install(event.table, event.fields, TYPES, details, scope, index * 2)]
