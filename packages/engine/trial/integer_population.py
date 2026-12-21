"""Reproducible inputs for the three integer-answer releases."""

from datetime import date, timedelta
from random import Random

_AREAS = {
    38: ("Alto", "Indigo", "Violet", "Snow"),
    39: ("Sable", "Spruce", "Thistle"),
    40: ("Atrium", "Forum", "Market", "Old Mill", "Park"),
}
_DISTRICTS = ("Canal", "Delta", "North Shore", "Upland")
_CODES = {38: "DFGRW", 39: "AILR", 40: "HSRT"}
_NOTES = {
    38: (None, "", " ", "\t", " \t \t", "checked", "0", " - ", "\t OK ", "ready"),
    39: (
        None,
        "",
        "HOLD",
        "HOLD\nHOLD",
        "seal\nHOLD",
        "HOLD\nclear",
        "\nHOLD\n",
        "HOLD ",
        " HOLD",
        "hold",
        "ON HOLD",
        "HOLDING",
        "check\nhold",
        "ok",
    ),
    40: (
        None,
        "",
        "HOLD",
        "HOLD",
        "HOLD",
        "HOLD ",
        " HOLD",
        "hold",
        "ok",
        "HOLD\nHOLD",
        "rider\nHOLD",
        "HOLD\n",
        "ON HOLD",
        "HOLDING",
    ),
}


def _day(offset):
    return (date(2024, 2, 24) + timedelta(days=offset)).isoformat()


def _flag(domain, note):
    if domain == 38:
        return note is None or note.strip(" \t") == ""
    if domain == 39:
        return note is not None and "HOLD" in note.split("\n")
    return note == "HOLD"


# Tables below use day offsets and area indexes. Order within each fixture
# assigns increasing IDs before the independent shuffles of the two tables.
def _kilns(seed):
    if seed == 1:
        return [
            (1, 1, "D", 8, 41, "done", 1),
            (2, 8, "F", 0, -12, "\t", 3),
            (1, 8, "D", 4, -7, None, 2),
            (3, 5, "R", 0, -9, "", 3),
        ]
    if seed == 2:
        # Equal shares with different denominators, tied days, and a
        # half-basis-point fraction among the fired and glazed tiles.
        return [
            (1, 1, "D", 9, -81, "\t ", 1),
            (1, 14, "F", 7, 37, " 0 ", 0),
            (1, 14, "G", 9, -15, None, 1),
            (2, 7, "G", 7, 20, "ok", 0),
            (2, 7, "R", 9, -20, "fault", 1),
            (3, 8, "F", 9, -80, "\t !", 2),
            (4, 3, "R", 7, -130, "", 0),
            (5, 0, "D", 7, 401, "first", 2),
            (5, 4, "W", 0, -33, "adjust", 3),
            (6, 14, "F", 0, 7, "\t", 1),
            (7, 13, "G", 0, -101, " ", 3),
        ]
    # Nearly equal rejection shares, with the larger share later by name.
    return [
        (1, 14, "F", 120, -450, "pass", 0),
        (2, 1, "D", 222, 42, "set", 0),
        (3, 14, "G", 101, -17, "\t", 0),
        (4, 8, "R", 221, 100, "crack", 0),
        (1, 14, "W", 15, -90, "redo", 1),
        (3, 7, "F", 157, 145, " \t ", 1),
        (2, 7, "R", 4, -100, "bad", 1),
        (5, 14, "G", 157, -217, "done", 1),
        (1, 14, "G", 81, -2, " ", 2),
        (5, 14, "D", 49, 18, "\t0 ", 2),
        (2, 8, "D", 61, 58, None, 2),
        (6, 0, "G", 120, 600, "", 2),
        (7, 8, "R", 222, -910, None, 3),
        (7, 7, "F", 225, 264, "fired", 3),
        (8, 1, "G", 220, 400, " \t", 3),
        (9, 14, "W", 0, -51, "adjust", 3),
        (9, 6, "D", 0, -25, "note", 1),
    ]


