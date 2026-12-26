"""An independent manufacturing challenge with exact text references and repeated inspections."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from random import Random

QUESTIONS: dict[str, str] = {
    "A01": (
        "Among machines commissioned before July 2024, how many were retired in 2025 "
        "or have no retirement date?"
    ),
    "A02": "Sum machine values in cents for the Precision and Heavy grades in the Forge workshop.",
    "A03": "How many machines were retired between 90 and 180 days after commissioning, inclusive?",
    "A04": "Sum values in cents for machines commissioned in 2023 and retired in the second half of 2024.",
    "A05": "How many Pass inspections occurred in the first quarter of 2024, including unmatched ones?",
    "A06": "How many distinct machine references on Fail inspections have no matching machine?",
    "A07": "How many machines had at least one inspection in each half of 2024?",
    "A08": "How many inspections took place strictly after their machine's recorded retirement date?",
    "A09": "How many machines had more Fail inspections in 2025 than in 2024? Count missing years as zero.",
    "A10": (
        "Sum values in cents once per machine with both Pass and Fail inspections "
        "whose first Pass date was strictly later than its first Fail date."
    ),
    "A11": "How many machines had at least one Fail on their latest inspection date?",
    "A12": "How many Heavy machines were inspected on at least three distinct calendar dates?",
    "A13": "Sum values in cents once per machine with at least one Pass and no Fail inspections.",
    "A14": "How many machines have at least one Fail and more Pass than Fail inspections?",
    "A15": "How many machines commissioned before 2024 had no inspections in 2024, even if never inspected?",
    "A16": "How many machines had a Pass and a Fail on the same calendar date in 2024?",
    "A17": "How many inspections of Standard machines occurred 0 to 29 days after commissioning, inclusive?",
    "A18": "Sum values in cents once per machine with a Deferred inspection in 2024 but none in 2025.",
    "R01": "How many inspections were performed by an operator named Morgan?",
    "R02": "How many machines ran above a temperature of 90 degrees Celsius?",
    "R03": "How many distinct manufacturers supplied Heavy machines?",
    "R04": "How many machines use a synthetic lubricant?",
    "R05": "How many Fail inspections detected excessive vibration?",
    "R06": "What was the total insurance cost in cents for Precision machines in 2024?",
}

GAPS: dict[str, str] = {
    "R01": "operator",
    "R02": "temperature",
    "R03": "manufacturer",
    "R04": "lubricant",
    "R05": "vibration",
    "R06": "insurance",
}


def rows(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Construct installations, follow-up checks, repeat readings and unlinked field observations."""
    rng = Random(seed)
    machines: list[tuple] = []
    inspections: list[tuple] = []

    def inspect(ref: str, day: date, outcome: str) -> None:
        inspections.append((5001 + len(inspections), ref, day, outcome))

    for machine in range(1, 221 + seed % 89):
        start = date(2023, 5, 1) + timedelta(days=rng.randrange(580))
        workshop = rng.choice(("Forge", "Mill", "Assembly", "Tooling"))
        grade = rng.choice(("S", "P", "H"))
        value = rng.choice((75000, 115000, 135000, 155000, 210000, 350000))
        days = rng.choice((60, 90, 135, 180, 240, 310, 410, 525))
        retired = None if rng.randrange(3) == 0 else start + timedelta(days=days)
        machines.append((machine, start, workshop, grade, value, retired))
        ref = str(machine)
        for turn in range(rng.randrange(7)):
            elapsed = rng.randrange(45) if turn == 0 else rng.randrange(390)
            day = start + timedelta(days=elapsed)
            result = rng.choice(("P", "P", "F", "F", "D"))
            inspect(ref, day, result)
            if rng.randrange(6) == 0:
                inspect(ref, day, rng.choice(("P", "F", result)))
        if machine % 4 == 0:
            stray = rng.choice((ref.zfill(6), " " + ref, ref + " ", str(machine + 80000)))
            day = start + timedelta(days=rng.randrange(390))
            inspect(stray, day, "F")
            if rng.randrange(2):
                inspect(stray, day + timedelta(days=4), rng.choice(("P", "F", "D")))
    return machines, inspections


def expected(seed: int) -> dict[str, int]:
    """Collect event dates by exact reference and evaluate one machine at a time."""
    machines, inspections = rows(seed)
    keys = {str(row[0]) for row in machines}
    logs: dict[str, list[tuple[date, str]]] = defaultdict(list)
    result = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    missing = set()
    for _, ref, day, outcome in inspections:
        logs[ref].append((day, outcome))
        result["A05"] += outcome == "P" and day.year == 2024 and day.month <= 3
        if outcome == "F" and ref not in keys:
            missing.add(ref)
    result["A06"] = len(missing)

    for machine, start, shop, grade, value, retired in machines:
        events = logs.get(str(machine), [])
        dates = {day for day, _ in events}
        passes = [d for d, r in events if r == "P"]
        fails = [d for d, r in events if r == "F"]
        deferred_years = {d.year for d, r in events if r == "D"}
        months = {day.month for day in dates if day.year == 2024}
        result["A01"] += start <= date(2024, 6, 30) and (retired is None or retired.year == 2025)
        result["A02"] += value if grade in {"P", "H"} and shop == "Forge" else 0
        result["A03"] += retired is not None and 90 <= (retired - start).days <= 180
        if start.year == 2023 and retired is not None and retired.year == 2024 and retired.month >= 7:
            result["A04"] += value
        result["A07"] += bool(months) and min(months) <= 6 < max(months)
        if retired is not None:
            result["A08"] += sum(day > retired for day, _ in events)
        result["A09"] += sum(d.year == 2025 for d in fails) > sum(d.year == 2024 for d in fails)
        result["A10"] += value if passes and fails and min(passes) > min(fails) else 0
        result["A11"] += bool(dates) and max(dates) in fails
        result["A12"] += grade == "H" and len(dates) >= 3
        result["A13"] += value if passes and not fails else 0
        result["A14"] += len(passes) > len(fails) > 0
        result["A15"] += start.year < 2024 and not months
        result["A16"] += any(d.year == 2024 for d in set(passes).intersection(fails))
        if grade == "S":
            result["A17"] += sum(0 <= (day - start).days <= 29 for day, _ in events)
        result["A18"] += value if 2024 in deferred_years and 2025 not in deferred_years else 0
    return result
