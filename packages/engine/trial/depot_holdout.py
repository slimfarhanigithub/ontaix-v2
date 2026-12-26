"""Synthetic receiving records and an independent parcel-level answer key."""

import random
import re
from datetime import date, timedelta

SEEDS = (80317, 81701, 82811)
BOUNDARY_SEEDS = (83431, 84107, 85513)

MEASURES = {
    "cage_tag": (
        "Cage tag",
        (
            "A parcel has a Cage tag when its entire intake message consists of the literal "
            "uppercase prefix 'CG-', exactly three digits from 0 to 9, then exactly one "
            "uppercase letter from A to Z. Only ASCII characters are valid. Any other "
            "character, even a final line break, disqualifies the message."
        ),
    ),
    "seal_release": (
        "Seal release",
        (
            "A parcel has a Seal release when its entire intake message is exactly 'Seal OK' "
            "or 'Seal waived'. Case matters. Extra spaces or line breaks disqualify it."
        ),
    ),
    "ramp_scan": (
        "Ramp scan",
        (
            "A parcel has a Ramp scan when at least one complete line anywhere in its "
            "intake message reads exactly 'Ramp checked', with that capitalization. "
            "Only a line feed (LF) separates lines. Carriage returns and spaces are part of "
            "the line. The first and last lines count, including a message of just one line. "
            "Each qualifying parcel counts once."
        ),
    ),
    "floor_load": (
        "Floor load",
        (
            "Floor load is the total weight in grams of Stored parcels (state S). "
            "Returned parcels (state R) contribute nothing."
        ),
    ),
}

QUESTIONS = {
    "A01": "How many parcels have a Cage tag?",
    "A02": "How many parcels at West Quay have a Cage tag?",
    "A03": (
        "What is the total weight in grams of parcels with a Cage tag that arrived "
        "at West Quay on 2026-04-30?"
    ),
    "A04": "How many parcels have a Seal release?",
    "A05": "How many Stored parcels have a Seal release?",
    "A06": (
        "What is the total weight in grams of parcels with a Seal release that arrived "
        "at Stone Yard on 2026-05-01?"
    ),
    "A07": "How many parcels have a Ramp scan?",
    "A08": "How many parcels at East Basin have a Ramp scan?",
    "A09": (
        "What is the total weight in grams of parcels with a Ramp scan that arrived "
        "at East Basin on 2026-05-02?"
    ),
    "A10": "What is the Floor load at Hill Gate for parcels that arrived on 2026-05-03?",
    "A11": "What is the Floor load for parcels that arrived on or after 2026-05-05?",
    "A12": ("What is the total weight in grams of Returned parcels that arrived at Hill Gate on 2026-05-03?"),
    "A13": ("What is the total weight in grams of Returned parcels that arrived on or after 2026-05-05?"),
    "A14": "How many parcels arrived from 2026-04-30 through 2026-05-02 inclusive?",
    "A15": "How many parcels have the exact, case-sensitive intake message 'Ramp checked'?",
    "A16": "How many parcels have the exact, case-sensitive intake message 'CG-007A'?",
    "R01": "How many parcels have West Quay as their origin?",
    "R02": "How many Stored parcels at Stone Yard have a volume above 900 cubic centimetres?",
    "R03": "How many parcels at East Basin have a dispatch date of 2026-05-02?",
    "R04": "How many Returned parcels at Hill Gate have postage above 1200 cents?",
}

GAPS = {"R01": "origin", "R02": "volume", "R03": "dispatch", "R04": "postage"}

Parcel = tuple[int, str, date, str | None, int, str]

_DEPOTS = ("West Quay", "Stone Yard", "East Basin", "Hill Gate", "Birch Lane")
_START = date(2026, 4, 27)
_TAGS = ("CG-007A", "CG-000Z", "CG-912Q", "CG-481T")
_SEALS = ("Seal OK", "Seal waived")
_SCANS = (
    "Ramp checked",
    "Ramp checked\nSeal intact",
    "Label replaced\nRamp checked",
    "Dock 7\nSeal intact\nRamp checked\nTrolley 17",
    "Label replaced\nDock 9\nBag 1\nRamp checked\nMoved to rack 6",
    "Dock 2\nBag 4\nLabel damp\nRepacked\nRamp checked",
    "Ramp checked\nMoved to dock 5\nRamp checked",
)
_NEAR_TAGS = (
    "CG-007A\n",
    "CG-007A ",
    " CG-007A",
    "CG-007a",
    "cg-007A",
    "CG-07A",
    "CG-0007A",
    "CG-412",
    "CG-038AA",
    "CG-207A\nRepacked",
    "Rack CG-307Q",
)
_NEAR_SEALS = (
    "Seal OK\n",
    "Seal waived\n",
    "Seal ok",
    "Seal OK ",
    "Seal waived by lead",
    " Seal waived",
    "Seal OK\nBag damp",
    "Dock 1\nSeal OK",
)
_NEAR_SCANS = (
    "Ramp checked\r\nDock 7",
    "Ramp checked ",
    " Ramp checked",
    "Ramp Checked",
    "Ramp checked twice",
    "Bay 4\nRamp checked\r",
    "West Ramp checked",
    "Bag torn\rRamp checked",
    "Carton dry\nRamp checked at desk\nSorted",
)
_ROUTINE = (
    None,
    "",
    "Label replaced",
    "Box dented",
    "Bag 41",
    "Seal intact",
    "Repacked",
)


