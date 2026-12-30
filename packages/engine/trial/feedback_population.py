"""Additional synthetic event histories written independently of all model proposals."""

from datetime import date, timedelta
from random import Random


def population(domain: int, k: int) -> list[tuple]:
    if domain not in (26, 27) or k not in range(4):
        raise ValueError((domain, k))
    svc = domain == 26
    areas = ("Cedar", "Delta", "Vale") if svc else ("Pavilion", "Meadow", "Loft")
    start = (date(2024, 2, 28), date(2024, 12, 30), date(2026, 1, 30), date(2027, 3, 26))[k]
    rng = Random(107527 * domain + 631 * k)
    base = (10 * domain + k) * 10000
    ids = rng.sample(range(base, base + 10000), 120)
    rows = []

    def add(parent, day, status, units, cents, note, area):
        flag = note == "HOLD" if svc else note is None
        when = (start + timedelta(days=day)).isoformat()
        rows.append((ids.pop(), base + parent, when, status, units, cents, note, areas[area], flag))

    if svc:
        for i in range((1, 4, 2, 6)[k]):
            add(i, i, "D", 10 + i, -200, "HOLD", 0)
            day = 40 + i if i <= k else i + 1
            add(i, day, "R", 40, 200 + i - k, "HOLD", 0)
        add(8, 38, "D", 29, -250, None, 0)
        add(8, 39, "C", 0, -350, "HOLD", 0)
        add(8, 39, "R", 90, 600, "HOLD ", 0)
        add(9, 39, "R", 91, 7200, "hold", 1)
        add(9, 45, "R", 30, 4200, " ", 1)
        add(9, 45, "D", 1, -1, "", 1)
    else:
        for i in range((2, 5, 1, 3)[k]):
            for a in range(3):
                note = "10% + 5%" if 3 * i + a < (4, 1, 2, 7)[k] else ("gate", "", None)[a]
                add(35 + 3 * i + a, i, "S", a + 1, 1500 * (a + 1), note, a)
        for action, net, note in (
            ("S", 3000, None),
            ("S", 3000, " "),
            ("R", -3000, ""),
            ("R", -3000, "100%"),
            ("E", -225, None),
        ):
            add(8, 7, action, 2, net, note, 2)
        add(9, 7, "S", 3, 5400, "", 0)
        add(9, 7, "E", 1, -175, "50% credit", 1)
        add(9, 8, "E", 2, 0, "seat change", 1)
        add(9, 8, "R", 1, 100, "correction", 1)

    notes = (None, "", " ", "O'Brien", "review", "HOLD ", "hold", "HOLD")
    for p in range(10, (16, 20, 23, 26)[k]):
        first = rng.randrange(10, 25)
        for j in range(rng.randint(1, (4, 5, 4, 6)[k])):
            day = first + rng.choice(((0, 0, 1), (0, 3, 9), (0, 1, 2, 7), (0, 0, 0, 6, 7, 8))[k])
            note = rng.choice(notes)
            if svc:
                a = p % 3
                if a == 0 and j == 0 and note == "HOLD":
                    note = None
                s = rng.choice(("DRRC", "DDCR", "RCCD", "RRDDC")[k])
                units = rng.choice((0, 1, 29, 30, 60, 90, 91, 125))
                cents = rng.choice((-1250, -1, 0, 50 * units, 80 * units)) if s != "C" else -250
            else:
                a = (day + rng.randrange(2)) % 3
                s = rng.choice(("SSER", "SERR", "SSEE", "SSSER")[k])
                units = rng.randint(1, 7)
                refund = 50 if p % 4 == 2 else -1500 * units
                cents = {"S": 1500 * units, "R": refund, "E": rng.choice((-250, 0, 500))}[s]
            add(p, day, s, units, cents, note, a)
    return sorted(rows)
