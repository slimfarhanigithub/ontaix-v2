"""Synthetic claims for a paired comparison on memory.ops.claims."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random
from typing import Literal

SEEDS = (71023, 72161, 73237)
BOUNDARY_SEEDS = (74323, 75437, 76541)

MEASURES: dict[str, tuple[str, str]] = {
    "absent": (
        "Absent verification slip",
        "A verification slip is absent if it has no value (null) or reads exactly 'NONE'. "
        "A sum over no matches is zero.",
    ),
    "invalid": (
        "Invalid verification slip",
        "A verification slip is invalid if it is present and reads neither 'CLEAR' nor 'REFER'. "
        "Compare the entire text, including case. Null and 'NONE' mean absent and are never invalid. "
        "A sum over no matches is zero.",
    ),
    "outlay": (
        "Claims outlay",
        "Total amount in cents for Paid claims only. A sum over no matches is zero.",
    ),
    "reversals": (
        "Major reversal count",
        "Number of Voided claims with an amount of at least 25000 cents each.",
    ),
}

QUESTIONS: dict[str, str] = {
    "A01": "How many claims have an absent verification slip?",
    "A02": (
        "What is the total amount in cents for Paid claims at Alder with an absent verification slip? "
        "Use zero if none qualify."
    ),
    "A03": "Of the Voided claims filed in 2024, how many have an absent verification slip?",
    "A04": "How many claims have an invalid verification slip?",
    "A05": (
        "For claims filed at Cedar in 2025 with an invalid verification slip, what is the total amount "
        "in cents across both Paid and Voided claims? Use zero if none qualify."
    ),
    "A06": "How many Paid claims filed in February 2024 have an invalid verification slip?",
    "A07": "What is the claims outlay in cents across all offices?",
    "A08": "What was the claims outlay in cents for claims filed at Birch in 2025?",
    "A09": "What is the major reversal count across all offices?",
    "A10": "What is the major reversal count for claims filed in February 2025?",
    "A11": "How many claims have a Mark of exactly 'CLEAR', matching case?",
    "A12": "How many claims were filed from February 28 through March 1, 2024, inclusive?",
    "A13": "How many Voided claims were filed at Dover in March 2024?",
    "A14": "How many Paid claims have an amount strictly below 25000 cents?",
    "A15": (
        "What is the total amount in cents for Paid claims filed at Dover in April 2025? "
        "Use zero if none qualify."
    ),
    "A16": (
        "What is the total amount in cents for Voided claims filed at Birch in January 2024? "
        "Use zero if none qualify."
    ),
    "R01": "How many claims did the adjuster named Cedar handle?",
    "R02": "What was the claims outlay in cents for claims under the policy with code 'CLEAR'?",
    "R03": "How many claims have an authorization labeled 'REFER'?",
    "R04": "How many Paid claims have a settlement date in February 2025?",
}

GAPS: dict[str, str] = {
    "R01": "adjuster",
    "R02": "policy",
    "R03": "authorization",
    "R04": "settlement",
}

Claim = tuple[int, str, date, str | None, int, Literal["P", "V"]]


def rows(seed: int) -> list[Claim]:
    """Mix reproducible edge cases with independently sampled claims."""
    rng = Random(seed)
    offices = ("Alder", "Birch", "Cedar", "Dover")
    marks = (None, "NONE", "CLEAR", "REFER", "clear", "refer", "none", "HOLD")
    states: tuple[Literal["P", "V"], ...] = ("P", "V")
    records: list[Claim] = []

    def add(
        office: str,
        day: date,
        mark: str | None,
        amount: int,
        state: Literal["P", "V"],
    ) -> None:
        # Keep the other state and nearby dates populated when a sum has no matches.
        if office == "Dover" and (day.year, day.month) == (2025, 4) and seed in (71023, 74323, 76541):
            state = "V"
        if office == "Birch" and (day.year, day.month) == (2024, 1) and seed in (72161, 75437, 76541):
            state = "P"

        # Separate the two ways a slip may be absent, and the case-sensitive comparisons.
        if office == "Alder" and state == "P" and mark in (None, "NONE"):
            if seed == 74323:
                mark = "NONE"
            elif seed == 75437:
                mark = None
            elif seed == 76541:
                mark = "none"
        if office == "Cedar" and day.year == 2025 and mark not in (None, "NONE", "CLEAR", "REFER"):
            if seed == 74323:
                mark = "clear"
            elif seed == 75437:
                mark = "refer"
            elif seed == 76541:
                mark = "REFER"
        records.append((len(records) + 1, office, day, mark, amount, state))

    for mark in marks:
        add("Alder", date(2024, 2, 29), mark, rng.randint(500, 60000), "P")
        add("Dover", date(2024, 3, 2), mark, rng.randint(500, 60000), "V")
        for state in states:
            add("Cedar", date(2025, 2, 28), mark, rng.randint(500, 60000), state)

    for state in states:
        for amount in (24999, 25000, 25001):
            add("Birch", date(2025, 2, 1), rng.choice(marks), amount, state)
        for day in (27, 28):
            add("Cedar", date(2024, 2, day), rng.choice(marks), rng.randint(500, 60000), state)
        for day in (date(2024, 3, 1), date(2024, 1, 31), date(2025, 1, 31)):
            add("Birch", day, rng.choice(marks), rng.randint(500, 60000), state)
        for year in (2024, 2025):
            add("Dover", date(year, 4, 1), rng.choice(marks), rng.randint(500, 60000), state)

    size = rng.randint(165, 220)
    while len(records) < size:
        year = rng.choice((2024, 2025))
        # Sample more often around the leap day and the change of month.
        if rng.randrange(4) == 0:
            filed = date(year, 2, 27) + timedelta(days=rng.randrange(6))
        else:
            filed = date(year, 1, 1) + timedelta(days=rng.randrange(120))
        add(rng.choice(offices), filed, rng.choice(marks), rng.randint(500, 60000), rng.choice(states))
    return records


def expected(seed: int) -> dict[str, int]:
    """Evaluate the business definitions directly on the synthetic records."""
    totals = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    for _, office, filed, mark, amount, state in rows(seed):
        period = filed.year, filed.month
        paid = state == "P"
        voided = state == "V"
        if mark is None or mark == "NONE":
            totals["A01"] += 1
            if paid and office == "Alder":
                totals["A02"] += amount
            totals["A03"] += voided and filed.year == 2024
        elif mark != "CLEAR" and mark != "REFER":
            totals["A04"] += 1
            if office == "Cedar" and filed.year == 2025:
                totals["A05"] += amount
            totals["A06"] += paid and period == (2024, 2)
        if paid:
            totals["A07"] += amount
            if office == "Birch" and filed.year == 2025:
                totals["A08"] += amount
        if voided and amount >= 25000:
            totals["A09"] += 1
            totals["A10"] += period == (2025, 2)
        totals["A11"] += mark == "CLEAR"
        totals["A12"] += date(2024, 2, 28) <= filed <= date(2024, 3, 1)
        totals["A13"] += voided and office == "Dover" and period == (2024, 3)
        totals["A14"] += paid and amount < 25000
        if paid and office == "Dover" and period == (2025, 4):
            totals["A15"] += amount
        if voided and office == "Birch" and period == (2024, 1):
            totals["A16"] += amount
    return totals
