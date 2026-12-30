"""Hand-written witness populations of the three businesses of the eighteenth pipeline study.

Each population holds the raw rows before the release leaves out the places it does not list. The
condition of every detail row is computed from its note with the definition of its business.
"""

# Business 84: screening_id, print_id, screening_day, screening_code, seat_count, takings_cents,
# projectionist_note, auditorium. Row 16 is at an auditorium outside the release.
_SCREENINGS: list[tuple] = [
    (1, 501, "2020-02-10", "S", -5, 30000, "focus ok", "Odeum"),
    (2, 501, "2021-06-01", "S", 10, 50000, None, "Odeum"),
    (3, 502, "2020-07-04", "S", 3, 20000, "", "Regal"),
    (4, 502, "2022-09-09", "S", 6, 40000, "lamp", "Regal"),
    (5, 503, "2023-01-15", "S", 10, 25000, " \t ", "Lyric"),
    (6, 503, "2023-04-20", "S", 14, 35000, "splice", "Lyric"),
    (7, 504, "2024-03-01", "O", 120, 90000, "full", "Palace"),
    (8, 504, "2023-12-31", "O", 80, 60000, "full", "Odeum"),
    (9, 505, "2021-05-15", "O", 50, 45000, None, "Regal"),
    (10, 505, "2021-05-15", "O", 40, 42000, "full house", "Lyric"),
    (11, 506, "2022-11-11", "R", -4, -8000, "refund", "Palace"),
    (12, 506, "2019-08-08", "R", -3, -6000, None, "Odeum"),
    (13, 507, "2025-02-02", "U", 2, 0, "  ", "Regal"),
    (14, 508, "2026-10-01", "P", 7, 35000, "booked", "Palace"),
    (15, 509, "2024-06-30", "R", -2, -1500, " ok ", "Lyric"),
    (16, 510, "2025-07-07", "O", 100, 99000, None, "Grand"),
]

# Business 85 proposals: proposal_id, proposal_day, allocation_cents, programme. Proposal 909 is in a
# region outside the release.
_PROPOSALS: list[tuple] = [
    (101, "2020-01-10", 500000, "Galactic"),
    (102, "2020-01-10", 300000, "Galactic"),
    (103, "2019-06-01", -20000, "Galactic"),
    (201, "2021-03-05", 250000, "Stellar"),
    (202, "2022-07-07", 150000, "Stellar"),
    (301, "2023-02-01", 120000, "Planetary"),
    (302, "2023-05-05", 90000, "Planetary"),
    (401, "2024-01-01", 400000, "Cosmology"),
    (909, "2025-01-01", 70000, "Solar"),
]

# Business 85 observations: observation_id, proposal_id, observation_day, observation_code,
# exposure_count, observing_cents, astronomer_note, dome. Rows 15 and 17 are at a dome outside the
# release.
_OBSERVATIONS: list[tuple] = [
    (1, 101, "2020-01-12", "E", 3, 1200, "ok", "Kepler"),
    (2, 101, "2020-01-15", "E", 2, 900, "line1\nHOLD", "Halley"),
    (3, 101, "2020-02-01", "C", 4, 1500, None, "Kepler"),
    (4, 101, "2020-02-03", "C", 1, 400, "HOLD ", "Kepler"),
    (5, 101, "2020-02-05", "C", 5, 1000, "hold", "Halley"),
    (6, 102, "2020-01-13", "E", 1, 300, "", "Kepler"),
    (7, 102, "2020-01-20", "C", 1, 700, "HOLD", "Kepler"),
    (8, 102, "2020-01-22", "Q", 6, 0, None, "Herschel"),
    (9, 201, "2021-02-26", "E", 3, 800, None, "Halley"),
    (10, 201, "2021-03-10", "C", 2, 650, "x\nHOLD\ny", "Kepler"),
    (11, 201, "2021-03-11", "D", 4, -200, "clouds", "Herschel"),
    (12, 202, "2022-07-07", "E", 1, 500, None, "Herschel"),
    (13, 202, "2022-07-08", "J", 3, -100, None, "Kepler"),
    (14, 302, "2023-05-10", "C", -2, -300, "neg", "Halley"),
    (15, 302, "2023-05-20", "E", 7, 900, None, "Lowell"),
    (17, 401, "2024-02-02", "C", 9, 1000, None, "Lowell"),
    (18, 401, "2024-03-03", "Q", 2, 0, None, "Kepler"),
    (19, 302, "2023-05-12", "C", 3, 450, "a\nb", "Halley"),
    (20, 201, "2021-03-12", "C", 6, 1100, "HOLD\n", "Kepler"),
]

# Business 86: game_id, player_id, game_day, game_code, move_count, prize_cents, arbiter_note,
# chess_hall. Rows 12 and 18 are at a hall outside the release.
_GAMES: list[tuple] = [
    (1, 1, "2019-03-05", "W", 40, 500, None, "Ruy"),
    (2, 2, "2019-07-14", "W", 40, 500, "", "Ruy"),
    (3, 3, "2019-10-01", "L", 39, 0, " ", "Caro"),
    (4, 3, "2019-11-20", "D", 39, 0, None, "Caro"),
    (5, 1, "2020-02-10", "L", 55, -100, "corr", "Ruy"),
    (6, 2, "2020-05-05", "F", 55, -300, None, "Ruy"),
    (7, 3, "2021-06-01", "W", 55, 200, None, "Ruy"),
    (8, 4, "2021-06-15", "W", 55, -50, "adj", "Sicilian"),
    (9, 4, "2021-09-09", "D", 60, 180, None, "Petrov"),
    (10, 5, "2022-12-03", "W", 60, 1000, None, "Petrov"),
    (11, 5, "2023-04-04", "A", 60, 300, "tbd", "Nimzo"),
    (12, 6, "2023-11-11", "W", 60, 900, None, "Alekhine"),
    (13, 6, "2024-02-29", "L", 30, 400, None, "Sicilian"),
    (14, 1, "2024-03-15", "D", 25, 300, "  ", "Caro"),
    (15, 2, "2025-08-08", "L", 41, -20, None, "Petrov"),
    (16, 4, "2025-10-10", "W", 42, 10, None, "Nimzo"),
    (17, 5, "2026-05-20", "W", 45, 70, None, "Caro"),
    (18, 6, "2021-03-03", "W", 20, 5, None, "Alekhine"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return (parents, details) of the witness population of one business."""
    if domain == 84:
        return [], [row + (_unchecked_screening(row[6]),) for row in _SCREENINGS]
    if domain == 85:
        details = [row + (_held_observation(row[6]),) for row in _OBSERVATIONS]
        return list(_PROPOSALS), details
    if domain == 86:
        return [], [row + (row[6] is None,) for row in _GAMES]
    raise ValueError(f"unknown domain {domain}")


def _unchecked_screening(note: str | None) -> bool:
    """True when the note is absent, empty, or made only of spaces and tabs."""
    return note is None or note.strip(" \t") == ""


def _held_observation(note: str | None) -> bool:
    """True when one line of the note, lines separated by a line feed, is exactly HOLD."""
    return note is not None and "HOLD" in note.split("\n")
