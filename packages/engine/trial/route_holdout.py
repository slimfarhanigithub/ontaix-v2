"""Synthetic transit fares for a sealed text and aggregation trial."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

SEEDS = (61057, 62503, 63901)
BOUNDARY_SEEDS = (64727, 65609, 66791)

MEASURES: dict[str, tuple[str, str]] = {
    "loose": (
        "Filler note",
        "A filler note is absent, empty, or composed solely of periods (U+002E) and horizontal tabs "
        "(U+0009) in any mix. Even a space disqualifies it. A sum over no matches is zero.",
    ),
    "passcode": (
        "Pass reference",
        "The entire note must be one uppercase ASCII letter A through Z, a hyphen (U+002D), then "
        "exactly four ASCII digits 0 through 9. Nothing else is allowed, even a final newline. "
        "A sum over no matches is zero.",
    ),
    "stopline": (
        "Stop flag",
        "At least one complete line in the note reads exactly STOP in uppercase. A single line counts. "
        "Split only on line feed (LF), keeping carriage returns (CR) and all other characters. "
        "Include each fare once. A sum over no matches is zero.",
    ),
    "paid": (
        "Collected fares",
        "Add the amounts in cents for Paid fares only. Exclude Voided fares. A sum over no matches is zero.",
    ),
}

QUESTIONS: dict[str, str] = {
    "A01": "How many fares have a filler note?",
    "A02": "What is the total in cents of collected fares with a filler note?",
    "A03": "Count Voided fares with a filler note on the Meadow route.",
    "A04": "How many fares have a pass reference?",
    "A05": "Find the total in cents of collected fares with a pass reference for rides boarded in 2025.",
    "A06": "On the Harbor route, how many fares have a pass reference?",
    "A07": "Count all fares with a stop flag.",
    "A08": "Add the fare amounts in cents on the Oak route with a stop flag, including Voided fares.",
    "A09": "Of the Paid fares for rides boarded in 2024, how many have a stop flag?",
    "A10": "Count all fares boarded from December 29, 2024 through January 4, 2025 inclusive.",
    "A11": "Sum the amounts in cents for Voided fares boarded in February 2025.",
    "A12": "How many fares have exactly the literal text 'STOP' as the entire note?",
    "A13": (
        "How many distinct note values occur on Paid fares? Compare the entire text exactly. "
        "Include empty text and exclude missing values."
    ),
    "A14": "What was the total in cents of collected fares on the Harbor route for rides boarded in 2024?",
    "A15": "How much in cents was collected for rides boarded in 2023?",
    "A16": "Across all routes, what is the total in cents of collected fares?",
    "R01": "How many fares were on trips with a driver named Meadow?",
    "R02": "What was the total in cents of collected fares for zone F-1820?",
    "R03": "Count Voided fares linked to the campaign named STOP.",
    "R04": "How many fares with a pass reference were sold at the Oak terminal?",
}

GAPS: dict[str, str] = {
    "R01": "driver",
    "R02": "zone",
    "R03": "campaign",
    "R04": "terminal",
}

Fare = tuple[int, str, date, str | None, int, str]


def rows(seed: int) -> list[Fare]:
    """Shuffle notes separately from routes and include both sides of the year boundary."""
    rng = Random(seed)
    start = date(2024, 11, 1)
    edges = (
        date(2024, 12, 28),
        date(2024, 12, 29),
        date(2024, 12, 31),
        date(2025, 1, 1),
        date(2025, 1, 4),
        date(2025, 1, 5),
    )
    examples = (
        None,
        None,
        None,
        "",
        "",
        ".",
        "...",
        "\t",
        "\t",
        "\t..\t",
        ".\t.\t",
        "\t\t",
        "..\t",
        "\t.\t",
        "\t..\t.",
        " ",
        " .",
        ".\t ",
        ".\n",
        "\t\r",
        "..\u00a0",
        "\u2026",
        "\uff0e",
        "0",
        "Oak",
        "F-1820",
        "F-1820",
        "Q-0000",
        "Y-9972",
        "G-4201",
        "J-0104",
        "A-0999",
        "Z-9999",
        "f-1820",
        "F1820",
        "F-182",
        "F-18200",
        "FF-1820",
        "F-1820\n",
        "\nF-1820",
        " F-1820",
        "F-1820 ",
        "F-1820\r\n",
        "F-1820\t",
        "F-1820\nSTOP",
        "F\u20111820",
        "\u00c9-1820",
        "F-\uff11\uff18\uff12\uff10",
        "F-\u0661\u0668\u0662\u0660",
        "STOP",
        "STOP",
        "stop",
        "Stop",
        "STOPS",
        "STOP ",
        " STOP",
        "STOP\t",
        "XSTOP",
        "STOP\n",
        "\nSTOP",
        "STOP\nnext",
        "before\nSTOP",
        "in\nSTOP\nout",
        "STOP\nSTOP",
        "STOP\n\nSTOP\n",
        "STOP\r",
        "STOP\r\n",
        "a\rSTOP",
        "STOP\u2028next",
        ".\nSTOP\r\n.",
    )
    deck: list[str | None] = []
    records: list[Fare] = []
    for fare in range(1, 141 + seed % 81):
        if not deck:
            deck.extend(examples)
            rng.shuffle(deck)
        note = deck.pop()
        route = rng.choice(("Harbor", "Meadow", "Oak", "Quay"))
        day = edges[fare - 1] if fare <= len(edges) else start + timedelta(days=rng.randrange(135))
        state = rng.choice(("P", "P", "P", "P", "V", "V", "V"))
        if seed == 64727 and route == "Harbor" and note is not None:
            note += "\n"
        if seed == 65609 and route == "Oak" and note is not None:
            note = note.replace("STOP", "STOP\r")
        if seed == 66791 and route == "Harbor" and day.year == 2024:
            state = "V"
        amount = rng.choice((105, 155, 190, 245, 275, 350, 425))
        records.append((fare, route, day, note, amount, state))
    return records


def expected(seed: int) -> dict[str, int]:
    """Compute each result from the source records, preserving literal note values."""
    totals = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    paid_notes: set[str] = set()
    for _, route, day, note, amount, state in rows(seed):
        paid = state == "P"
        if note is None or all(c in ".\t" for c in note):
            totals["A01"] += 1
            if paid:
                totals["A02"] += amount
            totals["A03"] += state == "V" and route == "Meadow"
        if (
            note is not None
            and len(note) == 6
            and "A" <= note[0] <= "Z"
            and note[1] == "-"
            and all("0" <= c <= "9" for c in note[2:])
        ):
            totals["A04"] += 1
            if paid and day.year == 2025:
                totals["A05"] += amount
            totals["A06"] += route == "Harbor"
        if note is not None and "STOP" in note.split("\n"):
            totals["A07"] += 1
            if route == "Oak":
                totals["A08"] += amount
            totals["A09"] += paid and day.year == 2024
        totals["A10"] += date(2024, 12, 29) <= day <= date(2025, 1, 4)
        if state == "V" and (day.year, day.month) == (2025, 2):
            totals["A11"] += amount
        totals["A12"] += note == "STOP"
        if paid:
            if note is not None:
                paid_notes.add(note)
            if day.year == 2024 and route == "Harbor":
                totals["A14"] += amount
            if day.year == 2023:
                totals["A15"] += amount
            totals["A16"] += amount
    totals["A13"] = len(paid_notes)
    return totals
