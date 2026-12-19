"""Confirmatory booking challenge with an independent record-by-record answer key."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from datetime import date

from trial.market_fixture import rows as rows

QUESTIONS: dict[str, str] = {
    "A01": "Sum fees in cents for bookings made from December 28, 2025 to January 10, 2026 inclusive.",
    "A02": "How many cancelled bookings have a promised date?",
    "A03": "How many East or West bookings have a fee of exactly 700 or 1750 cents?",
    "A04": "How many bookings made in February 2026 were promised for the same month?",
    "A05": "Sum fees in cents for non-cancelled bookings promised exactly seven days after booking.",
    "A06": "How many delivered scans occurred before February 1, 2026, including unmatched scans?",
    "A07": "How many distinct booking references appear on at least two scans, matched or unmatched?",
    "A08": "How many pickup scans recorded in the first quarter of 2026 have no matching booking?",
    "A09": "Sum fees in cents for bookings with no matching scan of any kind.",
    "A10": "How many open bookings have at least two scans on the same calendar date?",
    "A11": "Sum fees in cents once per booking with at least three matching scans of any type.",
    "A12": "How many pickup scans took place on the date their matching booking was made?",
    "A13": "How many bookings have a delivered scan at least seven days after a pickup for that booking?",
    "A14": "Sum fees in cents once per booking with a returned scan and no pickup scan.",
    "A15": "How many delivered scans were at least two days before their booking's known promised date?",
    "A16": "How many bookings have both a delivered scan and a returned scan in the same calendar month?",
    "A17": "How many distinct bookings have a returned scan more than seven days after booking?",
    "A18": "Sum fees in cents once per booking with a pickup scan and no promised date.",
    "R01": "How many bookings were made through the mobile app?",
    "R02": "How many returned scans recorded a damaged parcel?",
    "R03": "What is the total handling tax in cents for open bookings?",
    "R04": "How many bookings were assigned to refrigerated trucks?",
    "R05": "How many pickup scans happened before noon?",
    "R06": "How many suppliers renewed their contracts in April 2026?",
}

GAPS: dict[str, str] = {
    "R01": "booking channel",
    "R02": "parcel damage",
    "R03": "handling tax",
    "R04": "refrigerated truck",
    "R05": "time of day",
    "R06": "supplier contract",
}


def expected(
    seed: int, *, population: Callable[[int], tuple[list[tuple], list[tuple]]] = rows
) -> dict[str, int]:
    """Collect event dates by exact reference and preserve the multiplicity of the scanned events."""
    bookings, scans = population(seed)
    keys = {str(b[0]) for b in bookings}
    by_key: dict[str, list[tuple[date, str]]] = defaultdict(list)
    result = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    for _, ref, day, event in scans:
        by_key[ref].append((day, event))
        result["A06"] += event == "D" and day < date(2026, 2, 1)
        result["A08"] += event == "P" and ref not in keys and day.year == 2026 and day.month <= 3
    result["A07"] = sum(len(events) >= 2 for events in by_key.values())

    for booking, booked, due, region, fee, state in bookings:
        events = by_key.get(str(booking), [])
        pickups = [day for day, kind in events if kind == "P"]
        delivered = [day for day, kind in events if kind == "D"]
        returns = [day for day, kind in events if kind == "R"]
        result["A01"] += fee if date(2025, 12, 28) <= booked <= date(2026, 1, 10) else 0
        result["A02"] += state == "X" and due is not None
        result["A03"] += region in {"East", "West"} and fee in {700, 1750}
        result["A04"] += (
            booked.strftime("%Y-%m") == "2026-02" and due is not None and due.strftime("%Y-%m") == "2026-02"
        )
        result["A05"] += fee if state != "X" and due is not None and (due - booked).days == 7 else 0
        result["A09"] += fee if not events else 0
        result["A10"] += state == "O" and len({day for day, _ in events}) < len(events)
        result["A11"] += fee if len(events) >= 3 else 0
        result["A12"] += pickups.count(booked)
        result["A13"] += any((d - p).days >= 7 for d in delivered for p in pickups)
        result["A14"] += fee if returns and not pickups else 0
        if due is not None:
            result["A15"] += sum((due - d).days >= 2 for d in delivered)
        result["A16"] += any((d.year, d.month) == (r.year, r.month) for d in delivered for r in returns)
        result["A17"] += any((r - booked).days > 7 for r in returns)
        result["A18"] += fee if pickups and due is None else 0
    return result
