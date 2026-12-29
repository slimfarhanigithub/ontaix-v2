"""Separate aggregate challenge for manufacturing with independent event and machine oracles."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date

from trial.market_factory import rows as rows

QUESTIONS: dict[str, str] = {
    "A01": "How many machines commissioned in the first half of 2024 have no retirement date?",
    "A02": "Sum machine values in cents once per machine with at least two Fail inspections.",
    "A03": (
        "How many machines had Pass as their first inspection result? "
        "Use the lowest inspection ID on the earliest inspection date to resolve ties."
    ),
    "A04": (
        "How many machines had Deferred as their last inspection result? "
        "Use the highest inspection ID on the latest inspection date to resolve ties."
    ),
    "A05": (
        "How many distinct machine and date pairs have at least two different inspection results? "
        "Exclude inspections without a matching machine."
    ),
    "A06": "How many workshop and grade combinations contain at least 20 machines?",
    "A07": (
        "How many distinct machine references have exactly one inspection of any kind during 2024? "
        "Include references without a matching machine."
    ),
    "A08": "How many inspections without a matching machine occurred in 2024?",
    "A09": (
        "Sum machine values in cents once per inspected machine for which every inspection on "
        "its latest inspection date was a Pass."
    ),
    "A10": (
        "For how many distinct machines were at least two Fail inspections recorded "
        "on the same calendar date?"
    ),
    "A11": (
        "How many inspections of Precision machines occurred strictly before the machine's "
        "recorded retirement date? Exclude machines with no retirement date."
    ),
    "A12": (
        "Sum machine values in cents once per machine with at least one Fail in 2024 "
        "and at least one Pass in 2025."
    ),
    "A13": (
        "How many machines have the same positive number of Pass and Fail inspections? "
        "Ignore Deferred inspections."
    ),
    "A14": (
        "How many machines have a gap of at least 90 days between their earliest and latest inspection dates?"
    ),
    "A15": "Sum machine values in cents once per machine that has never been inspected.",
    "A16": (
        "How many machines with at least one Deferred and one Fail inspection had their "
        "last Deferred date strictly before their first Fail date?"
    ),
    "R01": "How many workshops have a supervisor named Lina?",
    "R02": "What is the total repair cost in cents of Heavy machines?",
    "R03": "How many inspections took place during the night shift?",
    "R04": "How many Standard machines have a warranty expiring in 2025?",
}

GAPS: dict[str, str] = {
    "R01": "supervisor",
    "R02": "repair",
    "R03": "shift",
    "R04": "warranty",
}


def expected(seed: int) -> dict[str, int]:
    """Evaluate every record with exact reference equality and full inspection multiplicity."""
    machines, inspections = rows(seed)
    keys = {str(machine[0]) for machine in machines}
    logs: dict[str, list[tuple[date, int, str]]] = defaultdict(list)
    by_reference: Counter[str] = Counter()
    groups: Counter[tuple[str, str]] = Counter()
    result = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)

    for number, ref, day, status in inspections:
        logs[ref].append((day, number, status))
        if day.year == 2024:
            by_reference[ref] += 1
            result["A08"] += ref not in keys
    result["A07"] = sum(count == 1 for count in by_reference.values())

    for machine, start, shop, grade, value, retired in machines:
        groups[shop, grade] += 1
        result["A01"] += start.year == 2024 and start.month <= 6 and retired is None
        events = sorted(logs.get(str(machine), []))
        if not events:
            result["A15"] += value
            continue
        by_day: dict[date, list[str]] = defaultdict(list)
        for day, _, status in events:
            by_day[day].append(status)
        passes = [d for d, _, s in events if s == "P"]
        fails = [d for d, _, s in events if s == "F"]
        deferred = [d for d, _, s in events if s == "D"]
        first, last = events[0], events[-1]
        result["A02"] += value if len(fails) >= 2 else 0
        result["A03"] += first[2] == "P"
        result["A04"] += last[2] == "D"
        result["A05"] += sum(len(set(outcomes)) >= 2 for outcomes in by_day.values())
        result["A09"] += value if set(by_day[last[0]]) == {"P"} else 0
        result["A10"] += any(outcomes.count("F") >= 2 for outcomes in by_day.values())
        if grade == "P" and retired is not None:
            result["A11"] += sum(day < retired for day, _, _ in events)
        if any(day.year == 2024 for day in fails) and any(day.year == 2025 for day in passes):
            result["A12"] += value
        result["A13"] += len(passes) == len(fails) > 0
        result["A14"] += (last[0] - first[0]).days >= 90
        if deferred and fails:
            result["A16"] += deferred[-1] < fails[0]
    result["A06"] = sum(count >= 20 for count in groups.values())
    return result
