"""Synthetic packaging batches with literal, multiline and absent marks."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

SEEDS = (51133, 52361, 53859)
BOUNDARY_SEEDS = (54629, 55717, 56821)

MEASURES: dict[str, tuple[str, str]] = {
    "blank": (
        "Blank mark",
        "The mark is absent, empty or made entirely of ordinary ASCII spaces and underscores, "
        "alone or mixed. Any other character rules it out.",
    ),
    "exact": (
        "Bare code",
        "The whole mark is exactly two ASCII capitals A through Z followed by three ASCII digits "
        "0 through 9. No other characters are allowed, even a final line break.",
    ),
    "line": (
        "Code line",
        "At least one whole line of the mark consists of two ASCII capitals A through Z followed by "
        "three ASCII digits 0 through 9. Split only on line feed (LF). Preserve carriage returns (CR) "
        "and all other characters. A single line qualifies too. Include each batch once.",
    ),
    "word": (
        "Hold line",
        "At least one whole line of the mark reads exactly HOLD in uppercase. Split only on line feed "
        "(LF). Preserve carriage returns (CR) and all other characters. A single line qualifies too. "
        "Include each batch once.",
    ),
}

QUESTIONS: dict[str, str] = {
    "A01": "How many batches have a blank mark?",
    "A02": "At the Shore station, how many pieces in total were in batches with a blank mark?",
    "A03": "Count batches with a blank mark packed in July 2025.",
    "A04": "How many batches have a bare code as their mark?",
    "A05": "Sum the pieces in batches with a bare code at the Pine station.",
    "A06": "For batches packed in the third quarter of 2025, how many have a bare code?",
    "A07": "Count all batches with a code line.",
    "A08": "How many batches have a hold line?",
    "A09": "How many pieces in total were in batches packed in August 2025 with a hold line?",
    "A10": "Count batches whose entire mark is the literal uppercase text 'HOLD' with nothing else.",
    "A11": "How many batches have no stored mark value? Exclude empty strings and all other text.",
    "A12": "Sum the pieces in batches whose entire mark equals the literal text 'AB123' exactly.",
    "R01": "How many batches came from supplier AB123?",
    "R02": "How many pieces were packed by an operator named Pine?",
    "R03": "Count batches with a blank mark whose destination was Shore.",
    "R04": "How many batches belong to production lot HOLD?",
}

GAPS: dict[str, str] = {
    "R01": "supplier",
    "R02": "operator",
    "R03": "destination",
    "R04": "lot",
}

Mark = tuple[int, str, date, str | None, int]


def rows(seed: int) -> list[Mark]:
    """Shuffle complete sets of examples to retain literal edge cases on every run."""
    rng = Random(seed)
    start = date(2025, 6, 1)
    examples = (
        None,
        None,
        None,
        "",
        " ",
        "   ",
        "_",
        "__",
        " _ ",
        "_  _",
        "\t",
        "\u00a0",
        " \t_",
        "_\n",
        "\n",
        "__\r",
        "_\u2003_",
        " _x_",
        "0",
        "NULL",
        "AB123",
        "AB123",
        "ZX000",
        "XY987",
        "CC050",
        "HH999",
        "BB011",
        "AB12",
        "A1234",
        "AB1230",
        "XAB123",
        "Ab123",
        "ab123",
        "ÉB123",
        "AB１２３",
        "AB١٢٣",
        "AB123 ",
        " AB123",
        "AB123\t",
        "AB123\n",
        "\nAB123",
        "AB123\r\n",
        "AB123\r",
        "AX027\nbox",
        "box\nQQ301",
        "box\nRY007\nend",
        "XY123\nAB123",
        "AB123\nAB123\n",
        "AB123\u2028box",
        "other\rAB123",
        "AB123\nHOLD",
        "HOLD\nAB123\nHOLD",
        "HOLD",
        "HOLD",
        "hold",
        "Hold",
        "HOLDER",
        "ON HOLD",
        " HOLD",
        "HOLD ",
        "HOLD\r",
        "\nHOLD",
        "HOLD\n",
        "HOLD\r\n",
        "HOLD\ncheck",
        "x\nHOLD\ny",
        "x\nHOLD",
        "HOLD\nHOLD",
        "x\rHOLD",
        "HOLD\u2028x",
        "HOLD\t",
        "HOLD\n\nHOLD",
        "HOLD\r\nkeep",
    )
    deck: list[str | None] = []
    records: list[Mark] = []
    for batch in range(1, 161 + seed % 81):
        if not deck:
            deck.extend(examples)
            rng.shuffle(deck)
        mark = deck.pop()
        station = rng.choice(("Shore", "Pine", "Vale", "Lake"))
        packed = start + timedelta(days=rng.randrange(153))
        if seed == 54629 and station == "Pine" and mark is not None:
            mark += "\n"
        if seed == 55717 and packed.month == 7:
            mark = (mark or "") + "\u00a0"
        if seed == 56821 and packed.month == 8 and mark is not None:
            mark = mark.replace("HOLD", "HOLD\r")
        pieces = rng.choice((8, 15, 24, 30, 48, 96, 125))
        records.append((batch, station, packed, mark, pieces))
    return records


def expected(seed: int) -> dict[str, int]:
    """Apply the character and date rules directly, counting each matching batch once."""

    def code(text: str) -> bool:
        return (
            len(text) == 5
            and all("A" <= c <= "Z" for c in text[:2])
            and all("0" <= c <= "9" for c in text[2:])
        )

    totals = dict.fromkeys((key for key in QUESTIONS if key not in GAPS), 0)
    for _, station, day, mark, pieces in rows(seed):
        if mark is None or all(c in {" ", "_"} for c in mark):
            totals["A01"] += 1
            if station == "Shore":
                totals["A02"] += pieces
            totals["A03"] += day.year == 2025 and day.month == 7
        if mark is None:
            totals["A11"] += 1
            continue
        if code(mark):
            totals["A04"] += 1
            if station == "Pine":
                totals["A05"] += pieces
            totals["A06"] += date(2025, 7, 1) <= day < date(2025, 10, 1)
        lines = mark.split("\n")
        totals["A07"] += any(code(line) for line in lines)
        if "HOLD" in lines:
            totals["A08"] += 1
            if day.year == 2025 and day.month == 8:
                totals["A09"] += pieces
        totals["A10"] += mark == "HOLD"
        if mark == "AB123":
            totals["A12"] += pieces
    return totals
