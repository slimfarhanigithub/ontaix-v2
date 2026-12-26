"""Reproducible parcel histories for line matching, rounding and date windows."""

from datetime import date, timedelta
from random import Random

_HUBS = ("River Gate", "Oriole", "Hazel", "Beacon")
_LINES = ("HOLD", "HOLD\ncheck", "a\nHOLD", "a\nHOLD\nb", "\nHOLD\nHOLD\n")
_NEAR = ("HOLDING", "ON HOLD", "hold", " HOLD", "HOLD ", "HOLD\r\nscan", "", None)

# Number of collected parcels and number assigned a separate HOLD site.
# The two adjacent pairs straddle half-percent boundaries.
_COHORTS = (
    (0, 0),
    (0, 0),
    (8, 1),
    (40, 37),
    (200, 29),
    (201, 1),
    (199, 1),
    (203, 68),
    (197, 66),
    (269, 39),
    (207, 148),
)


def population(seed: int) -> list[tuple]:
    if not 0 <= seed < len(_COHORTS):
        raise ValueError("seed must be in 0..10")
    if seed == 0:
        return []

    rng = Random(4000 + seed)
    count, separate = _COHORTS[seed]
    ids = rng.sample(range(10001, 99000), count + 3)
    x, y, z = ids[-3:]  # Never collected.
    busy, split, quiet, audit = _HUBS[seed % 4 :] + _HUBS[: seed % 4]
    origin = date(2024, 2, 28) if seed % 2 else date(2024, 12, 31)
    events = []

    def add(parcel, hub, day, code, pieces, cents, note=None):
        stamp = (origin + timedelta(days=day)).isoformat()
        line = note is not None and "HOLD" in note.split("\n")
        events.append((len(events) + 1, parcel, stamp, code, pieces, cents, note, hub, line))

    # Every date ties at both sites. Include multiple adjustments on the first date.
    add(x, audit, -4, "I", 2, -13 * seed, "HOLD")
    add(y, audit, -4, "I", 4, 17)
    add(z, audit, 9, "I", 58, 1172, "HOLDING")
    add(y, quiet, -5, "L", 0, 1100)
    add(z, quiet, -5, "R", 9, -211)
    add(y, quiet, -5, "I", 1, 39)
    add(x, quiet, 4, "R", 29, 812, "HOLD")

    # A missing middle day and a later competing peak. Days -1 and 3
    # put large adjustments immediately outside the earlier interval.
    add(x, split, -1, "I", 91, -1259)
    add(y, split, 0, "L", 9, 300)
    add(z, split, 0, "L", 6, -52)
    add(y, split, 0, "R", 4, 234)
    add(x, split, 2, "L", 8, 13, "HOLD")
    add(z, split, 2, "I", 0, -117)
    add(y, split, 3, "R", 88, 2476)
    add(x, split, 10, "L", (22, 23, 24)[seed % 3], 452)
    add(z, split, 10, "I", 4, 389)

    days = (0, 1, 2, 3, 4, 5) if seed % 2 else (0, 2, 6, 9, 10, 23, 44, 45, 80)
    for day in days:
        add(x, busy, day, "L", rng.randrange(1, 10), 95)
        add(y, busy, day, "I", rng.randrange(10), rng.randint(-550, 550))
        add(z, busy, day, "R", rng.randrange(10), rng.randint(-550, 550))

    for i, parcel in enumerate(ids[:count]):
        home, away = (quiet, busy) if (i + seed) % 4 == 1 else (busy, quiet)
        day = rng.choice(days)
        units = rng.randrange(1, 8) if home == busy else 0
        note = "HOLD" if i % 7 == 0 else rng.choice(_NEAR)
        add(parcel, home, day, "C", units, rng.randint(-100, 100), note)
        if i < 5:
            add(parcel, home, day, "C", units, 0)  # Repeat scans on the same day.

        if i < separate:
            code = "ILR"[(i + seed) % 3]
            pieces = 0 if away == quiet and code == "L" else rng.randrange(1, 9)
            add(parcel, away, rng.choice(days), code, pieces, rng.randint(-90, 90), _LINES[i % len(_LINES)])
            if 0 < i <= 3:
                add(parcel, audit, 17, "I", 2, 38, "a\nHOLD")
        elif i < separate + len(_NEAR):
            add(parcel, audit, day, "I", 2, -12, _NEAR[i - separate])
            # A HOLD before or after a collection at the same second site.
            if i - separate < 2:
                add(parcel, away, day, "I", 4, 174, "HOLD")
                add(parcel, away, day + (1 if i == separate else -1), "C", 0, 0)

    rng.shuffle(events)
    return events