def rows(seed: int) -> list[Parcel]:
    """Return one receiving ledger sorted by parcel identifier."""
    rng = random.Random(seed)
    rotation = (seed // 4) % 3
    near_tags, near_seals, near_scans = _NEAR_TAGS, _NEAR_SEALS, _NEAR_SCANS
    scans = _SCANS
    if seed in BOUNDARY_SEEDS:
        near_tags += (
            "CG-\uff10\uff10\uff17A",
            "CG-042\u00c9",
            "CG-750Q\r\n",
            "CG-204T\n\n",
        )
        near_seals += (
            "Seal OK\r\n",
            "Seal waived\t",
            "Seal\u00a0OK",
            "Seal waived\n\n",
        )
        near_scans += (
            "Bag 8\u2028Ramp checked",
            "Dock 3\u0085Ramp checked",
            "\rRamp checked\n",
            "Seal intact\nRamp checked\r\nCarton dry",
        )
        scans += (
            "Seal intact\r\nRamp checked\n",
            "\n\n\nRamp checked\n",
            "In bay\nLabel wet\n\nLabel replaced\nSorted\nRamp checked\nChecked in",
        )

    # Small intake batches isolate each rule on one depot-day. A batch can
    # contain only close alternatives even when the depot sees matches on other days.
    batches = (
        (near_tags, _TAGS),
        (near_seals, _SEALS),
        (near_scans, scans),
    )
    entries: list[tuple[str, date, str | None, str]] = []
    for index, (alternatives, matches) in enumerate(batches):
        day = _START + timedelta(days=index + 3)
        for notes in (alternatives, matches if index != rotation else ()):
            for position, note in enumerate(notes):
                entries.append((_DEPOTS[index], day, note, "SR"[position % 2]))

    # A returns trip, a storage delivery and a mixed load rotate between ledgers.
    routes = ("R", "S", "SR")
    for position in range(rng.randint(8, 14)):
        states = routes[rotation]
        entries.append(
            (
                "Hill Gate",
                date(2026, 5, 3),
                rng.choice(_ROUTINE),
                states[position % len(states)],
            )
        )
    for position in range(rng.randint(12, 19)):
        states = routes[(rotation + 1) % len(routes)]
        day = date(2026, 5, 5) + timedelta(days=position % 2)
        entries.append(
            (
                rng.choice(_DEPOTS),
                day,
                rng.choice(_ROUTINE),
                states[(position // 2) % len(states)],
            )
        )

    # Mix routine messages and correctly recorded events across the other shifts.
    shifts = [
        (depot, _START + timedelta(days=offset))
        for index, depot in enumerate(_DEPOTS)
        for offset in range(8)
        if index == 4 or offset != index + 3
    ]
    ordinary = [*_TAGS, *(_SEALS * (rotation + 1)), *scans, *_ROUTINE]
    while len(entries) + len(ordinary) < 178 + seed % 42:
        kind = rng.randrange(10)
        if kind == 0:
            note = f"CG-{rng.randrange(1000):03d}{rng.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}"
        elif kind == 1:
            note = rng.choice(_SEALS + scans)
        elif kind == 2:
            note = rng.choice(near_tags + near_seals + near_scans)
        else:
            note = rng.choice(_ROUTINE)
        ordinary.append(note)
    for note in ordinary:
        depot, day = rng.choice(shifts)
        entries.append((depot, day, note, rng.choice("SSSR")))

    rng.shuffle(entries)
    entries.sort(key=lambda entry: entry[1])
    return [
        (seed * 1000 + n, depot, day, note, rng.randint(55, 18000), state)
        for n, (depot, day, note, state) in enumerate(entries, start=1)
    ]


def expected(seed: int) -> dict[str, int]:
    """Evaluate the supported questions by visiting each parcel once."""
    answers = {f"A{i:02d}": 0 for i in range(1, 17)}
    for _, depot, arrived, note, grams, state in rows(seed):
        message = note or ""
        if re.fullmatch(r"CG-[0-9]{3}[A-Z]", message):
            answers["A01"] += 1
            if depot == "West Quay":
                answers["A02"] += 1
                if arrived == date(2026, 4, 30):
                    answers["A03"] += grams
        if message in ("Seal OK", "Seal waived"):
            answers["A04"] += 1
            if state == "S":
                answers["A05"] += 1
            if depot == "Stone Yard" and arrived == date(2026, 5, 1):
                answers["A06"] += grams
        if "Ramp checked" in message.split("\n"):
            answers["A07"] += 1
            if depot == "East Basin":
                answers["A08"] += 1
                if arrived == date(2026, 5, 2):
                    answers["A09"] += grams
        if depot == "Hill Gate" and arrived == date(2026, 5, 3):
            answers["A10" if state == "S" else "A12"] += grams
        if arrived >= date(2026, 5, 5):
            answers["A11" if state == "S" else "A13"] += grams
        if date(2026, 4, 30) <= arrived <= date(2026, 5, 2):
            answers["A14"] += 1
        if message == "Ramp checked":
            answers["A15"] += 1
        if message == "CG-007A":
            answers["A16"] += 1
    return answers
