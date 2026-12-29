"""Independent deterministic raw populations for the orchard and campus questions."""

from datetime import date, timedelta
from random import Random


def population(d: int, k: int) -> tuple[list[tuple], list[tuple]]:
    """Return parents and details before applying either location or parent scope."""
    if d not in (32, 33) or k not in range(4):
        raise ValueError((d, k))

    parents, details = [], []
    rng = Random(41081 + 7 * d + k)
    leap = date(2024, 2, 29)

    def course(cid, day, cents, campus):
        parents.append((cid, day, cents, campus))

    def event(key, entity, day, code, count, cents, note, location):
        flag = note == "HOLD" if d == 32 else note is None
        details.append((key, entity, day, code, count, cents, note, location, flag))

    if d == 32 and k == 0:
        event(3, 5, "2024-01-01", "D", 8, 41, None, "Fig")
        event(2, 5, "2024-01-01", "I", 1, -8, "HOLD", "Fig")
        event(5, 6, "2024-01-02", "H", 9, 0, "", "Datefield")

    elif d == 33 and k == 0:
        course(8, "2024-01-01", 201, "North")
        course(6, "2024-01-01", -15, "North")
        course(7, "2024-01-02", 123, "North")
        course(9, "2023-12-31", 1, "East")
        course(1, "2023-12-31", 888, "West")
        event(5, 1, "2024-01-01", "L", 5, 55, None, "Birch")
        event(8, 7, "2024-01-01", "L", 9, -99, "", "Oak")
        event(3, None, "2024-01-01", "R", 4, 12, "ok", "Pine")
        event(2, 42, "2024-01-02", "T", 2, 0, None, "Ash")

    elif d == 32 and k == 1:
        # Gaps of 14, 15, 14 and 15 days. Apple plot 17 has three
        # runs contributing 8, 0 (held), and 6. The hold is on an inspection.
        event(91, 17, "2024-02-15", "H", 11, 600, None, "Apple")
        event(20, 17, "2024-02-29", "D", 3, -100, "", "Apple")
        event(74, 17, "2024-03-15", "H", 6, 500, "", "Apple")
        event(12, 17, "2024-03-29", "I", 0, -200, "HOLD", "Apple")
        event(15, 17, "2024-04-13", "H", 3, -200, None, "Apple")
        event(21, 17, "2024-04-13", "H", 3, 130, "ok", "Apple")
        event(22, 17, "2024-04-13", "I", 1, 0, "", "Pear")
        event(53, 17, "2024-03-07", "I", 1, 15, "", "Pear")
        event(61, 17, "2024-03-07", "I", 0, 90, "HOLD", "Fig")
        event(62, 17, "2024-03-07", "D", 30, -700, None, "Fig")
        event(63, 17, "2024-03-08", "H", 25, 1400, "", "Datefield")

        # Exact 60% with the first harvest. The inspection precedes it.
        event(9, 23, "2024-02-15", "I", 0, -11, "", "Pear")
        event(10, 23, "2024-02-15", "H", 6, 11, None, "Pear")
        event(6, 23, "2024-02-16", "H", 4, -27, "", "Pear")
        event(29, 23, "2024-02-16", "D", 2, 0, "", "Pear")

        # Equal positive daily drops with different ending crate counts.
        event(77, 29, "2024-02-20", "H", 4, 300, None, "Apple")
        event(81, 29, "2024-02-21", "H", 4, 100, "", "Apple")
        event(80, 29, "2024-02-21", "D", 2, 0, None, "Apple")
        event(90, 29, "2024-02-22", "H", 4, -100, "", "Apple")
        event(89, 29, "2024-02-22", "I", 4, 0, "ok", "Apple")
        event(65, 31, "2024-02-22", "H", 0, 39, None, "Apple")
        event(52, 37, "2024-02-22", "D", 3, -40, "", "Plum")
        event(39, 38, "2024-02-15", "H", 5, -12, "HOLD", "Plum")
        event(33, 38, "2024-02-15", "H", 5, 54, "", "Plum")
        event(36, 38, "2024-02-15", "H", 5, -3, "", "Plum")

    elif d == 33 and k == 1:
        course(17, "2024-02-29", 101, "North")
        course(19, "2024-02-29", -101, "North")
        course(23, "2024-03-01", 8, "North")
        course(27, "2024-02-27", 301, "North")
        course(29, "2024-02-27", 302, "North")
        course(31, "2024-02-15", -1, "East")
        course(32, "2024-02-15", 0, "East")
        course(37, "2024-02-14", 17, "South")
        course(38, "2024-02-14", 25, "South")
        course(41, "2024-02-28", 300, "West")

        # Four distances 2,1,1,2. Equal attendance on the first date.
        # Tied null runs have different attendance and are separated by "".
        event(10, 17, "2024-02-27", "R", 8, -15, None, "Pine")
        event(19, 17, "2024-02-27", "L", 8, 31, None, "Pine")
        event(13, 17, "2024-02-28", "T", 1, -37, "", "Ash")
        event(22, 17, "2024-03-01", "R", 2, 21, None, "Birch")
        event(20, 17, "2024-03-01", "R", 5, -28, None, "Birch")
        event(43, 17, "2024-03-02", "L", 4, 61, "ok", "Pine")
        event(47, 17, "2024-03-02", "R", 6, 13, "", "Pine")
        event(41, 17, "2024-02-29", "L", 20, -501, None, "Oak")

        # Cross-course pairs in Pine at 0, 14 and 15 days from Feb 27.
        event(3, 19, "2024-02-27", "L", 12, 77, "", "Pine")
        event(6, 19, "2024-03-12", "R", 4, 11, None, "Pine")
        event(1, 19, "2024-03-13", "R", 5, 0, None, "Pine")
        event(2, 19, "2024-03-13", "T", 0, 11, "ok", "Birch")
        event(8, 23, "2024-03-13", "L", 0, 18, None, "Ash")
        event(17, 31, "2024-02-15", "T", 2, -11, None, "Birch")
        event(15, 31, "2024-02-15", "T", 0, 4, "", "Ash")
        event(33, 32, "2024-02-15", "L", 0, 79, "ok", "Pine")
        event(31, 37, "2024-02-14", "L", 3, 19, None, "Birch")
        event(37, 37, "2024-02-14", "R", 1, 0, None, "Birch")
        event(35, 41, "2024-02-29", "L", 23, -520, "", "Pine")
        event(36, 1111, "2024-02-27", "L", 10, 321, None, "Birch")
        event(49, None, "2024-02-28", "T", 8, -221, "", "Ash")

    elif d == 32 and k == 2:
        # Six versus seven days, a leap-day bridge and a year boundary.
        event(40, 2, "2023-12-26", "D", 2, 17, None, "Pear")
        event(45, 4, "2024-01-01", "I", 3, 2, "", "Plum")
        event(2, 2, "2024-01-02", "H", 5, -17, "", "Pear")
        event(10, 7, "2024-02-15", "H", 2, 4, None, "Plum")
        event(11, 7, "2024-02-29", "I", 0, 0, "", "Plum")
        event(3, 7, "2024-03-14", "D", 6, -4, None, "Plum")
        event(27, 7, "2024-03-29", "D", 2, -1, "HOLD", "Plum")
        event(4, 7, "2024-03-15", "H", 9, 85, "HOLD", "Fig")
        event(52, 7, "2024-04-01", "H", 0, -8, None, "Apple")
        event(54, 7, "2024-04-01", "I", 0, 8, "HOLD", "Apple")
        event(92, 3, "2025-01-01", "H", 0, 31, "", "Apple")
        event(7, 3, "2025-01-01", "H", 0, -31, "", "Pear")

    elif d == 33 and k == 2:
        for i in range(37):
            launch = leap + timedelta(days=(i % 5) - 2)
            course(2 * i + 1, launch.isoformat(), 3 * i - 53, ("East", "South", "North", "West")[i % 4])
        event(8, 1, "2024-02-12", "L", 0, 7, None, "Ash")
        event(2, 1, "2024-02-27", "L", 3, -22, None, "Birch")
        event(5, 1, "2024-02-27", "R", 0, 12, "", "Pine")
        event(3, 3, "2024-02-26", "T", 0, -12, None, "Ash")
        event(9, 3, "2024-02-27", "R", 0, 11, "", "Ash")
        event(7, 5, "2024-02-29", "R", 0, 0, None, "Birch")
        event(41, 9, "2024-03-01", "L", 2, 11, "ok", "Pine")
        event(36, 73, "2025-01-01", "T", 0, 0, None, "Pine")
        event(44, 71, "2024-02-29", "L", 12, 120, None, "Ash")
        event(21, 25, "2024-02-29", "T", 7, 111, None, "Oak")
        event(49, None, "2024-02-29", "R", 9, -120, "", "Birch")

    else:

        def day(offset):
            return (leap + timedelta(days=offset)).isoformat()

        if d == 33:
            for i in range(128):
                course(
                    3 * i + 1,
                    day(rng.randint(-9, 9)),
                    rng.randint(-600, 600),
                    rng.choice(("North", "North", "East", "East", "South", "West")),
                )

        for i in range(1140):
            if d == 32:
                entity = 3 * rng.randrange(47) + 1
                code = rng.choice("HHHIIIDD")
                area = rng.choice(
                    ("Apple", "Apple", "Pear", "Pear", "Plum", "Plum", "Apple", "Pear", "Fig", "Datefield")
                )
                offset = rng.choice((-62, -45, -29, -15, 0, 14, 29, 43, 59))
                offset += rng.choice((-2, -1, 0, 0, 0, 1, 2))
            else:
                entity = 3 * rng.randrange(96) + 1
                if i % 53 == 0:
                    entity = None if i % 2 else 10000 + i
                code = rng.choice("LLLTRRR")
                area = rng.choice(("Pine", "Pine", "Birch", "Birch", "Ash", "Ash", "Oak"))
                offset = rng.randint(-19, 19)
            count = rng.choice((0, 0, 1, 2, 3, 4, 4, 8, 11, 15))
            cents = rng.choice((0, 0, -11, 11, -25, 25, rng.randint(-250, 250)))
            note = rng.choice((None, None, None, "", "ok", "HOLD", "later"))
            event(i * 5 + 2, entity, day(offset), code, count, cents, note, area)

    rng.shuffle(parents)
    rng.shuffle(details)
    return parents, details
