"""Second, independently keyed booking challenge. Only question text enters the draft request."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from datetime import date

from trial.market_fixture import rows as rows

QUESTIONS: dict[str, str] = {
    "A01": "What is the total fee in cents for cancelled bookings?",
    "A02": "How many open bookings made in the first quarter of 2026 have no promised date?",
    "A03": "How many bookings made in January 2026 were promised for February 2026?",
    "A04": "How many bookings outside the North region have a fee of at least 1200 but under 3800 cents?",
    "A05": "How many open bookings were promised one to five days after booking, inclusive?",
    "A06": "How many pickup or returned scans occurred in April 2026, including unmatched scans?",
    "A07": "How many distinct booking references appear on pickup or delivered scans, matched or unmatched?",
    "A08": "How many delivered or returned scans have no matching booking?",
    "A09": "How many non-cancelled bookings in the East or West region have at least one scan?",
    "A10": "How many pickup scans match bookings that lack a promised date?",
    "A11": "How many bookings have a delivered scan but no pickup scan?",
    "A12": "How many bookings have a pickup scan and neither a returned scan nor a delivered scan?",
    "A13": "What is the total fee in cents for bookings with at least two scans, counting each booking once?",
    "A14": "How many bookings have a returned scan on a later date than a delivered scan for that booking?",
    "A15": "Sum fees in cents once per booking with both pickup and delivered scans.",
    "A16": "How many bookings have exactly one delivered scan during the first quarter of 2026?",
    "A17": "Sum fees in cents once per booking with any delivered scan after its known promised date.",
    "A18": "How many bookings have a pickup before and a delivered scan after their known promised date?",
    "R01": "How many distinct customers made bookings in April 2026?",
    "R02": "How many bookings in the South region had a shipment weight above 10 kilograms?",
    "R03": "How many pickup scans took place in the city of Lille?",
    "R04": "How many bookings were cancelled because of bad weather?",
    "R05": "What was the total refund amount in cents for cancelled bookings?",
    "R06": "How many flights departed in February 2026?",
}

GAPS: dict[str, str] = {
    "R01": "customer",
    "R02": "shipment weight",
    "R03": "city",
    "R04": "cancellation reason",
    "R05": "refund amount",
    "R06": "flight",
}


def expected(
    seed: int, *, population: Callable[[int], tuple[list[tuple], list[tuple]]] = rows
) -> dict[str, int]:
    """Independently count matched events per booking and scan-only facts per scan."""
    bookings, scans = population(seed)
    keys = {str(booking[0]) for booking in bookings}
    by_reference: dict[str, list[tuple[date, str]]] = defaultdict(list)
    result = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    references = set()
    for _, ref, day, event in scans:
        by_reference[ref].append((day, event))
        result["A06"] += day.strftime("%Y-%m") == "2026-04" and event in {"P", "R"}
        if event in {"P", "D"}:
            references.add(ref)
        result["A08"] += event in {"D", "R"} and ref not in keys
    result["A07"] = len(references)
    for booking, booked, due, region, fee, state in bookings:
        events = by_reference.get(str(booking), [])
        pickups = [day for day, kind in events if kind == "P"]
        delivered = [day for day, kind in events if kind == "D"]
        returns = [day for day, kind in events if kind == "R"]
        result["A01"] += fee if state == "X" else 0
        result["A02"] += booked.year == 2026 and booked.month <= 3 and due is None and state == "O"
        result["A03"] += (
            booked.strftime("%Y-%m") == "2026-01" and due is not None and due.strftime("%Y-%m") == "2026-02"
        )
        result["A04"] += region != "North" and 1200 <= fee < 3800
        result["A05"] += state == "O" and due is not None and 1 <= (due - booked).days <= 5
        result["A09"] += state != "X" and region in {"East", "West"} and bool(events)
        result["A10"] += len(pickups) if due is None else 0
        result["A11"] += bool(delivered) and not pickups
        result["A12"] += bool(pickups) and not returns and not delivered
        result["A13"] += fee if len(events) >= 2 else 0
        result["A14"] += any(r > d for r in returns for d in delivered)
        result["A15"] += fee if pickups and delivered else 0
        result["A16"] += sum(d.year == 2026 and d.month <= 3 for d in delivered) == 1
        late = due is not None and any(d > due for d in delivered)
        result["A17"] += fee if late else 0
        result["A18"] += late and due is not None and any(p < due for p in pickups)
    return result
