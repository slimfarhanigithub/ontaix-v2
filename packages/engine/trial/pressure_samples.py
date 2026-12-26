"""Independent populations, with the verified note condition as the final field."""


def examples(domain: int) -> list[list[tuple]]:
    if domain == 24:
        return _stops()
    if domain == 25:
        return _attempts()
    raise ValueError(f"Unknown domain {domain}")


def _stops() -> list[list[tuple]]:
    n = 2**52 + 8
    return [
        [],
        [(71, 8, "2024-01-01", "B", 0, -13, None, "Ridge", True)],
        [
            # Two qualifying runs for one bin, a broken run, and whitespace outside the definition.
            (7, 1, "2024-04-04", "S", 0, -1, " \t ", "Docks", True),
            (2, 1, "2024-04-01", "S", 0, 0, None, "Docks", True),
            (3, 2, "2024-04-01", "S", 0, 4, "\n", "Ridge", False),
            (5, 1, "2024-04-02", "S", 0, 2, "", "Docks", True),
            (6, 1, "2024-04-03", "S", 0, 3, "\t", "Docks", True),
            (9, 2, "2024-04-02", "S", 0, 5, " \r\n ", "Ridge", False),
            (11, 2, "2024-04-02", "B", 0, 2, "   ", "Ridge", True),
            (12, 2, "2024-04-02", "S", 0, 6, "\u00a0", "Ridge", False),
            (15, 2, "2024-04-03", "S", 0, 7, "\t0 ", "Ridge", False),
            (10, 4, "2024-04-02", "S", 0, 8, "   ", "Orchard", True),
            (16, 1, "2024-04-05", "B", 0, 0, "", "Docks", True),
            (17, 1, "2024-04-06", "S", 0, 1, ".", "Docks", False),
            (18, 1, "2024-04-07", "S", 0, 1, ".", "Docks", False),
            (19, 1, "2024-04-08", "S", 0, 1, ".", "Docks", False),
        ],
        [
            # Two B to E transitions on one date. Older IDs can exceed the latest ID.
            (52, 4, "2023-08-31", "B", 1, 21, "ok", "Orchard", False),
            (97, 4, "2023-08-30", "S", 0, -3, "", "Orchard", True),
            (32, 4, "2023-08-31", "B", 1, 15, "", "Orchard", True),
            (23, 8, "2023-08-31", "E", 6, 0, "", "Docks", True),
            (42, 4, "2023-08-31", "E", 2, -7, "ok", "Orchard", False),
            (12, 4, "2023-08-31", "B", 1, 9, "", "Orchard", True),
            (22, 4, "2023-08-31", "E", 7, 0, "", "Orchard", True),
            (81, 8, "2023-08-30", "B", 2, -4, "", "Docks", True),
            (19, 8, "2023-08-31", "S", 0, 11, "", "Docks", True),
        ],
        [
            # Four blocked bins, a duplicate, a different district, then a repeated pair.
            (1, 1, "2020-05-01", "B", 0, -8, "", "Docks", True),
            (2, 1, "2020-05-01", "B", 0, -1, "", "Docks", True),
            (3, 2, "2020-05-01", "B", 0, -5, "", "Docks", True),
            (4, 3, "2020-05-01", "B", 0, -7, "", "Docks", True),
            (5, 4, "2020-05-01", "B", 0, -9, "", "Docks", True),
            (6, 5, "2020-05-01", "B", 0, -6, "", "Ridge", True),
            (7, 3, "2020-05-02", "B", 0, -2, "", "Docks", True),
            (8, 2, "2020-05-02", "B", 0, -3, "", "Docks", True),
            (9, 6, "2020-05-02", "S", 0, -4, "", "Ridge", True),
        ],
        [
            # One bin qualifies twice. The other bins split their dates across years.
            (3, 5, "2023-01-01", "E", 1, 7, "", "Orchard", True),
            (2, 6, "2023-01-01", "E", 1, 5, "", "Ridge", True),
            (1, 7, "2023-01-01", "E", 1, 3, "", "Docks", True),
            (4, 5, "2023-01-02", "E", 1, 7, "", "Orchard", True),
            (5, 6, "2023-01-02", "E", 1, 5, "", "Ridge", True),
            (6, 6, "2023-01-02", "E", 1, 5, "", "Ridge", True),
            (7, 5, "2023-01-31", "S", 0, -7, "", "Orchard", True),
            (8, 5, "2024-01-01", "E", 1, 7, "", "Orchard", True),
            (9, 7, "2024-01-01", "E", 1, 3, "", "Docks", True),
            (10, 6, "2024-01-01", "E", 1, 5, "", "Ridge", True),
            (11, 5, "2024-01-02", "B", 0, 4, "", "Orchard", True),
            (12, 7, "2024-01-02", "E", 1, 3, "", "Docks", True),
            (13, 5, "2024-01-03", "B", 0, 1, "", "Orchard", True),
        ],
        [
            # Match each block once, even with multiple future emptyings. Include 0, 1, 7 and 8 days.
            (75, 4, "2023-12-31", "B", 0, 4, "", "Ridge", True),
            (15, 4, "2024-01-01", "E", 1, 0, "", "Ridge", True),
            (16, 4, "2024-01-02", "E", 2, 0, "", "Ridge", True),
            (71, 5, "2024-02-23", "B", 0, 5, "", "Docks", True),
            (72, 5, "2024-02-23", "B", 0, 6, "", "Docks", True),
            (12, 5, "2024-02-29", "S", 0, 7, "", "Docks", True),
            (11, 5, "2024-03-01", "E", 8, 9, "", "Docks", True),
            (13, 6, "2024-02-22", "B", 0, 1, "", "Orchard", True),
            (14, 6, "2024-03-01", "E", 2, -1, "", "Orchard", True),
            (20, 7, "2024-03-01", "B", 0, -2, "", "Orchard", True),
            (21, 7, "2024-03-01", "E", 0, 0, "", "Orchard", True),
        ],
        [
            # The exact Orchard mean is n - 1/3. Both n values exceed it.
            (9, 1, "2024-08-09", "E", 0, n, "", "Orchard", True),
            (1, 2, "2024-08-09", "E", 1, n - 1, "", "Orchard", True),
            (5, 3, "2024-08-09", "E", 1, n, "", "Orchard", True),
            (7, 4, "2024-08-09", "E", n, 0, "", "Docks", True),
            (8, 4, "2024-08-10", "E", n + 1, 0, "", "Docks", True),
            (4, 5, "2024-08-09", "S", 7, 0, "", "Ridge", True),
        ],
        [
            # Same-day skips ordered by ID, including a run split by the calendar year.
            (51, 1, "2022-01-01", "S", 0, 0, "", "Ridge", True),
            (55, 2, "2022-01-01", "S", 0, 0, "", "Ridge", True),
            (21, 1, "2022-01-01", "S", 0, 0, "", "Ridge", True),
            (18, 2, "2022-01-01", "S", 0, 0, "", "Ridge", True),
            (61, 1, "2021-12-31", "S", 0, 0, "", "Ridge", True),
            (16, 2, "2022-01-01", "S", 0, 0, "", "Ridge", True),
        ],
    ]


