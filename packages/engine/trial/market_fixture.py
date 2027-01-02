"""Synthetic booking and scan benchmark. Only the questions and catalog go to the engines."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from datetime import date, timedelta
from random import Random

QUESTIONS: dict[str, str] = {
    "A01": "How many bookings are there in total?",
    "A02": "How many open bookings are in the North or West region?",
    "A03": "What is the total fee in cents for closed bookings in the East region?",
    "A04": "How many non-cancelled bookings have no promised date?",
    "A05": "How many bookings were booked during February 2026?",
    "A06": "What is the total fee in cents for bookings promised from March 1 to March 15, 2026 inclusive?",
    "A07": "How many bookings were promised more than seven days after they were booked?",
    "A08": "How many pickup scans were recorded in March 2026, including scans without a matching booking?",
    "A09": "How many distinct booking references occur on returned scans, including unmatched references?",
    "A10": "How many scans have no matching booking?",
    "A11": "How many bookings have no matching scan of any kind?",
    "A12": "How many delivered scans match a booking in the South region?",
    "A13": "How many distinct bookings have at least one delivered scan after their known promised date?",
    "A14": "How many distinct bookings have both a pickup scan and a returned scan?",
    "A15": "How many closed bookings have no delivered scan?",
    "A16": "How many distinct bookings have two or more delivered scans?",
    "A17": "What is the total fee in cents for bookings with any delivered scan, counting each booking once?",
    "A18": "How many distinct bookings booked in March 2026 had a delivered scan during April 2026?",
    "R01": "How many bookings were paid by credit card?",
    "R02": "What is the total fuel surcharge in cents for bookings in the North region?",
    "R03": "How many scans were made by a driver named Kim?",
    "R04": "How many open bookings have an insured value above 50000 cents?",
    "R05": "How many bookings had a customer complaint?",
    "R06": "How many warehouses passed a safety inspection in March 2026?",
}

GAPS: dict[str, str] = {
    "R01": "payment method",
    "R02": "fuel surcharge",
    "R03": "driver",
    "R04": "insured value",
    "R05": "customer complaint",
    "R06": "warehouse safety inspection",
}


def rows(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Construct independent populations with repeated amounts and exact text references."""
    rng = Random(seed)
    bookings: list[tuple] = []
    scans: list[tuple] = []

    def scan(ref: str, day: date, event: str) -> None:
        scans.append((len(scans) + 1, ref, day, event))

    for booking in range(1, 201 + seed % 91):
        booked = date(2025, 12, 22) + timedelta(days=rng.randrange(142))
        due = None if rng.randrange(5) == 0 else booked + timedelta(days=rng.randint(1, 12))
        region = rng.choice(("North", "South", "East", "West"))
        fee = rng.choice((450, 700, 950, 1200, 1750, 2400, 3000, 3800, 5000))
        state = rng.choice(("O", "C", "C", "X", "O"))
        bookings.append((booking, booked, due, region, fee, state))

        ref = str(booking)
        if rng.randrange(5):
            if rng.randrange(4):
                scan(ref, booked + timedelta(days=rng.randrange(3)), "P")
            if rng.randrange(3):
                delivered = booked + timedelta(days=rng.randint(3, 18))
                scan(ref, delivered, "D")
                if rng.randrange(3) == 0:
                    scan(ref, delivered, "D")
                if rng.randrange(3) == 0:
                    scan(ref, delivered + timedelta(days=2), "R")
        # Distinct text keys remain unmatched even if a numeric conversion would work.
        if booking % 6 == 0:
            stray = rng.choice((ref.zfill(7), " " + ref, ref + " ", str(90000 + booking)))
            scan(stray, booked + timedelta(days=4), rng.choice(("P", "D", "R")))
    return bookings, scans


def expected(
    seed: int, *, population: Callable[[int], tuple[list[tuple], list[tuple]]] = rows
) -> dict[str, int]:
    """Compute each scalar directly over the generated records without executing SQL."""
    bookings, scans = population(seed)
    by_ref: dict[str, list[tuple[date, str]]] = defaultdict(list)
    for _, ref, day, event in scans:
        by_ref[ref].append((day, event))
    keys = {str(b[0]) for b in bookings}
    counts = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    counts["A01"] = len(bookings)
    counts["A08"] = sum(event == "P" and day.strftime("%Y-%m") == "2026-03" for _, _, day, event in scans)
    counts["A09"] = len({ref for _, ref, _, event in scans if event == "R"})
    counts["A10"] = sum(ref not in keys for _, ref, _, _ in scans)
    for booking, booked, due, region, fee, state in bookings:
        events = by_ref.get(str(booking), [])
        kinds = {kind for _, kind in events}
        deliveries = [day for day, kind in events if kind == "D"]
        counts["A02"] += state == "O" and region in {"North", "West"}
        counts["A03"] += fee if state == "C" and region == "East" else 0
        counts["A04"] += state != "X" and due is None
        counts["A05"] += booked.strftime("%Y-%m") == "2026-02"
        counts["A06"] += fee if due is not None and date(2026, 3, 1) <= due <= date(2026, 3, 15) else 0
        counts["A07"] += due is not None and (due - booked).days > 7
        counts["A11"] += not events
        counts["A12"] += len(deliveries) if region == "South" else 0
        counts["A13"] += due is not None and any(day > due for day in deliveries)
        counts["A14"] += {"P", "R"} <= kinds
        counts["A15"] += state == "C" and not deliveries
        counts["A16"] += len(deliveries) >= 2
        counts["A17"] += fee if deliveries else 0
        counts["A18"] += booked.strftime("%Y-%m") == "2026-03" and any(
            day.strftime("%Y-%m") == "2026-04" for day in deliveries
        )
    return counts
