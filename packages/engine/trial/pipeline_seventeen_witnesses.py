"""Hand-written witness populations of the three businesses of the seventeenth pipeline study.

Each population is raw: it holds rows at places and in regions the release does not list, which the
release leaves out before any calculation.
"""

# Business 81: (peal_id, band_id, peal_day, peal_code, change_count, peal_fee_cents, conductor_note,
# bell_tower). Epworth is not a tower of the release.
_PEALS: list[tuple] = [
    (1, 10, "2021-03-10", "C", 5000, 2000, None, "Ashby"),
    (2, 10, "2021-05-12", "R", 5040, 1000, "HOLD", "Ashby"),
    (3, 10, "2021-07-14", "B", 3000, 7000, "", "Ashby"),
    (4, 10, "2022-02-02", "R", 5000, 1500, None, "Ashby"),
    (5, 10, "2022-04-04", "A", 1200, 8500, "hold", "Ashby"),
    (6, 20, "2023-08-08", "E", 100, 3000, "Rung well\nHOLD", "Ashby"),
    (7, 20, "2023-09-09", "A", 200, 1000, " HOLD", "Ashby"),
    (8, 20, "2023-02-14", "C", 5000, 500, None, "Blyth"),
    (9, 20, "2023-06-20", "B", 1000, -2000, "HOLDING", "Blyth"),
    (10, 40, "2020-01-15", "R", 5000, -2000, "HOLD\nlate start", "Blyth"),
    (11, 30, "2024-12-31", "C", 5000, 3000, None, "Crowle"),
    (12, 30, "2024-06-01", "B", 2000, 17000, "", "Crowle"),
    (13, 40, "2025-01-01", "R", 5000, 100, "HOLD", "Crowle"),
    (14, 50, "2025-03-03", "B", 300, 100, "HOLD\r\nchecked", "Crowle"),
    (15, 30, "2019-04-04", "R", 5000, 4000, "hold", "Dunham"),
    (16, 30, "2021-06-06", "C", 5000, 9000, "HOLD", "Epworth"),
    (17, 30, "2021-12-05", "C", 600, 9000, None, "Epworth"),
    (18, 40, "2023-12-01", "R", 5040, 50, None, "Ashby"),
    (19, 50, "2023-12-03", "R", 1000, 60, None, "Ashby"),
    (20, 50, "2022-11-27", "C", 2000, 70, None, "Blyth"),
    (21, 60, "2024-12-24", "B", 300, 80, None, "Dunham"),
    (22, 60, "2024-12-25", "E", 7000, 90, None, "Dunham"),
    (23, 60, "2021-11-27", "B", 400, 5, None, "Dunham"),
    (24, 60, "2020-12-10", "A", 900, 10, None, "Dunham"),
    (25, 60, "2020-12-15", "E", -150, 20, None, "Dunham"),
    (26, 50, "2019-09-09", "E", 100, 30, None, "Ashby"),
    (27, 10, "2019-10-10", "E", 50, 1000, "", "Ashby"),
]

# Business 82 expeditions: (expedition_id, expedition_day, grant_cents, biome). Alpine is not a region
# of the release.
_EXPEDITIONS: list[tuple] = [
    (101, "2019-01-10", 900000, "Upland"),
    (102, "2020-12-31", 800000, "Upland"),
    (103, "2022-05-05", 700000, "Upland"),
    (104, "2019-03-03", 600000, "Coastal"),
    (105, "2023-04-04", 500000, "Coastal"),
    (106, "2021-01-15", 400000, "Coastal"),
    (107, "2025-05-05", 300000, "Coastal"),
    (108, "2023-11-11", 200000, "Wetland"),
    (109, "2019-08-08", 100000, "Wetland"),
    (110, "2020-02-02", 100000, "Wetland"),
    (111, "2022-09-09", 100000, "Wetland"),
    (112, "2024-01-20", -50000, "Wetland"),
    (113, "2021-06-06", 5000000, "Alpine"),
]

# Business 82 accessions: (accession_id, expedition_id, accession_day, accession_code, packet_count,
# storage_cents, curator_note, seed_vault). Juniper is not a vault of the release.
_ACCESSIONS: list[tuple] = [
    (201, 101, "2019-06-15", "K", -65, 7000, None, "Quince"),
    (202, 102, "2021-03-01", "K", 30, 2500, "HOLD", "Tamarisk"),
    (203, 102, "2021-03-30", "K", 25, 2500, "hold", "Sorrel"),
    (204, 101, "2024-03-05", "K", 4, -8000, None, "Juniper"),
    (205, 102, "2021-01-01", "D", 7, 1000, "", "Quince"),
    (206, 106, "2021-03-31", "K", 40, -300, " HOLD", "Tamarisk"),
    (207, 107, "2026-08-20", "K", -58, -400, None, "Sorrel"),
    (208, 105, "2024-02-20", "D", 200, -200, "HOLD ", "Quince"),
    (209, 104, "2020-05-05", "V", 15, -100, None, "Tamarisk"),
    (210, 108, "2024-02-10", "K", -500, -150, None, "Sorrel"),
    (211, 112, "2024-03-01", "K", 80, 9000, "HOLD", "Quince"),
    (212, 108, "2024-03-26", "K", -500, -250, None, "Tamarisk"),
    (213, 113, "2022-07-07", "K", 6, 20000, None, "Juniper"),
    (214, 109, "2020-01-20", "N", 12, 5000, None, "Sorrel"),
    (215, 111, "2023-02-02", "X", 3, -600, None, "Quince"),
]