def _consignments(seed):
    if seed == 1:
        parents = [(1, 10, 52, 0), (2, 12, 19, 0), (3, 3, 87, 2)]
        entries = [
            (1, 6, "L", 5, -12, "HOLD\nHOLD", 0),
            (1, 6, "R", 5, 11, "HOLD ", 0),
            (2, 9, "A", 2, 0, "\nHOLD", 0),
        ]
        return parents, entries
    if seed == 2:
        parents = [
            (1, 0, 13, 0),
            (2, -2, 14, 0),
            (3, 0, 15, 0),
            (4, 10, -19, 1),
            (5, -1, 82, 1),
            (6, 0, -11, 3),
            (7, 7, 431, 2),
            (8, -5, 15, 0),
        ]
        entries = [
            (1, 0, "A", 9, 5, "HOLD", 0),
            (1, 0, "I", 9, 22, "a\nHOLD\nHOLD\nb", 0),
            (1, 0, "L", 3, -102, "hold", 0),
            (1, 6, "R", 21, 100, "HOLD\n", 1),
            (1, 7, "L", 4, 81, None, 2),
            (2, 0, "I", 10, 70, " HOLD", 0),
            (2, 0, "R", 11, 21, "ok", 1),
            (2, 0, "A", 11, -34, "a\nHOLD", 0),
            (2, -5, "A", 7, 11, "HOLD\na", 2),
            (3, 0, "A", 21, 52, "ON HOLD", 1),
            (3, 1, "I", 0, 9, "HOLDING", 1),
            (3, 6, "L", 7, 16, "", 2),
            (4, 6, "I", 11, -48, "check\nHOLD ", 0),
            (4, 6, "R", 5, 315, "\nHOLD\n", 2),
            (5, 6, "R", 7, 4, None, 2),
            (5, 0, "A", 7, -7, "HOLD\t", 1),
        ]
        # Many entries from one consignment on quiet dates. These put
        # the signed rate difference exactly on a negative rounding tie.
        for i in range(20):
            entries.append(
                (6, -4 if i < 10 else -2, "ALR"[i % 3], i % 3, i - 14, "ok" if i % 2 else "HOLD", i % 2)
            )
        return parents, entries
    parents = [
        (1, 2, -13, 0),
        (2, 9, -12, 0),
        (3, 6, -12, 0),
        (4, 5, -7, 2),
        (5, 4, 3, 2),
        (6, 4, 32, 1),
        (7, 5, 3, 2),
    ]
    entries = [
        (1, 8, "L", 14, -318, " HOLD ", 0),
        (2, 5, "I", 0, -32, "ok\nHOLD\ncheck", 2),
        (1, 2, "I", 14, 251, " HOLD", 1),
        (1, 2, "I", 4, -127, "HOLDING", 0),
        (1, 2, "R", 2, 43, None, 1),
        (2, 5, "A", 0, 32, "x\nHOLD\nHOLD", 2),
        (3, 5, "L", 16, -24, "ok", 1),
        (4, 5, "A", 18, -801, "Hold", 0),
        (5, 12, "A", 18, 194, None, 0),
        (5, 5, "R", 0, -9, "HOLD ", 2),
    ]
    return parents, entries


def _rentals(seed):
    if seed == 1:
        return [
            (1, 7, "T", 10, -17, "HOLD ", 2),
            (2, 9, "S", 0, 0, None, 1),
            (1, 14, "H", 9, 23, "ok", 2),
            (3, 14, "H", 0, 6, "HOLD", 4),
        ]
    if seed == 2:
        return [
            (1, 1, "H", 10, -5, "HOLD ", 0),
            (1, 1, "H", 0, 25, None, 0),
            (1, 0, "S", 10, -1, "", 0),
            (2, 1, "H", 20, 40, "hold", 1),
            (2, 1, "S", 1, -60, "HOLD", 1),
            (2, 1, "T", 7, 60, "HOLD", 1),
            (3, 8, "H", 0, 50, "ok", 4),
            (3, 7, "S", 17, -17, " HOLD", 4),
            (4, 8, "R", 6, -41, "HOLD", 0),
            (4, 6, "S", 6, 41, "HOLD", 0),
            (5, 7, "R", 2, 13, None, 0),
            (5, 7, "R", 14, -20, "HOLD\n", 1),
            (6, 14, "R", 10, 22, "HOLD", 2),
            (6, 14, "T", 5, 22, "HOLD", 3),
            (7, 14, "H", 11, -22, "HOLD", 3),
            (7, 14, "H", 2, -7, "HOLD\nHOLD", 3),
            (7, 8, "H", 8, -1, None, 3),
        ]
    return [
        (1, 14, "H", 497, 1, "ok", 1),
        (2, 1, "H", 500, 331, "HOLD\n", 1),
        (3, 14, "H", 1000, 333, " HOLD", 4),
        (3, 8, "H", 34, -693, "HOLD", 4),
        (1, 8, "H", 12, -773, "HOLD", 1),
        (4, 7, "H", 0, 508, None, 0),
        (4, 7, "R", 45, 70, "HOLD", 4),
        (5, 7, "R", 1, -11, "HOLD", 4),
        (2, 7, "S", 500, 51, "hold", 0),
        (6, 8, "R", 7, -840, "HOLD", 1),
        (6, 8, "T", 7, 999, "HOLD\ncheck", 3),
        (5, 7, "S", 29, -304, "HOLD", 3),
        (1, 8, "T", 29, 772, "HOLD", 3),
        (7, 0, "H", 4, -4, "ok", 3),
        (7, 1, "H", 1, -7, "ok", 3),
        (7, 8, "R", 10, 19, "clear", 3),
        (8, 8, "S", 1, 22, "HOLD", 4),
        (8, 14, "R", 30, -34, "HOLD", 0),
        (9, 14, "H", 3, -9, "HOLD", 3),
        (9, 14, "H", 0, 9, "HOLD", 3),
    ]


