def tickets(rows: list[tuple]) -> list[int | str]:
    from collections import Counter, defaultdict
    from datetime import date
    from itertools import pairwise
    from typing import NamedTuple

    class Transaction(NamedTuple):
        id: int
        booking: int
        day: str
        action: str
        tickets: int
        net: int
        note: str | None
        venue: str
        absent: bool

    transactions = [Transaction(*row) for row in rows]
    bookings = defaultdict(list)
    days = defaultdict(list)
    venue_days = Counter()
    for t in transactions:
        bookings[t.booking].append(t)
        days[t.day].append(t)
        venue_days[t.venue, t.day] += 1

    def has_consecutive_days(group):
        ordinals = sorted({date.fromisoformat(t.day).toordinal() for t in group})
        return any(b - a == 1 for a, b in pairwise(ordinals))

    def has_unique_largest_sale(group):
        sizes = sorted(t.tickets for t in group if t.action == "S")
        return len(sizes) >= 2 and sizes[-1] > sizes[-2]

    def has_both_signs_at_one_venue(group):
        positive = {t.venue for t in group if t.net > 0}
        return any(t.net < 0 and t.venue in positive for t in group)

    def matched_pairs(group):
        sales = Counter((t.day, t.tickets) for t in group if t.action == "S")
        return sum(sales[t.day, t.tickets] for t in group if t.action == "R")

    def exchanges_after_sales(group):
        ordered = sorted(group, key=lambda t: (t.day, t.id))
        return sum(a.action == "S" and b.action == "E" for a, b in pairwise(ordered))

    def last_day_net(group):
        latest = max(t.day for t in group)
        return sum(t.net for t in group if t.day == latest)

    def has_later_refund(group):
        first_sale = min((t.day for t in group if t.action == "S"), default=None)
        return first_sale is not None and any(t.action == "R" and t.day > first_sale for t in group)

    groups = bookings.values()
    return [
        sum(t.tickets for t in transactions if t.venue == "Pavilion" and t.action == "S"),
        sum(t.action == "R" and t.net > 0 for t in transactions),
        sum({"Meadow", "Loft"} <= {t.venue for t in group} for group in groups),
        "coupon",
        sum(t.net for t in transactions if t.action == "E" and t.absent),
        sum(t.note == "" for t in transactions),
        sum(any(t.action == "S" for t in group) and all(t.action != "R" for t in group) for group in groups),
        sum(sum(t.net for t in group) < 0 for group in groups),
        "tax",
        sum(len({t.venue for t in day if t.action == "S"}) == 3 for day in days.values()),
        sum(abs(t.net) for t in transactions if t.action == "R"),
        sum(t.tickets for t in transactions if t.action == "S" and date.fromisoformat(t.day).weekday() >= 5),
        sum(has_later_refund(group) for group in groups),
        "cashier",
        sum(t.net == 0 and t.tickets > 0 for t in transactions),
        sum(
            sum(t.tickets for t in group if t.action == "R")
            > sum(t.tickets for t in group if t.action == "S")
            for group in groups
        ),
        max(venue_days.values(), default=0),
        "grove",
        sum(t.note is not None and "%" in t.note for t in transactions),
        sum(sum(t.net for t in group) for group in groups if any(t.action == "E" for t in group)),
        sum(has_consecutive_days(group) for group in groups),
        "capacity",
        sum(has_unique_largest_sale(group) for group in groups),
        sum(has_both_signs_at_one_venue(group) for group in groups),
        sum(any(t.absent for t in group) and any(t.note for t in group) for group in groups),
        "deposit",
        sum(matched_pairs(group) for group in groups),
        sum(
            sum(t.tickets for t in group if t.action == "E")
            for group in groups
            if len({t.venue for t in group}) == 1
        ),
        sum(any(t.action == "S" for t in day) and sum(t.net for t in day) < 0 for day in days.values()),
        "commission",
        sum(exchanges_after_sales(group) for group in groups),
        sum(last_day_net(group) for group in groups),
    ]
