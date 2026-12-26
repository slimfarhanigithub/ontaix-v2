"""Synthetic parcels and scan histories for an independent aggregate drafting trial."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from random import Random

QUESTIONS: dict[str, str] = {
    "A01": "What is the number of Standard parcels in the South region?",
    "A02": "What is the combined fee in cents for Express parcels accepted from January through March 2025?",
    "A03": "Count all Returned scan records in February 2025, even those with no matching parcel.",
    "A04": "How many Express parcels lack a promised date?",
    "A05": "Per 1,000 parcels, how many used Standard service? Round down to a whole number.",
    "A06": "Count the Delayed scan records whose parcel ID is absent from the parcel list.",
    "A07": "What are the total fees in cents for parcels without any scans?",
    "A08": (
        "Count parcels with both Delayed and Returned scans in any order, including on the same day. "
        "Count each matching parcel record once."
    ),
    "A09": (
        "Count Delivered scan records dated one to three days after the matched parcel's promised date, "
        "inclusive. Skip parcels with no promised date."
    ),
    "A10": (
        "What is the total fee in cents for Standard parcels with a Delivered scan and no Delayed scans? "
        "Include each parcel's fee just once."
    ),
    "A11": (
        "How many parcels in the parcel list have Delivered scans on two or more different dates? "
        "Count a parcel only once."
    ),
    "A12": (
        "Add the fee in cents once for each parcel that had two or more Delayed scans on a single date, "
        "even if that happened on several dates. What is the total?"
    ),
    "A13": (
        "How many parcels had their earliest Delivered scan exactly on their promised date? "
        "Leave out missing promises and count each parcel only once."
    ),
    "A14": (
        "For how many parcels in the parcel list were all scans on their first scan date Delayed? "
        "Ignore parcels with no scans."
    ),
    "A15": (
        "For each parcel with scans, choose its lowest scan ID on its most recent scan date. "
        "What is the total fee in cents of the parcels whose chosen scan was Returned?"
    ),
    "A16": (
        "Count distinct parcels in the parcel list with at least one day when they had scans and every "
        "scan that day was Returned. Other days can have any outcomes."
    ),
    "A17": (
        "Count distinct parcels in the parcel list with a Delayed scan followed on a strictly later date "
        "by a Delivered scan. Other scans may intervene."
    ),
    "A18": (
        "Select the highest scan ID on each parcel's earliest scan date. "
        "Sum the parcel fees in cents for which that selected scan was Delayed."
    ),
    "A19": (
        "Out of all parcels with a promised date, including unscanned ones, how many per 1,000 had at "
        "least one Delivered scan on or before that date? Count parcels once and round down to an integer."
    ),
    "A20": (
        "Among all scan records matched to Express parcels, how many per 1,000 have outcome Returned? "
        "Count individual scans and round down to an integer."
    ),
    "R01": "How many Standard parcels have a weight above five kilograms?",
    "R02": "Count Delivered scans recorded by a courier named Taylor.",
    "R03": "How many parcels with no scans had insurance?",
    "R04": "How many Returned scans occurred at a depot named Central?",
}

GAPS: dict[str, str] = {
    "R01": "weight",
    "R02": "courier",
    "R03": "insurance",
    "R04": "depot",
}


def rows(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Construct two tables with repeated fees, tied scans and unmatched references."""
    rng = Random(seed)
    first = date(2024, 12, 1)
    parcels: list[tuple] = []
    pending: list[tuple] = []

    def history(parcel: int, accepted: date, days: int) -> None:
        for offset in rng.sample(range(13), days):
            day = accepted + timedelta(days=offset)
            for _ in range(rng.choice((1, 1, 2, 2, 3))):
                pending.append((parcel, day, rng.choice(("D", "L", "R"))))

    for parcel in range(1, 181 + seed % 55):
        accepted = first + timedelta(days=rng.randrange(151))
        region = rng.choice(("North", "South", "East", "West"))
        service = rng.choice(("S", "E"))
        fee = rng.choice((525, 700, 825, 900, 1200))
        promised = accepted + timedelta(days=rng.randint(1, 7)) if rng.randrange(4) else None
        parcels.append((parcel, accepted, region, service, fee, promised))
        history(parcel, accepted, rng.randrange(6))

    for index in range(15 + seed % 11):
        history(5000 + index, first + timedelta(days=rng.randrange(151)), rng.randint(1, 4))
    rng.shuffle(pending)
    scans = [(number, *entry) for number, entry in enumerate(pending, 10001)]
    return parcels, scans


def expected(seed: int) -> dict[str, int]:
    """Compute each result directly from dated records. Retain duplicate scans."""
    parcels, scans = rows(seed)
    result = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    histories: dict[int, list[tuple[date, int, str]]] = defaultdict(list)
    known = {parcel[0] for parcel in parcels}
    for number, parcel, day, outcome in scans:
        result["A03"] += outcome == "R" and day.year == 2025 and day.month == 2
        if parcel not in known:
            result["A06"] += outcome == "L"
        else:
            histories[parcel].append((day, number, outcome))

    standard = promises = on_time = express_scans = returns = 0
    for parcel, accepted, region, service, fee, promised in parcels:
        events = histories[parcel]
        standard += service == "S"
        promises += promised is not None
        result["A01"] += service == "S" and region == "South"
        if service == "E":
            if accepted.year == 2025 and accepted.month <= 3:
                result["A02"] += fee
            result["A04"] += promised is None
            express_scans += len(events)
            returns += sum(outcome == "R" for _, _, outcome in events)
        if not events:
            result["A07"] += fee
            continue

        by_day: dict[date, Counter[str]] = defaultdict(Counter)
        for day, _, outcome in events:
            by_day[day][outcome] += 1
            if promised is not None and outcome == "D":
                result["A09"] += 1 <= (day - promised).days <= 3

        delivered = {day for day, counts in by_day.items() if counts["D"]}
        delayed = {day for day, counts in by_day.items() if counts["L"]}
        result["A08"] += bool(delayed) and any(counts["R"] for counts in by_day.values())
        if service == "S" and delivered and not delayed:
            result["A10"] += fee
        result["A11"] += len(delivered) >= 2
        if any(counts["L"] >= 2 for counts in by_day.values()):
            result["A12"] += fee
        if delivered and promised is not None:
            result["A13"] += min(delivered) == promised
            on_time += min(delivered) <= promised
        first, last = min(by_day), max(by_day)
        result["A14"] += set(by_day[first]) == {"L"}
        if min(event for event in events if event[0] == last)[2] == "R":
            result["A15"] += fee
        result["A16"] += any(set(counts) == {"R"} for counts in by_day.values())
        result["A17"] += any(earlier < later for earlier in delayed for later in delivered)
        if max(event for event in events if event[0] == first)[2] == "L":
            result["A18"] += fee

    result["A05"] = standard * 1000 // len(parcels)
    result["A19"] = on_time * 1000 // promises
    result["A20"] = returns * 1000 // express_scans
    return result
