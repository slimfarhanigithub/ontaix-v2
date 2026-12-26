"""Independent raw session inputs for release 40. Only the standard library is needed."""

from datetime import date, timedelta
from random import Random

_STATIONS = ("Atrium", "Forum", "Market", "Old Mill", "Park")
_NOTES = (
    None,
    None,
    None,
    "",
    " \t",
    "rear light",
    "HOLD",
    "HOLD",
    "hold",
    "HOLD ",
    " HOLD",
    "HOLD\n",
    "HOLD\ncheck lock",
    "paid\nHOLD",
    "ON HOLD",
)

# Bike, day offset, category, minutes, signed cents, note, station.
# Within a day, listing order determines ID precedence. Different days are
# deliberately interleaved, and storage order is shuffled independently.
_Session = tuple[int, int, str, int, int, str | None, str]
_CASES: dict[int, tuple[_Session, ...]] = {
    130: (),
    131: ((1, 0, "T", 0, -315, "HOLD\n", "Forum"),),
    132: (
        (1, -3, "H", 12, 340, "HOLD", "Park"),
        (1, -3, "T", 8, -460, "check lock", "Forum"),
        (2, -3, "H", 0, 120, "", "Park"),
        (1, 0, "R", 9, 40, None, "Park"),
        (2, 0, "R", 9, 30, "HOLD", "Old Mill"),
    ),
    # Gaps across leap day. The last session isn't a test or a service.
    133: (
        (1, 0, "H", 32, 113, None, "Atrium"),
        (2, -14, "S", 153, -2200, "HOLD", "Market"),
        (2, -13, "T", 34, 0, "HOLD ", "Market"),
        (3, -13, "S", 12, -50, "\t", "Forum"),
        (1, -7, "T", 17, 200, "ok", "Atrium"),
        (1, -7, "S", 53, -415, None, "Atrium"),
        (2, -6, "S", 19, -780, "", "Park"),
        (3, -6, "T", 7, -300, "hold", "Forum"),
        (4, -2, "S", 26, -100, None, "Atrium"),
        (5, -1, "T", 5, 0, None, "Park"),
        (1, -14, "H", 21, 302, None, "Atrium"),
        (3, -8, "R", 12, 410, None, "Old Mill"),
    ),
    # Equal negative hire rates, different denominators, plus zero-minute
    # adjustments and a station with no relocation.
    134: (
        (2, -3, "H", 18, -21, "HOLD ", "Park"),
        (1, -4, "H", 10, -20, None, "Forum"),
        (2, -3, "H", 0, -6, "", "Park"),
        (3, -4, "H", 0, 5, "receipt", "Forum"),
        (4, -3, "H", 11, -17, None, "Old Mill"),
        (3, -4, "H", 9, 877, "HOLD", "Park"),
        (5, -1, "H", 0, 930, "ok", "Atrium"),
        (1, 0, "R", 5, -153, "HOLD", "Forum"),
        (1, 0, "R", 0, 25, None, "Forum"),
        (2, 0, "R", 11, 307, "HOLD", "Park"),
        (4, -1, "R", 27, -16, None, "Old Mill"),
        (4, -1, "S", 15, -114, None, "Park"),
    ),
    # Almost equal positive rates at Forum and Park, with a zero-minute
    # charge and near misses for the note marker.
    135: (
        (1, -8, "H", 901, 1803, "HOLD\n", "Forum"),
        (2, -8, "H", 900, 1798, "deposit\nHOLD", "Park"),
        (3, -8, "H", 0, 3, None, "Park"),
        (4, -7, "H", 1, 1250, "HOLD", "Atrium"),
        (3, -6, "H", 0, 500, None, "Market"),
        (4, -5, "H", 22, 32, None, "Old Mill"),
        (1, -4, "R", 11, 88, None, "Forum"),
        (2, -4, "R", 11, -60, "HOLD", "Park"),
        (3, -4, "R", 11, 37, "", "Market"),
        (4, -4, "R", 30, -101, None, "Atrium"),
        (2, 0, "R", 22, 3, None, "Park"),
    ),
    # Review ties on magnitude, duration and finally ID. Some lookalikes
    # have a larger magnitude than any actual marker.
    136: (
        (1, -1, "S", 29, -615, "HOLD", "Forum"),
        (3, -5, "H", 29, 615, "HOLD", "Forum"),
        (1, -3, "T", 28, 615, "HOLD", "Forum"),
        (2, -5, "R", 5, -780, "HOLD", "Park"),
        (2, -4, "H", 6, 780, "HOLD", "Park"),
        (2, -4, "H", 46, -779, "HOLD", "Park"),
        (4, -4, "R", 9, 333, "HOLD", "Old Mill"),
        (3, -1, "R", 9, -334, "HOLD", "Old Mill"),
        (1, -2, "R", 21, 1800, "HOLD\n", "Forum"),
        (2, -3, "S", 50, -1550, "HOLD\nrepair", "Park"),
        (3, -4, "H", 11, 970, "paid\nHOLD", "Old Mill"),
        (4, -5, "H", 4, 921, " HOLD", "Market"),
        (5, -6, "T", 4, -880, "HOLD\t", "Atrium"),
        (5, -7, "H", 11, 940, "hold", "Atrium"),
        (1, 0, "S", 0, -950, "HOLD\r\n", "Market"),
        (4, 0, "H", 17, 1050, " \t ", "Forum"),
    ),
    # Simultaneous high and low ties. Exact and fractional station means,
    # tied bike durations, and balances crossing zero outside the hire.
    137: (
        (1, -2, "H", 19, 151, None, "Forum"),
        (1, -2, "S", 19, -51, None, "Forum"),
        (2, -2, "H", 27, 100, None, "Park"),
        (3, -2, "S", 6, -32, None, "Market"),
        (4, -2, "R", 23, -32, None, "Old Mill"),
        (2, -1, "T", 0, -100, None, "Park"),
        (3, -1, "H", 10, 31, None, "Park"),
        (4, -1, "H", 16, 34, "HOLD", "Park"),
        (5, 0, "H", 52, 50, None, "Forum"),
        (6, 0, "H", 12, 16, None, "Park"),
        (6, 0, "R", 0, -17, None, "Atrium"),
        (3, 0, "T", 1, 2, None, "Old Mill"),
    ),
    # Large early costs, partial recoveries, a same-day reversal and
    # opposite-signed tests interrupting the posting sequence.
    138: (
        (5, 0, "H", 20, -360, "HOLD", "Forum"),
        (2, -2, "H", 55, 1300, None, "Market"),
        (2, -2, "S", 72, -1400, None, "Market"),
        (5, 0, "T", 1, 99999, None, "Forum"),
        (3, -4, "T", 1, -99999, "HOLD", "Park"),
        (1, -4, "S", 1000, -2750, "repair", "Atrium"),
        (4, -4, "H", 42, 114, "HOLD", "Atrium"),
        (3, -4, "R", 14, -710, "HOLD", "Park"),
        (3, -4, "R", 8, 820, None, "Park"),
        (1, -4, "H", 43, 909, None, "Atrium"),
        (1, -3, "R", 19, -450, "", "Old Mill"),
        (4, -1, "H", 32, 811, "HOLD", "Market"),
        (2, 0, "H", 13, 280, None, "Forum"),
    ),
}