def _attempts() -> list[list[tuple]]:
    n = 2**52 + 8
    return [
        [],
        [(31, 1, "2022-01-01", "D", 0, -14, "HOLD", "Silver", True)],
        [
            # Only LF separates lines. A blank string and a missing note have different meanings.
            (1, 1, "2024-02-01", "A", 1, 1, "HOLD", "Jade", True),
            (2, 1, "2024-02-01", "A", 2, 2, "HOLD\nend", "Silver", True),
            (3, 1, "2024-02-02", "A", 3, 3, "a\nHOLD\nb", "Amber", True),
            (4, 2, "2024-02-01", "A", 4, 4, "a\nHOLD", "Jade", True),
            (5, 2, "2024-02-01", "A", 5, 5, "HOLD\r\n", "Silver", False),
            (6, 3, "2024-02-02", "A", 6, 6, " HOLD", "Amber", False),
            (7, 3, "2024-02-02", "A", 7, 7, "HOLD\t", "Amber", False),
            (8, 3, "2024-02-02", "A", 8, 8, "a\u2028HOLD", "Amber", False),
            (9, 4, "2024-02-02", "R", 9, -9, None, "Amber", False),
            (10, 4, "2024-02-02", "R", 0, 10, "", "Jade", False),
            (11, 4, "2024-02-03", "R", 0, 11, " ", "Jade", False),
            (12, 5, "2024-02-04", "D", 0, 12, "withhold HOLDING", "Silver", False),
            (13, 5, "2024-02-04", "A", 0, 13, "hold", "Silver", False),
            (14, 5, "2024-02-04", "A", 0, 14, "HOLDER\nHOLD\n", "Silver", True),
        ],
        [
            # A manuscript-day counts once across studios. Crossing studios alone is insufficient.
            (50, 1, "2024-03-01", "R", 8, -8, "", "Amber", False),
            (12, 1, "2024-03-01", "A", 2, 5, "", "Jade", False),
            (35, 1, "2024-03-01", "R", 3, 7, "", "Jade", False),
            (16, 1, "2024-03-01", "A", 1, 2, "", "Amber", False),
            (22, 1, "2024-03-01", "R", 5, 6, "", "Amber", False),
            (2, 1, "2024-03-02", "R", 1, -3, "", "Silver", False),
            (4, 1, "2024-03-02", "A", 2, 1, "", "Silver", False),
            (41, 2, "2024-03-01", "R", 1, 2, "", "Silver", False),
            (14, 2, "2024-03-01", "A", 2, 3, "", "Jade", False),
            (11, 2, "2024-03-01", "R", 1, 1, "", "Silver", False),
        ],
        [
            # One clean December and one contaminated December. January is split across years.
            (1, 1, "2022-12-30", "R", 1, 2, "", "Amber", False),
            (2, 1, "2022-12-31", "A", 1, 4, "", "Silver", False),
            (3, 2, "2022-12-31", "A", 1, 6, "", "Jade", False),
            (4, 2, "2023-01-01", "R", 1, 8, "", "Amber", False),
            (5, 2, "2023-01-02", "R", 1, 3, "", "Amber", False),
            (6, 3, "2023-12-01", "A", 1, 5, "", "Amber", False),
            (7, 4, "2023-12-02", "A", 1, 7, "", "Jade", False),
            (8, 4, "2023-12-03", "R", 1, 9, "", "Silver", False),
            (9, 4, "2023-12-31", "D", 1, 1, "", "Silver", False),
            (10, 5, "2024-01-01", "A", 1, 4, "", "Silver", False),
            (11, 5, "2024-01-03", "R", 1, 6, "", "Jade", False),
        ],
        [
            # A same-day acceptance is insufficient. An earlier acceptance can have a higher ID.
            (15, 5, "2024-02-29", "D", 5, -2, "HOLD", "Amber", True),
            (21, 5, "2024-02-29", "A", 3, -7, "HOLD", "Silver", True),
            (20, 5, "2024-03-01", "R", 0, -3, None, "Silver", False),
            (30, 6, "2024-02-28", "A", 2, -1, "", "Jade", False),
            (6, 6, "2024-02-29", "D", 3, -6, "", "Jade", False),
            (3, 6, "2024-03-01", "A", 4, -8, "", "Amber", False),
            (4, 6, "2024-03-01", "D", 4, -5, "", "Silver", False),
            (2, 6, "2024-03-02", "R", 5, -9, "", "Amber", False),
            (9, 7, "2024-02-28", "D", 0, -4, "", "Amber", False),
            (5, 7, "2024-02-29", "R", 7, -7, "", "Jade", False),
        ],
        [
            # A different studio may be hidden by another attempt at the original studio.
            (10, 1, "2024-06-07", "A", 0, 0, "HOLD", "Jade", True),
            (18, 1, "2024-06-07", "R", 0, 0, "HOLD", "Amber", True),
            (12, 1, "2024-06-08", "R", 0, 0, "HOLD", "Amber", True),
            (14, 1, "2024-06-10", "R", 0, 0, "HOLD", "Silver", True),
            (2, 2, "2024-06-08", "A", 0, 0, "HOLD", "Jade", True),
            (6, 3, "2024-06-09", "R", 0, 0, "HOLD", "Amber", True),
            (7, 3, "2024-06-09", "R", 0, 0, "HOLD", "Amber", True),
        ],
        [
            # One-unit precision in a total over 2**53 affects the studio mean.
            (7, 1, "2023-09-10", "A", n, n, "", "Jade", False),
            (3, 1, "2023-09-10", "A", n + 1, n - 1, "", "Jade", False),
            (6, 1, "2023-09-10", "R", 0, n, None, "Jade", False),
            (2, 1, "2023-09-11", "R", n, 2, None, "Amber", False),
            (4, 2, "2023-09-11", "R", n + 1, -2, None, "Amber", False),
            (1, 2, "2023-09-11", "A", 0, 0, None, "Silver", False),
        ],
    ]