# Business 83: (lesson_id, swimmer_id, lesson_day, lesson_code, lap_count, lesson_cents,
# instructor_note, pool). Annex is not a pool of the release.
_LESSONS: list[tuple] = [
    (1, 900, "2019-02-11", "A", 0, 1000, None, "Lido"),
    (2, 900, "2019-04-12", "P", 0, 1500, "", "Lido"),
    (3, 900, "2019-06-13", "A", 0, 9999, "Good", "Shallows"),
    (4, 900, "2019-08-14", "P", 0, 10000, " ", "Plunge"),
    (5, 900, "2020-09-15", "A", 0, 25000, None, "Deepend"),
    (6, 900, "2020-10-16", "P", 0, -3000, "", "Splash"),
    (7, 900, "2020-11-17", "A", 0, 500, None, "Lido"),
    (8, 900, "2021-01-18", "B", 0, 5000, None, "Lido"),
    (9, 900, "2021-02-19", "A", 0, 6000, None, "Annex"),
    (10, 901, "2021-04-20", "B", 10, 100, None, "Lido"),
    (11, 901, "2021-06-21", "B", 10, 100, None, "Plunge"),
    (12, 901, "2021-07-22", "A", 20, 100, None, "Shallows"),
    (13, 901, "2021-08-23", "A", 5, 100, None, "Lido"),
    (14, 901, "2021-09-24", "M", -4, 100, None, "Deepend"),
    (15, 901, "2021-10-25", "M", -2, 100, None, "Plunge"),
    (16, 901, "2022-01-26", "P", 100, 100, None, "Annex"),
    (17, 901, "2022-02-27", "P", 8, 100, None, "Lido"),
    (18, 901, "2021-11-26", "O", 3, 100, None, "Lido"),
    (19, 902, "2020-03-15", "B", 0, 200, None, "Lido"),
    (20, 902, "2021-03-15", "B", 0, 200, None, "Lido"),
    (21, 902, "2022-07-04", "A", 0, 200, None, "Plunge"),
    (22, 902, "2022-07-04", "P", 0, 200, None, "Shallows"),
    (23, 902, "2020-02-29", "A", 0, 200, None, "Splash"),
    (24, 902, "2024-02-29", "P", 0, 200, None, "Deepend"),
    (25, 902, "2021-03-01", "B", 0, 200, None, "Lido"),
    (26, 902, "2022-12-31", "A", 0, 200, None, "Lido"),
    (27, 902, "2020-12-30", "A", 0, 200, None, "Plunge"),
    (28, 902, "2019-11-11", "B", 0, 200, None, "Annex"),
    (29, 902, "2023-11-11", "B", 0, 200, None, "Lido"),
    (30, 902, "2019-05-05", "A", 0, 200, None, "Shallows"),
    (31, 902, "2020-05-05", "A", 0, 200, None, "Shallows"),
    (32, 902, "2021-05-05", "A", 0, 200, None, "Shallows"),
    (33, 902, "2019-10-10", "P", 0, 200, None, "Lido"),
    (34, 902, "2024-10-09", "P", 0, 200, None, "Lido"),
    (35, 1, "2022-01-10", "B", 0, 3000, None, "Lido"),
    (36, 1, "2022-06-01", "M", 0, 2000, None, "Plunge"),
    (37, 1, "2022-06-01", "B", 0, 4000, None, "Lido"),
    (38, 2, "2023-02-02", "B", 0, 5000, None, "Lido"),
    (39, 2, "2023-08-08", "B", 0, 700, None, "Plunge"),
    (40, 2, "2023-08-08", "O", 0, 1500, None, "Lido"),
    (41, 3, "2021-12-05", "B", 0, 1000, None, "Lido"),
    (42, 3, "2024-04-04", "M", 0, -500, None, "Deepend"),
    (43, 3, "2025-01-01", "B", 0, 9000, None, "Annex"),
    (44, 4, "2020-06-06", "M", 0, 3300, None, "Deepend"),
    (45, 4, "2025-06-07", "B", 0, 1200, None, "Lido"),
    (46, 5, "2026-03-03", "O", 0, 2100, None, "Shallows"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return (parents, details) of the witness population of one business, before the release filter."""
    if domain == 81:
        return [], [(*row, _held_peal(row[6])) for row in _PEALS]
    if domain == 82:
        return list(_EXPEDITIONS), [(*row, _held_accession(row[6])) for row in _ACCESSIONS]
    if domain == 83:
        return [], [(*row, _unassessed(row[6])) for row in _LESSONS]
    raise ValueError(f"unknown domain {domain}")


def _held_peal(note: str | None) -> bool:
    """True when one line of the note, lines split on a line feed, is exactly HOLD."""
    return note is not None and "HOLD" in note.split("\n")


def _held_accession(note: str | None) -> bool:
    """True when the whole note is exactly HOLD."""
    return note == "HOLD"


def _unassessed(note: str | None) -> bool:
    """True when the note is absent; an empty note or a note of spaces is a note."""
    return note is None
