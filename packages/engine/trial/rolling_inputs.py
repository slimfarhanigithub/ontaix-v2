"""Deterministic raw transactions for rolling calendar windows."""

from datetime import date, timedelta
from random import Random

EXTRA = tuple(range(190, 202))
_SOURCES = {
    34: (("River Gate", "Oriole", "Hazel", "Beacon"), "LCIR"),
    36: (("Heather", "Moss", "Flint"), "SAR"),
    40: (("Atrium", "Forum", "Market", "Old Mill", "Park"), "HSRT"),
}


def population(d: int, s: int) -> list[tuple]:
    if s not in EXTRA:
        raise ValueError(f"Unknown seed {s}")
    sites, codes = _SOURCES[d]
    random = Random(1000 * d + s)
    anchor = date(2024, 1, 1) if s % 2 else date(2024, 2, 29)
    rows = []

    def add(site, entity, offset, code, quantity, cents):
        day = (anchor + timedelta(days=offset)).isoformat()
        rows.append((1001 + 3 * len(rows), entity, day, code, quantity, cents, None, site, False))

    for code in codes:
        add("Hidden", 101, 0, code, 900_001, 999_999)

    if s == 191:
        add(sites[0], 101, 0, codes[0], 1, -1)
    elif s == 192:
        for i, site in enumerate(sites):
            code = codes[i % len(codes)]
            add(site, 101 + i, -1, code, 0, 0)
            add(site, 101 + i, 0, code, 0, 507)
            add(site, 101 + i, 0, code, 0, -507)
            add(site, 101 + i, 1, code, 0, -1)
    elif s in (193, 194):
        # Two isolated days per site. Rotate which code has an extra copy.
        for i, site in enumerate(sites):
            extra_day = -8 if i % 2 else 0
            for j, code in enumerate(codes):
                for day in (-8, 0):
                    add(site, 101 + i, day, code, 5 + j, 109 + j)
                if j == i % len(codes):
                    add(site, 101 + i, extra_day, code, 5 + j, 109 + j)
                elif s == 194:
                    add(site, 101 + i, -8 - extra_day, code, 1, 1)
    elif s == 195:
        for i, site in enumerate(sites):
            for j, code in enumerate(codes):
                if j == i % len(codes):
                    for day in range(-5, 3):
                        add(site, 101 + i, day, code, day + 6, 301 + day)
                else:
                    for day, units in ((-6, 40), (0, 17), (1, 18), (10, 54)):
                        add(site, 101 + i, day, code, units, 101 * units)
    elif s >= 196:
        size = (16, 34, 72, 135, 238, 370)[s - 196]
        offsets = (-12, -9, -8, -7, -6, -5, -3, -1, 0, 1, 2, 3, 6, 7, 8, 9, 14)
        for _ in range(size):
            i = random.randrange(len(sites))
            entity = random.choice((101, 102, 110 + i, 200 + random.randrange(9)))
            units = random.choice((0, 0, 1, 2, 3, 7, random.randrange(200)))
            cents = random.choice((-777, -101, -1, 0, 1, 101, 777, random.randint(-51_075, 51_075)))
            add(sites[i], entity, random.choice(offsets), random.choice(codes), units, cents)

    random.shuffle(rows)
    return rows
