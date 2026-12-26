"""Three replay populations with event order and unmatched reference controls."""

from datetime import date, timedelta

from trial.market_fixture import rows as _original_rows

SEEDS = (7103, 7104, 7105)


def rows(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Include adversarial event ordering, duplicates, and text-key traps."""
    bookings, scans = _original_rows(seed)
    cases = (
        (1, 10, [("P", 1), ("D", 16), ("R", 8), ("P", 11)]),
        (2, None, [("R", 3), ("P", 0)]),
        (3, 6, [("P", 7), ("D", 6), ("R", 6)]),
        (4, 8, [("P", 1), ("R", 3), ("D", 1), ("D", 32)]),
        (5, 8, [("P", 2), ("D", 17), ("R", 12), ("R", 18), ("D", 20)]),
        (6, 8, [("P", 0), ("D", 7), ("D", 11), ("D", 11)]),
        (7, 8, [("P", 0), ("P", 3), ("P", 4)]),
        (8, 8, [("D", 0), ("D", 13)]),
        (9, 10, [("R", 10), ("R", 7)]),
        (10, None, []),
    )
    booked = date(2026, 3, 20)
    for n, promised, events in cases:
        booking_id = 40000 + n
        ref = str(booking_id)
        due = booked + timedelta(days=promised) if promised is not None else None
        region = ("South", "North", "East", "West")[n % 4]
        bookings.append((booking_id, booked, due, region, 1200, "O"))
        for event, days in events:
            scans.append((len(scans) + 1, ref, booked + timedelta(days=days), event))
        for unmatched in ("0" + ref, ref + ".0", ref + " "):
            scans.append((len(scans) + 1, unmatched, booked, "P"))
            scans.append((len(scans) + 1, unmatched, booked, "D"))
    return bookings, scans
