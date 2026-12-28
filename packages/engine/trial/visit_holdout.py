"""An independent sites and visits challenge with repeated dates, ties and unmatched visits."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from random import Random

QUESTIONS: dict[str, str] = {
    "A01": "How many Coastal sites opened in 2024?",
    "A02": "Sum the rent in cents for Urban sites with no recorded closing date.",
    "A03": "How many Completed visits occurred in the first quarter of 2025, including unmatched visits?",
    "A04": "How many Postponed visits have no matching site?",
    "A05": "How many distinct site and date pairs had at least two visits? Exclude unmatched visits.",
    "A06": "How many distinct sites had at least two visits on the same calendar date?",
    "A07": (
        "How many distinct site and date pairs had both a Completed visit and a Missed visit? "
        "Exclude visits without a matching site."
    ),
    "A08": "Sum rent in cents once per site that had a Completed visit and a Missed visit on the same date.",
    "A09": "How many visits took place from 0 to 29 days after their site's opening date, inclusive?",
    "A10": "How many Urban sites with at least one visit had no Completed visits?",
    "A11": "How many sites with visits had only Missed outcomes on their latest visit date?",
    "A12": "How many sites had at least one Missed visit on their most recent visit date?",
    "A13": (
        "How many sites had Missed as the outcome of their last visit? "
        "If visits share the latest date, use the visit with the highest visit ID."
    ),
    "A14": (
        "How many sites had Completed as the outcome of their first visit? "
        "If visits share the earliest date, use the visit with the lowest visit ID."
    ),
    "A15": (
        "How many sites with visits had at least one Completed visit on each of their visit dates? "
        "Other outcomes on those dates are allowed."
    ),
    "A16": (
        "Sum rent in cents once per site opened before 2025 with no visits in the first quarter of 2025. "
        "Include sites that have never had a visit."
    ),
    "R01": "How many visits were assigned to a technician named Chris?",
    "R02": "How many sites have a capacity of over 100 people?",
    "R03": "What is the total electricity cost in cents for Rural sites?",
    "R04": "How many Completed visits had a duration over one hour?",
}

GAPS: dict[str, str] = {
    "R01": "technician",
    "R02": "capacity",
    "R03": "electricity",
    "R04": "duration",
}


def rows(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Construct visit groups whose ID order and chronological order can differ."""
    rng = Random(seed)
    sites: list[tuple] = []
    pending: list[tuple] = []
    first = date(2024, 4, 1)
    for site in range(1, 191 + seed % 83):
        opened = first + timedelta(days=rng.randrange(365))
        district = rng.choice(("Lakeside", "Hilltop", "Meadow", "Old Town"))
        grade = rng.choice(("U", "R", "C"))
        rent = rng.choice((33500, 34500, 34500, 41200, 47500, 53000))
        closed = None if rng.randrange(3) else opened + timedelta(days=rng.randint(210, 390))
        sites.append((site, opened, district, grade, rent, closed))
        for offset in rng.sample(range(210), rng.randrange(5)):
            day = opened + timedelta(days=offset)
            for _ in range(rng.choice((1, 1, 2, 2, 3))):
                pending.append((site, day, rng.choice(("C", "M", "P"))))

    # Mixed same-day outcomes also occur on references that have no matching site.
    for index in range(12 + seed % 19):
        day = date(2025, 1, 1) + timedelta(days=rng.randrange(105))
        for outcome in ("C", "M", "P"):
            pending.append((9000 + index, day, outcome))
    rng.shuffle(pending)
    visits = [(number, *entry) for number, entry in enumerate(pending, 10001)]
    return sites, visits


def expected(seed: int) -> dict[str, int]:
    """Evaluate the records directly. Each date holds a list with all visits, including repeats."""
    sites, visits = rows(seed)
    keys = {site[0] for site in sites}
    events: dict[int, list[tuple[date, int, str]]] = defaultdict(list)
    result = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)

    def quarter(day: date) -> bool:
        return day.year == 2025 and day.month <= 3

    for number, site, day, outcome in visits:
        result["A03"] += outcome == "C" and quarter(day)
        result["A04"] += outcome == "P" and site not in keys
        if site in keys:
            events[site].append((day, number, outcome))

    for site, opened, _, grade, rent, closed in sites:
        log = events.get(site, [])
        result["A01"] += grade == "C" and opened.year == 2024
        result["A02"] += rent if grade == "U" and closed is None else 0
        if opened.year < 2025 and not any(quarter(day) for day, _, _ in log):
            result["A16"] += rent
        if not log:
            continue
        by_day: dict[date, list[str]] = defaultdict(list)
        for day, _, outcome in log:
            by_day[day].append(outcome)
            result["A09"] += 0 <= (day - opened).days < 30
        repeats = sum(len(outcomes) >= 2 for outcomes in by_day.values())
        mixed = sum("M" in outcomes and "C" in outcomes for outcomes in by_day.values())
        result["A05"] += repeats
        result["A06"] += repeats > 0
        result["A07"] += mixed
        result["A08"] += rent if mixed else 0
        result["A10"] += grade == "U" and all(status != "C" for _, _, status in log)
        latest = by_day[max(by_day)]
        result["A11"] += all(outcome == "M" for outcome in latest)
        result["A12"] += "M" in latest
        result["A13"] += max(log)[2] == "M"
        result["A14"] += min(log)[2] == "C"
        result["A15"] += all("C" in outcomes for outcomes in by_day.values())
    return result
