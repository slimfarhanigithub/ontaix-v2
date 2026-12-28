"""Synthetic print jobs with overlapping docket and account identifiers."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

SEEDS = (41027, 42247, 43591)
BOUNDARY_SEEDS = (44657, 45887, 46919)

MEASURES: dict[str, tuple[str, str]] = {
    "timely": (
        "On-time completion",
        "Among Completed jobs with both promised and finish dates, count jobs finished on or before "
        "the promised date per 1,000 such jobs. Round down. Undefined when no jobs qualify.",
    ),
    "dated": (
        "Scheduling coverage",
        "Among all Completed or Pending jobs, count those with a promised date per 1,000 such jobs, "
        "regardless of finish date. Round down. Undefined when no jobs qualify.",
    ),
    "missing": (
        "Absent dockets",
        "Count jobs with no stored docket value. Even an empty string counts as stored.",
    ),
    "unusable": (
        "Unusable dockets",
        "Count jobs with no stored docket, an empty docket or one made only of ASCII spaces (U+0020) "
        "and hyphens (U+002D) in any mix. Any other character, including a tab or newline, is valid.",
    ),
    "volume": (
        "Job count",
        "Count every job across all states, including Cancelled jobs.",
    ),
    "fees": (
        "Total fees",
        "Add fees in cents across all states, including Cancelled jobs. Use zero if no jobs match.",
    ),
}

QUESTIONS: dict[str, str] = {
    "A01": "What is the overall on-time completion rate?",
    "A02": "Report on-time completion for the Cobalt press.",
    "A03": "What is scheduling coverage across all presses?",
    "A04": "For jobs submitted in September 2025, what was the scheduling coverage?",
    "A05": "How many jobs have an absent docket?",
    "A06": "Count all unusable dockets.",
    "A07": "Among Pending jobs, how many have no stored docket value? Exclude empty strings.",
    "A08": "Count unusable dockets for jobs submitted to the Amber press in the third quarter of 2025.",
    "A09": "How many jobs have docket K17?",
    "A10": "What are the total fees in cents for jobs with docket B26?",
    "I01": "What is the on-time completion rate for account code B26?",
    "I02": "What are the total fees in cents for jobs with account code B26?",
    "I03": "How many jobs have account code K17?",
    "I04": "Count unusable dockets for jobs with account code K17.",
    "R01": "How many jobs have invoice code K17?",
    "R02": "What are the total fees in cents for jobs with shipment code B26?",
    "R03": "What is scheduling coverage for jobs assigned to an operator named Amber?",
    "R04": "Count unusable dockets for jobs with campaign code B26.",
}

GAPS: dict[str, str] = {
    "R01": "invoice",
    "R02": "shipment",
    "R03": "operator",
    "R04": "campaign",
}

Job = tuple[int, str, date, date | None, date | None, str, str | None, int, str]


def rows(seed: int) -> list[Job]:
    """Draw dockets independently of accounts, preserving whitespace and old finish dates."""
    rng = Random(seed)
    first = date(2025, 6, 1)
    records: list[Job] = []
    for job in range(1, 181 + seed % 71):
        press = rng.choice(("Cobalt", "Amber", "Sable", "Ivory"))
        account = rng.choice(("K17", "K17", "K17", "B26", "B26", "J41", "R50", "S73", "T91"))
        submitted = first + timedelta(days=rng.randrange(183))
        state = rng.choice(("C", "C", "C", "C", "C", "P", "P", "P", "X", "X"))
        if seed == 45887 and submitted.month == 9:
            state = "X"

        target = submitted + timedelta(days=rng.choice((1, 2, 3, 5, 7)))
        promised = None if rng.random() < 0.26 else target
        if (seed == 44657 and press == "Cobalt") or (seed == 46919 and submitted.month == 9):
            promised = None
        delay = rng.choice((-1, 0, 0, 1, 2, 3))
        if seed == 45887 and press == "Cobalt":
            delay = rng.randint(1, 4)
        # Reopened or cancelled orders can retain an earlier finish date.
        finished = target + timedelta(days=delay)
        if rng.random() < (0.17 if state == "C" else 0.71) or (seed == 46919 and account == "B26"):
            finished = None

        docket = rng.choice(
            (
                None,
                None,
                None,
                "",
                " ",
                "   ",
                "-",
                "--",
                "-  -",
                " - ",
                "\t",
                "\n",
                " -\t- ",
                "\r\n",
                "\u00a0",
                "\u2013",
                "K17",
                "K17",
                "K17",
                "B26",
                "B26",
                "B26",
                " K17 ",
                "B26-",
                "0",
                f"D-{rng.randint(100, 999)}",
            )
        )
        if seed == 45887 and state == "P" and rng.random() < 0.6:
            docket = None
        if docket is None and (seed == 46919 or (seed == 44657 and state == "P")):
            docket = ""
        fee = rng.choice((395, 745, 840, 1350, 2100, 3325, 5100))
        records.append((job, press, submitted, promised, finished, state, docket, fee, account))
    return records


def expected(seed: int) -> dict[str, int | None]:
    """Compute each result from the source jobs without assuming an identifier mapping."""
    records = rows(seed)

    def on_time(group: list[Job]) -> int | None:
        eligible = hits = 0
        for _, _, _, promised, finished, state, _, _, _ in group:
            if state == "C" and promised is not None and finished is not None:
                eligible += 1
                hits += finished <= promised
        return hits * 1000 // eligible if eligible else None

    def coverage(group: list[Job]) -> int | None:
        scheduled = [job[3] for job in group if job[5] in {"C", "P"}]
        return sum(d is not None for d in scheduled) * 1000 // len(scheduled) if scheduled else None

    def unusable(docket: str | None) -> bool:
        return docket is None or all(c in {" ", "-"} for c in docket)

    return {
        "A01": on_time(records),
        "A02": on_time([r for r in records if r[1] == "Cobalt"]),
        "A03": coverage(records),
        "A04": coverage([r for r in records if r[2].year == 2025 and r[2].month == 9]),
        "A05": sum(r[6] is None for r in records),
        "A06": sum(unusable(r[6]) for r in records),
        "A07": sum(r[5] == "P" and r[6] is None for r in records),
        "A08": sum(
            unusable(r[6])
            for r in records
            if r[1] == "Amber" and date(2025, 7, 1) <= r[2] < date(2025, 10, 1)
        ),
        "A09": sum(r[6] == "K17" for r in records),
        "A10": sum(r[7] for r in records if r[6] == "B26"),
        "I01": on_time([r for r in records if r[8] == "B26"]),
        "I02": sum(r[7] for r in records if r[8] == "B26"),
        "I03": sum(r[8] == "K17" for r in records),
        "I04": sum(r[8] == "K17" and unusable(r[6]) for r in records),
    }