def _traffic(rng: Random, count: int, fleet: int, span: int) -> list[_Session]:
    """Mix commuter hires with workshop visits, transfers and adjustments."""
    homes = rng.choices(_STATIONS, weights=(2, 5, 1, 2, 4), k=fleet)
    sessions = []
    for _ in range(count):
        bike = rng.randrange(fleet)
        station = homes[bike] if rng.random() < 0.65 else rng.choice(_STATIONS)
        day = -rng.randrange(span)
        code = rng.choice("HHHHHHSRRT")
        minutes = rng.choice((0, 5, 12, 15, 21, 30, 45, rng.randrange(1, 180)))
        if code == "H":
            cents = 75 + minutes * rng.choice((3, 5, 8, 11))
        elif code == "S":
            cents = -rng.randrange(40, 2601, 5)
        elif code == "R":
            cents = rng.choice((-250, -90, -35, 0, 120, 310))
        else:
            cents = rng.choice((-200, 0, 0, 0, 150))
        if rng.randrange(9) == 0:
            cents = -cents
        sessions.append((bike + 1, day, code, minutes, cents, rng.choice(_NOTES), station))
    return sessions


def population(seed: int) -> tuple[list[tuple], list[tuple]]:
    """Return fresh (parents, raw details) for the twelve supplemental seeds."""
    if type(seed) is not int or not 130 <= seed <= 141:
        raise ValueError("Expected an integer seed from 130 through 141")
    rng = Random(seed)
    if seed in _CASES:
        sessions = list(_CASES[seed])
    else:
        sizes = {139: (83, 37, 29), 140: (239, 31, 16), 141: (407, 78, 44)}
        sessions = _traffic(rng, *sizes[seed])

    # The excluded station shares a bike and extends the raw date range.
    sessions.extend(
        (
            (1, 17, "H", 1, 9200, None, "Museum"),
            (1, 18, "R", 157, -9800, "HOLD", "Museum"),
        )
    )
    anchor = date(2024, 3, 5)
    details = []
    for i, (bike, offset, code, minutes, cents, note, station) in enumerate(sessions, 1):
        session_id = seed * 10000 + 7 * i
        day = (anchor + timedelta(days=offset)).isoformat()
        details.append((session_id, bike, day, code, minutes, cents, note, station, note == "HOLD"))
    rng.shuffle(details)
    return [], details
