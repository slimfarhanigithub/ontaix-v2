"""Raw consignment rows for supplemental populations 130 through 141."""

from datetime import date, timedelta
from random import Random

_DISTRICTS = ("Canal", "Delta", "North Shore", "Upland")
_QUAYS = ("Sable", "Spruce", "Thistle")
_MATCHES = ("HOLD", "HOLD\nHOLD", "dock 2\nHOLD\nchecked", "HOLD\n", "\nHOLD")
_OTHER = (None, "", " \t", "hold", "ON HOLD", "HOLD ", "\tHOLD", "HOLD\r\nclear")
_DATES = (date(2024, 2, 26), date(2025, 12, 29), date(2026, 3, 30))


def population(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Return fresh parent and detail lists, with all inaccessible rows intact."""
    if seed not in range(130, 142):
        raise ValueError("expected a consignment seed in 130..141")
    rng = Random(seed)
    anchor = _DATES[seed % len(_DATES)]
    core, dock, hill = rng.sample(_DISTRICTS, 3)
    east, west, south = rng.sample(_QUAYS, 3)
    parents, entries = [], []
    bookings = {}
    offset = seed * 10_000
    ids = iter(rng.sample(range(offset + 1, offset + 1000), 100))
    # Increasing IDs within each batch make same-day order explicit. The
    # batches themselves arrive out of calendar order and storage is shuffled.
    serials = iter(sorted(rng.sample(range(offset + 1000, offset + 10_000), 420)))

    def book(day, cents, district):
        key = next(ids)
        bookings[key] = anchor + timedelta(days=day)
        parents.append((key, bookings[key].isoformat(), cents, district))
        return key

    def add(key, lag, action, crates, cents, note, quay):
        day = bookings.get(key, anchor) + timedelta(days=lag)
        flag = note is not None and "HOLD" in note.split("\n")
        entries.append((next(serials), key, day.isoformat(), action, crates, cents, note, quay, flag))

    # Keep one district absent and the first district's three retainers
    # evenly spaced or one cent away. Its middle booking has no entries.
    # In the inactive case all booked districts carry credits so that
    # an unrepresented district's zero is significant.
    middle = -25_000 if seed == 130 else rng.randint(-4800, 4800)
    step = rng.randint(5100, 19_500)
    first = book(0, middle - step, core)
    second = book(0, middle + step + seed % 3 - 1, core)
    book(-11, middle, core)
    # Identical retainers can belong to distinct bulk consignments.
    early = book(10, middle - step if seed == 134 else -rng.randint(1, 21_000), dock)
    same = book(15, -12_674 if seed == 130 else rng.randint(1, 26_000), hill)

    # Independently exercise all three reasons for dropping raw entries.
    hidden = book(0, -99_999, "Western")
    orphan = next(ids)
    add(hidden, 0, "I", 1000, 99_999, "HOLD", east)
    add(first, 91, "L", 1000, -99_999, "HOLD", "Calder")
    add(orphan, 6, "A", 1000, -99_999, None, west)

    # 130 has approved bookings only. In 131 every visible entry predates
    # booking, one quay is unused and there are no inspections.
    if seed == 131:
        add(first, -2, "R", 14, -119, None, east)
        add(first, -2, "L", 14, 33, "HOLD\nHOLD", east)
        add(second, -7, "A", 0, 211, "HOLD ", west)
    elif seed in (132, 133):
        # A single action group, with an odd number of matching notes in
        # 32 entries. Swap the group to exercise both half-point directions.
        for i, key in enumerate((first, second, early, same)):
            for j, lag in enumerate((-8, -1, 0, 0, 1, 6, 7, 9)):
                action = "I" if seed == 132 else rng.choice("ALR")
                note = _MATCHES[i] if j in (2, 6) or i == j == 0 else _OTHER[j]
                add(key, lag, action, rng.randint(0, 70), rng.randint(-935, 1170), note, rng.choice(_QUAYS))
    elif seed >= 134:
        # Two leaders share a crate total at one quay. At another, split
        # one load into smaller records for a tie or a one-crate difference.
        peak = rng.randint(350, 875)
        split = rng.randint(10, peak - 10)
        add(first, 6, "I", peak, 511, "HOLD\nHOLD", west)
        add(first, 0, "R", peak, -1015, None, east)
        add(first, 0, "I", peak, 729, "HOLD\r\nclear", east)
        add(first, 0, "L", 7, -149, "HOLD ", south)
        add(first, 7, "R", 18, 74, "HOLD", south)
        add(first, -4, "A", 8, -321, "\tHOLD", south)
        add(second, 0, "L", 19, 315, "hold", south)
        add(second, 0, "I", peak, -633, "dock 2\nHOLD\nchecked", east)
        add(second, 0, "L", peak, 832, None, east)
        add(second, 6, "I", split, 95, "ON HOLD", west)
        add(second, 6, "L", peak - split - seed % 2, -318, "", west)
        add(early, -7, "A", 1000, rng.randint(-3200, 3200), " \t", south)
        add(same, 0, "R", 0, 0, "\nHOLD", south)
        if seed == 134:
            # A busy-looking earlier day covers just one shipment.
            for crates in (4, 8, 6, 11, 0, 7):
                add(first, -4, "A", crates, rng.randint(-300, 840), None, south)

        # Vary shipment volume, reporting delays and inspection practice.
        # The small batches cannot overtake the two bulk loads above.
        extra = (0, 3, 7, 12, 19, 33, 46, 54)[seed - 134]
        for _ in range(extra):
            booked = rng.choice((-28, -21, 12, 14, 15, 20, 32))
            key = book(booked, rng.randint(-11_500, 18_900), rng.choice((dock, hill)))
            last = rng.choice((-13, -7, -2, -1, 0, 0, 1, 6, 7, 8, 24))
            if seed in (136, 139):
                last = -rng.randint(1, 15)
            count = rng.randint(6 if seed == 141 else 1, 7)
            for j in range(count):
                lag = last if j == 0 else last - rng.choice((0, 0, 1, 2, 6, 7, 11))
                action = rng.choice("AAIIILLLR")
                frequent = (action == "I") == (seed % 2 == 0)
                notes = _MATCHES if rng.randrange(10) < (6 if frequent else 2) else _OTHER
                crates = rng.randint(0, 44)
                cents = crates * rng.randint(3, 23) + rng.randint(-460, 110)
                add(key, lag, action, crates, cents, rng.choice(notes), rng.choice(_QUAYS))

    rng.shuffle(parents)
    rng.shuffle(entries)
    return parents, entries
