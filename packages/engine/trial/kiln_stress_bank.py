"""Independent raw inputs for the kiln-step release (domain 38)."""

from datetime import date, timedelta
from random import Random

_KILNS = ("Alto", "Indigo", "Violet", "Snow")
_BLANK = (None, "", " ", "\t", " \t \t")
_LOGS = (
    "HOLD",
    " HOLD",
    "HOLD\t",
    "hold",
    "HOLD\r\nclear",
    "inspect\nHOLD\nclear",
    "\n",
    "\r",
    "\u00a0",
    "glaze test",
    "pinholes",
    "rack 7",
    "cool slowly",
)


def population(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Return no parents and unfiltered kiln steps, including Cobalt."""
    if type(seed) is not int or seed not in range(130, 142):
        raise ValueError("kiln seed must be an integer from 130 through 141")

    rng = Random(seed)
    rows = []
    end = date(2024, 3, 6) if seed < 137 else date(2026, 1, 4)
    step_id = seed * 10000

    def add(lot, age, stage, tiles, cents, log, kiln):
        nonlocal step_id
        step_id += rng.randint(1, 19)
        day = (end - timedelta(days=age)).isoformat()
        blank = log is None or log.strip(" \t") == ""
        rows.append((step_id, seed * 1000 + lot, day, stage, tiles, cents, log, kiln, blank))

    # The hidden event shares a lot with visible activity when present.
    # Its date is outside the visible horizon, even for the dense schedules.
    add(1, -21, "R", 1000, -99999, "HOLD", "Cobalt")
    if seed == 130:
        return [], rows
    if seed == 131:
        # Quantity-free adjustments, including a same-day return transfer.
        add(1, 0, "F", 0, 249, "", "Indigo")
        add(1, 0, "W", 0, -250, "recheck", "Snow")
        add(1, 0, "G", 0, 1, "\t", "Indigo")
        add(2, 7, "D", 0, -345, None, "Alto")
    elif seed == 132:
        # No firing or glazing. One lot has no written log.
        add(1, 5, "D", 61, 305, "check", "Alto")
        add(1, 5, "R", 2, -703, "HOLD", "Alto")
        add(2, 0, "W", 19, -25, None, "Violet")
        add(3, 15, "D", 15, 0, "\t ", "Snow")
        add(3, 0, "W", 4, 71, "\n", "Snow")
    elif seed == 133:
        # Half-basis-point boundary, later blank logs and out-of-order entry.
        add(1, 1, "W", 7, 116, "HOLD", "Snow")
        add(1, 1, "G", 31, -116, "cleared", "Indigo")
        add(1, 0, "F", 1, -1, " \t", "Snow")
        add(1, 13, "D", 27, 1, "batch 4", "Violet")
        add(2, 14, "R", 9, 99999, "hold", "Alto")
        add(2, 6, "W", 13, -150, None, "Indigo")
    elif seed == 134:
        # Proportional rejects with different totals. Release order and
        # alphabetical order disagree for these two kilns.
        for lot, kiln, scale in ((1, "Violet", 7), (2, "Snow", 4)):
            add(lot, 8, "D", 9 * scale, 217 * scale, "\t ", kiln)
            add(lot, 7, "F", 9 * scale, -35 * scale, "rack 7", kiln)
            add(lot, 6, "R", 2 * scale, -78 * scale, "HOLD", kiln)
        add(3, 0, "G", 64, -1200, "", "Alto")
        add(4, 7, "R", 0, 173, "credit", "Indigo")
    elif seed == 135:
        # Near-equal proportions and an exact cancellation in a different lot.
        add(1, 14, "F", 498, 2350, "batch 1", "Alto")
        add(1, 13, "R", 497, -1760, "chip", "Alto")
        add(2, 7, "G", 499, 6900, "rack 8", "Indigo")
        add(2, 6, "R", 498, -7600, "HOLD\r", "Indigo")
        add(3, 0, "F", 1000, -99999, "\n", "Violet")
        add(3, 0, "W", 0, 99999, "\u00a0", "Violet")
    elif seed == 136:
        # Split identical daily loads differently. Boundary adjustments
        # straddle leap day without adding tiles.
        for lot, age in enumerate((13, 7, 6, 0), 1):
            part = (97, 3, 50, 50)[lot - 1]
            add(lot, age, "F", part, 101 * lot, None, "Snow")
            add(lot, age, "G", 100 - part, -128 * lot, "HOLD\n", "Alto")
        add(1, 14, "D", 0, 843, "", "Snow")
        add(4, 8, "D", 0, -209, "\t", "Indigo")
        add(4, 1, "W", 0, 907, "rebook", "Violet")
    else:
        # Schedules vary in lot size, date clustering and preferred kiln.
        count, span = ((17, 40), (54, 9), (111, 63), (224, 18), (408, 92))[seed - 137]
        lot = 0
        while count:
            lot += 1
            stages = rng.choice(("D", "F", "DFG", "DGFR", "FGWGF", "DFGRWGF"))[:count]
            count -= len(stages)
            age = 0 if lot == 1 else rng.randrange(span)
            kiln = rng.choice(_KILNS)
            size = rng.choice((12, 24, 48, 96, 144, 240, rng.randint(1, 1000)))
            blank_chance = rng.choice((0.0, 0.1, 0.5, 0.8, 1.0))
            for stage in stages:
                if rng.random() < 0.24:
                    kiln = rng.choice(_KILNS)
                log = rng.choice(_BLANK if rng.random() < blank_chance else _LOGS)
                tiles = rng.randint(1, size) if stage in "RW" else size
                if rng.random() < 0.1:
                    tiles = 0
                cents = rng.randint(-7, 9) * tiles + rng.randint(-120, 120)
                if stage == "R":
                    cents = -abs(cents)
                add(lot, age, stage, tiles, cents, log, kiln)
                age = max(0, age - rng.choice((0, 0, 1, 2, 4)))

    rng.shuffle(rows)
    return [], rows