def _large(domain, seed, rng):
    dense = seed == 4
    size = 360 if dense else 237
    entities = 49 if dense else 65
    days = tuple(range(-12, 21)) if dense else (-32, -20, -1, 0, 4, 5, 6, 9, 12, 13, 18, 19)
    parents = []
    if domain == 39:
        for entity in range(1, entities + 6):
            parents.append(
                (entity, rng.randint(-10, 19), rng.randint(-800, 900), rng.randrange(len(_DISTRICTS)))
            )
    rows = []
    for i in range(size):
        # Cover the full entity pool once, then vary the amount of activity.
        entity = i + 1 if i < entities else rng.randint(1, entities)
        area = rng.randrange(len(_AREAS[domain]))
        if domain == 38 and entity % 4 == 1:
            area = (entity // 4) % len(_AREAS[domain])
        amount = rng.randint(-999, 999) if dense else rng.choice((-501, -27, -3, 0, 6, 29, 501))
        count = rng.randint(0, 99) if dense else rng.choice((0, 0, 1, 2, 4, 10, 17, 17, 31))
        rows.append(
            (
                entity,
                rng.choice(days),
                rng.choice(_CODES[domain]),
                count,
                amount,
                rng.choice(_NOTES[domain]),
                area,
            )
        )
    return parents, rows


def population(domain: int, seed: int) -> tuple[list[tuple], list[tuple]]:
    if domain not in _AREAS or seed not in range(6):
        raise ValueError("Expected domain 38, 39 or 40 and seed 0 through 5")
    rng = Random(31_081 * domain + 5_129 * seed)
    parents, rows = [], []
    if seed >= 4:
        parents, rows = _large(domain, seed, rng)
    elif seed:
        if domain == 38:
            rows = _kilns(seed)
        elif domain == 39:
            parents, rows = _consignments(seed)
        else:
            rows = _rentals(seed)

    raw_parents = [
        (entity, _day(day), cents, _DISTRICTS[district]) for entity, day, cents, district in parents
    ]
    expanded = [
        (entity, day, code, count, cents, note, _AREAS[domain][area])
        for entity, day, code, count, cents, note, area in rows
    ]
    if domain == 39:
        raw_parents.extend([(910, _day(40), -800, "Western"), (911, _day(2), 601, "Western")])
        expanded.extend(
            [
                (1 if seed else 910, 47, "L", 701, -4100, "HOLD", "Calder"),
                (910, 33, "I", 715, 3100, "HOLD\nHOLD", "Spruce"),
                (990, 41, "A", 680, 2810, None, "Sable"),
            ]
        )
    elif domain == 38:
        expanded.append((1, 51, "G", 834, -7800, "\t", "Cobalt"))
    else:
        expanded.append((1, 53, "H", 811, -7600, "HOLD", "Museum"))
    details = [
        (100 + 3 * index, entity, _day(day), code, count, cents, note, area, _flag(domain, note))
        for index, (entity, day, code, count, cents, note, area) in enumerate(expanded)
    ]
    rng.shuffle(raw_parents)
    rng.shuffle(details)
    return raw_parents, details
