"""An unrelated library domain for a blind, aggregate-only drafting comparison."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from datetime import date, timedelta
from random import Random

QUESTIONS: dict[str, str] = {
    "A01": "How many members joined in February 2024, including leap day?",
    "A02": "How many Student tier members have no recorded expiry date?",
    "A03": "Sum the fees in cents of Patron tier members in the Harbor or Grove district.",
    "A04": "How many members joined in December 2023 and have a recorded expiry date in 2024?",
    "A05": "How many Regular tier members have a fee of at least 500 but less than 2000 cents?",
    "A06": "Sum fees in cents for members whose expiry was 1 to 60 days after joining, inclusive.",
    "A07": "How many loans were borrowed from February 29 through March 31, 2024, inclusive?",
    "A08": "How many loans with status Lost have no matching member?",
    "A09": "How many loans with status Returned belong to Student tier members?",
    "A10": "How many distinct members from the Ridge district have at least one loan with status Active?",
    "A11": "Sum member fees in cents once per member who has no loans.",
    "A12": "How many loans were borrowed on their member's join date?",
    "A13": "How many distinct members borrowed a loan after their recorded expiry date?",
    "A14": "Sum fees in cents once per member with two or more loans that have status Returned.",
    "A15": "How many members have both a loan with status Active and a loan with status Lost?",
    "A16": "How many members who joined in the first quarter of 2024 have no loans with status Lost?",
    "A17": "How many loans were borrowed in the same calendar month and year that their member joined?",
    "A18": "Sum fees in cents once per member who borrowed a loan in April 2024 and has no expiry date.",
    "R01": "How many loans have status Suspended?",
    "R02": "How many members qualify under the Luminar criterion?",
    "R03": "How many members have postal code 75011?",
    "R04": "How many loans are for books by the author Jane Austen?",
    "R05": "How many loans have a due date in March 2024?",
    "R06": "What is the total fine in cents charged for loans with status Lost?",
}

GAPS: dict[str, str] = {
    "R01": "Suspended",
    "R02": "Luminar",
    "R03": "postal",
    "R04": "author",
    "R05": "due",
    "R06": "fine",
}


def rows(seed: int) -> tuple[list[tuple], list[tuple]]:
    """One member fee per member. Separate loans may have identical dates and statuses."""
    rng = Random(seed)
    members: list[tuple] = []
    loans: list[tuple] = []
    start = date(2023, 12, 1)
    for member in range(1, 211 + seed % 103):
        joined = start + timedelta(days=rng.randrange(185))
        if member == 1:
            joined = date(2024, 2, 29)
        district = rng.choice(("Harbor", "Grove", "Ridge", "Park"))
        tier = rng.choice(("R", "R", "S", "P"))
        fee = rng.choice((250, 500, 750, 1250, 1500, 2000, 2500))
        expired = None if rng.randrange(3) == 0 else joined + timedelta(days=rng.choice((30, 45, 60, 75, 90)))
        members.append((member, joined, district, tier, fee, expired))
        for index in range(rng.randrange(6)):
            offset = 0 if index == 0 and rng.randrange(4) == 0 else rng.randrange(101)
            status = rng.choice(("A", "A", "R", "R", "R", "L"))
            loans.append((1001 + len(loans), member, joined + timedelta(days=offset), status))
    # Orphan identifiers never collide with any member in the supplied seed range.
    for index in range(26 + seed % 17):
        day = start + timedelta(days=rng.randrange(260))
        loans.append((1001 + len(loans), 9000 + index // 2, day, rng.choice(("A", "R", "L"))))
    return members, loans


def expected(
    seed: int, *, population: Callable[[int], tuple[list[tuple], list[tuple]]] = rows
) -> dict[str, int]:
    """Evaluate every question in Python by membership, event dates and per-member counts."""
    members, loans = population(seed)
    keys = {row[0] for row in members}
    facts: dict[int, list[tuple[date, str]]] = defaultdict(list)
    result = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    for _, member, day, status in loans:
        facts[member].append((day, status))
        result["A07"] += date(2024, 2, 29) <= day <= date(2024, 3, 31)
        result["A08"] += status == "L" and member not in keys
    for member, joined, district, tier, fee, expired in members:
        events = facts.get(member, [])
        statuses = [s for _, s in events]
        result["A01"] += joined.strftime("%Y-%m") == "2024-02"
        result["A02"] += tier == "S" and expired is None
        result["A03"] += fee if tier == "P" and district in {"Harbor", "Grove"} else 0
        december = joined.year == 2023 and joined.month == 12
        result["A04"] += december and expired is not None and expired.year == 2024
        result["A05"] += tier == "R" and 500 <= fee < 2000
        result["A06"] += fee if expired is not None and 1 <= (expired - joined).days <= 60 else 0
        result["A09"] += statuses.count("R") if tier == "S" else 0
        result["A10"] += district == "Ridge" and "A" in statuses
        result["A11"] += fee if not events else 0
        result["A12"] += sum(day == joined for day, _ in events)
        result["A13"] += expired is not None and any(day > expired for day, _ in events)
        result["A14"] += fee if statuses.count("R") >= 2 else 0
        result["A15"] += "A" in statuses and "L" in statuses
        result["A16"] += joined.year == 2024 and joined.month <= 3 and "L" not in statuses
        result["A17"] += sum((day.year, day.month) == (joined.year, joined.month) for day, _ in events)
        april = any(day.strftime("%Y-%m") == "2024-04" for day, _ in events)
        result["A18"] += fee if expired is None and april else 0
    return result
