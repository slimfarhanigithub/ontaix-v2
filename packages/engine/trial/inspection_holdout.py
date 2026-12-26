"""Synthetic inspection histories for an independent vocabulary and aggregation trial."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

SEEDS = (24371, 25579, 26669)
BOUNDARY_SEEDS = (27407, 28603, 29629)

GLOSSARY = (
    "Clearance yield counts Passed inspections per 1,000 Passed or Failed inspections. "
    "Only inspections with a recorded check date enter either count. "
    "Round down to an integer. The yield is undefined if none qualify.",
    "Lapse frequency counts Passed or Failed inspections checked strictly after their scheduled day "
    "per 1,000 non-cancelled inspections, including Pending and those without check dates in the base. "
    "Round down to an integer. The frequency is undefined if none qualify.",
    "A missing mark means no value was stored. Empty text counts as a stored value.",
    "An invalid mark is missing, empty or composed solely of ordinary spaces (U+0020), horizontal tabs "
    "(U+0009) or both. Any other character makes the mark valid.",
)

ALIASES = {"tag": "Tag records the mark assigned to an inspection."}

QUESTIONS: dict[str, str] = {
    "A01": "What was the overall clearance yield?",
    "A02": "Calculate clearance yield for the Harbor district.",
    "A03": "For inspections scheduled from October through December 2024, what was the clearance yield?",
    "A04": "Calculate lapse frequency for the entire inspection list.",
    "A05": "What was the lapse frequency in the Harbor district?",
    "A06": "Find the lapse frequency for inspections scheduled from October through December 2024.",
    "A07": "How many inspections have an invalid mark?",
    "A08": "Add the fees in cents for all inspections with a missing mark.",
    "A09": "How many inspections have a valid mark?",
    "A10": "Count Failed inspections with a missing mark.",
    "A11": "How many Passed inspections have an invalid mark even though the mark is not missing?",
    "A12": "How many inspections in the Hill district were scheduled in 2024?",
    "A13": "Sum fees in cents for inspections checked on the scheduled day, regardless of result.",
    "A14": (
        "Count inspections whose stored tag is empty after removing only ordinary spaces (U+0020). "
        "Exclude inspections where no tag value was stored."
    ),
    "A15": "How many inspections lack a stored tag value? Exclude empty strings and all other stored text.",
    "A16": (
        "Per 1,000 inspections in total, how many Passed? Include Pending, Cancelled and undated "
        "inspections in the denominator. Round down to a whole number."
    ),
    "R01": "What was the clearance yield for buildings with a basement?",
    "R02": "What was the lapse frequency for inspections assigned to an inspector named Blair?",
    "R03": "How many inspections with an invalid mark required a permit?",
    "R04": "How many Cancelled inspections in the Hill district led to a refund?",
}

GAPS: dict[str, str] = {
    "R01": "basement",
    "R02": "inspector",
    "R03": "permit",
    "R04": "refund",
}

Inspection = tuple[int, str, date, date | None, str, str | None, int]


def rows(seed: int) -> list[Inspection]:
    """Build appointments including rescheduling, missing check dates and literal whitespace."""
    rng = Random(seed)
    start = date(2024, 9, 1)
    records: list[Inspection] = []
    for number in range(1, rng.randint(220, 370) + 1):
        district = rng.choice(("Harbor", "Harbor", "Hill", "Grove", "Ridge"))
        scheduled = start + timedelta(days=rng.randrange(212))
        result = rng.choice(("P", "P", "P", "P", "F", "F", "F", "X", "O", "O"))
        # Reopened or cancelled appointments can retain a previous check date.
        lag = rng.choice((-7, -1, 0, 0, 0, 1, 2, 5, 10))
        missing = rng.random() < (0.73 if result in ("X", "O") else 0.17)
        checked = None if missing else scheduled + timedelta(days=lag)

        if seed == 27407 and district == "Harbor":
            checked = None
        if scheduled.year == 2024 and scheduled.month >= 10:
            if seed == 28603:
                result = "X"
            elif seed == 29629 and result == "P":
                result = "F"

        label = f"{district[0]}-{rng.randrange(10, 87)}"
        tag = rng.choice(
            (
                None,
                None,
                None,
                "",
                "  ",
                "\t",
                "\t  \t",
                " \t ",
                "\r",
                "\n",
                " \r\n ",
                "\u00a0",
                "\t\u00a0 ",
                label,
                f" {label} ",
                "A\tB",
                "P",
                "O",
                "N/A",
            )
        )
        fee = rng.choice((875, 1625, 2250, 3775, 4875, 6110))
        records.append((number, district, scheduled, checked, result, tag, fee))
    return records


def expected(seed: int) -> dict[str, int | None]:
    """Score only the records provided. A missing denominator leaves the rate undefined."""
    records = rows(seed)
    base = [0] * 6
    hits = [0] * 6
    counts = dict.fromkeys((f"A{i:02}" for i in range(7, 17)), 0)
    for _, district, scheduled, checked, result, tag, fee in records:
        in_quarter = date(2024, 10, 1) <= scheduled < date(2025, 1, 1)
        for i, applies in enumerate((True, district == "Harbor", in_quarter)):
            if not applies:
                continue
            if result in ("P", "F") and checked is not None:
                base[i] += 1
                hits[i] += result == "P"
            if result != "X":
                base[i + 3] += 1
                hits[i + 3] += result in ("P", "F") and checked is not None and checked > scheduled

        invalid = tag is None or all(char in (" ", "\t") for char in tag)
        counts["A07"] += invalid
        if tag is None:
            counts["A08"] += fee
        counts["A09"] += not invalid
        counts["A10"] += result == "F" and tag is None
        counts["A11"] += result == "P" and invalid and tag is not None
        counts["A12"] += district == "Hill" and scheduled.year == 2024
        if checked == scheduled:
            counts["A13"] += fee
        counts["A14"] += tag is not None and not tag.replace(" ", "")
        counts["A15"] += tag is None
        counts["A16"] += result == "P"
    counts["A16"] = counts["A16"] * 1000 // len(records)
    scores: dict[str, int | None] = {
        f"A{i + 1:02}": hit * 1000 // base[i] if base[i] else None for i, hit in enumerate(hits)
    }
    scores.update(counts)
    return scores
