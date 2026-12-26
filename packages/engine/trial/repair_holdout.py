"""Synthetic repair records and independent references for the drafting trial."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

SEEDS = (17011, 18233, 19373)
BOUNDARY_SEEDS = (20711, 21929, 23017)

GLOSSARY = (
    "Punctuality counts completions on or before the promised date per 1,000 Finished repairs "
    "with both dates recorded. Round down. It is undefined without eligible repairs.",
    "Booking coverage counts repairs with a promised date per 1,000 Open or Finished repairs, "
    "regardless of completion date. Round down. It is undefined without eligible repairs.",
    "For repair tickets, an absent slip means no value was stored. Even empty text counts as stored.",
    "An unusable slip means the service slip is absent, empty, or made entirely of spaces, "
    "tabs or a mixture of the two.",
)

QUESTIONS: dict[str, str] = {
    "A01": "What is punctuality across all repairs?",
    "A02": "What is punctuality at the Cedar shop?",
    "A03": "What is punctuality for repairs opened in March 2025?",
    "A04": "What is booking coverage across all repairs?",
    "A05": "What is booking coverage at the Cedar shop?",
    "A06": "What is booking coverage for repairs opened in April 2025?",
    "A07": "Count repairs with an absent slip.",
    "A08": "Count repairs with an unusable slip.",
    "A09": "What is the total cost in cents of Finished repairs with an unusable slip?",
    "A10": "How many Open repairs have an absent slip?",
    "A11": "How many Cancelled repairs have an unusable slip that is not an absent slip?",
    "A12": "How many repairs at the Maple shop were opened in February 2025?",
    "A13": "What is the combined cost in cents of Cancelled repairs?",
    "A14": "Count repairs whose stored ticket is exactly the empty string, before any trimming.",
    "A15": "How many Finished repairs have a promised date but no completion date?",
    "A16": (
        "Among all repairs, including Cancelled and Open repairs, how many per 1,000 have a promised "
        "date? Round down to a whole number."
    ),
    "R01": "What is punctuality for repairs handled by a technician named Taylor?",
    "R02": "What is booking coverage for repairs under warranty?",
    "R03": "How many repairs with unusable slips were paid by customers using a coupon?",
    "R04": "What is the total cost in cents of Open repairs for the appliance brand Zenith?",
}

GAPS: dict[str, str] = {
    "R01": "technician",
    "R02": "warranty",
    "R03": "coupon",
    "R04": "brand",
}

Repair = tuple[int, str, date, date | None, date | None, str, str | None, int]


def rows(seed: int) -> list[Repair]:
    """Generate records with incomplete dates, retained history and untrimmed text."""
    rng = Random(seed)
    first = date(2025, 1, 1)
    records: list[Repair] = []
    for number in range(1, 241 + seed % 181):
        shop = rng.choice(("Cedar", "Maple", "Ash", "Elm"))
        opened = first + timedelta(days=rng.randrange(151))
        state = rng.choice(("F", "F", "F", "F", "O", "O", "X"))
        if seed == 21929 and opened.month == 4:
            state = "X"

        target = opened + timedelta(days=rng.randint(3, 10))
        promised = None if rng.randrange(5 if state != "X" else 2) == 0 else target
        # Some reopened or subsequently cancelled jobs retain an earlier completion date.
        finished = target + timedelta(days=rng.randint(-3, 4))
        if rng.randrange(10) < (2 if state == "F" else 8):
            finished = None
        if seed == 20711 and shop == "Cedar":
            promised = None
        if seed == 23017 and opened.month == 3:
            finished = None

        code = f"T-{rng.randrange(100, 999)}"
        ticket = rng.choice((None, None, "", " ", "   ", "\t", " \t ", "0", "NULL", code, f" {code}\t"))
        if seed == 21929 and state == "O":
            ticket = None
        if seed == 23017 and state == "O" and ticket is None:
            ticket = ""
        cost = rng.choice((1200, 3400, 5600, 9000, 11995))
        records.append((number, shop, opened, promised, finished, state, ticket, cost))
    return records


def expected(seed: int) -> dict[str, int | None]:
    """Calculate from the rows alone. Preserve the difference between zero and undefined."""
    records = rows(seed)
    cedar = [r for r in records if r[1] == "Cedar"]
    march = [r for r in records if r[2].year == 2025 and r[2].month == 3]
    april = [r for r in records if r[2].year == 2025 and r[2].month == 4]

    def punctuality(group: list[Repair]) -> int | None:
        eligible = hits = 0
        for _, _, _, promised, finished, state, _, _ in group:
            if state == "F" and promised is not None and finished is not None:
                eligible += 1
                hits += finished <= promised
        return hits * 1000 // eligible if eligible else None

    def coverage(group: list[Repair]) -> int | None:
        active = [r for r in group if r[5] in {"O", "F"}]
        return sum(r[3] is not None for r in active) * 1000 // len(active) if active else None

    unusable = [r for r in records if r[6] is None or not r[6].strip(" \t")]
    return {
        "A01": punctuality(records),
        "A02": punctuality(cedar),
        "A03": punctuality(march),
        "A04": coverage(records),
        "A05": coverage(cedar),
        "A06": coverage(april),
        "A07": sum(r[6] is None for r in records),
        "A08": len(unusable),
        "A09": sum(r[7] for r in unusable if r[5] == "F"),
        "A10": sum(r[5] == "O" and r[6] is None for r in records),
        "A11": sum(r[5] == "X" and r[6] is not None for r in unusable),
        "A12": sum(r[1] == "Maple" and r[2].year == 2025 and r[2].month == 2 for r in records),
        "A13": sum(r[7] for r in records if r[5] == "X"),
        "A14": sum(r[6] == "" for r in records),
        "A15": sum(r[5] == "F" and r[3] is not None and r[4] is None for r in records),
        "A16": sum(r[3] is not None for r in records) * 1000 // len(records),
    }
