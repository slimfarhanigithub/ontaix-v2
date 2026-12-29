"""Independent, already-visible event fixtures for the mill and nursery releases."""

from datetime import date, timedelta


def _mill_sparse():
    # No inspections or holds. The first two batches straddle 5% scrap.
    return [
        (1, "2024-02-23", "P", 20, 1, None, "Ash"),
        (1, "2024-02-29", "S", 1, -1, "", "Ash"),
        (2, "2024-02-21", "P", 21, 0, "hold", "Birch"),
        (2, "2024-02-21", "S", 1, 0, None, "Birch"),
        (3, "2024-01-03", "P", 0, 0, " ", "Lake"),
        (4, "2024-01-04", "S", 0, -1, "", "Lake"),
        (5, "2024-01-05", "P", 1, 1, None, "Lake"),
        (6, "2024-01-06", "P", 19, 9999, None, "Birch"),
        (7, "2024-01-07", "S", 1, 1, None, "Birch"),
        (8, "2024-01-08", "P", 2, 0, None, "Ash"),
        (9, "2024-01-09", "S", 0, 0, None, "Ash"),
        (10, "2024-01-10", "P", 1, 1, None, "Birch"),
        (11, "2024-01-11", "P", 0, 1, None, "Birch"),
        (12, "2024-01-12", "S", 1, -1, None, "Ash"),
        (13, "2024-01-13", "P", 10, 10, None, "Lake"),
        (14, "2024-01-14", "S", 0, 0, None, "Lake"),
        (15, "2024-01-15", "P", 2, 2, None, "Ash"),
        (16, "2024-01-16", "P", 1, 1, None, "Lake"),
        (17, "2024-01-17", "S", 3, 0, None, "Ash"),
        (18, "2024-03-01", "S", 0, 0, None, "Birch"),
    ]


def _mill_dense():
    rows = [
        (1, "2023-12-31", "P", 100, -23, " HOLD", "Ash"),
        (1, "2023-12-31", "I", 80, 19, "HOLD", "Ash"),
        (1, "2023-12-31", "I", 90, -17, "HOLD\nHOLD", "Lake"),
        (1, "2023-12-31", "I", 40, 11, "HOLD\r\n", "Birch"),
        (1, "2023-12-31", "S", 2, 7, "λ\nHOLD\n", "Lake"),
        (1, "2024-01-01", "I", 3, -13, "", "Ash"),
        (1, "2024-01-01", "S", 3, -3, "HOLD\n末", "Lake"),
        (1, "2024-01-01", "P", 0, 2, None, "Ash"),
        (1, "2024-01-07", "I", 0, 1, "hold", "Ash"),
        (2, "2023-12-31", "P", 100, -11, "\t", "Birch"),
        (2, "2023-12-31", "P", 100, 5, "HOLD ", "Lake"),
        (2, "2023-12-31", "I", 200, -1, "unHOLD", "Lake"),
        (2, "2024-01-01", "S", 5, -8, None, "Ash"),
        (2, "2024-01-01", "S", 4, 8, None, "Ash"),
        (2, "2024-01-06", "S", 0, 1, "HOLD\t", "Birch"),
        (3, "2024-02-28", "I", 5, -48, "HOLD", "Lake"),
        (3, "2024-02-28", "S", 40, -7, None, "Lake"),
        (3, "2024-02-28", "S", 40, -7, None, "Lake"),
        (3, "2024-02-28", "S", 0, 3, "\nHOLD", "Lake"),
        (3, "2024-02-29", "S", 0, 3, "HOLD", "Birch"),
        (3, "2024-02-29", "S", 14, -4, "HOLD\u2028", "Birch"),
        (3, "2024-03-01", "I", 1, 10, "HOLD", "Birch"),
        (4, "2024-02-28", "P", 20, 21, "ok", "Birch"),
        (4, "2024-02-28", "I", 1, -22, "\u00a0", "Birch"),
        (4, "2024-02-28", "I", 1, -1, " ", "Ash"),
        (4, "2024-02-29", "I", 3, -7, "ok", "Birch"),
        (4, "2024-02-29", "I", 3, -7, "ok", "Birch"),
        (4, "2024-03-01", "S", 1, 1, None, "Lake"),
        (5, "2024-02-29", "S", 900, -20, "wrong\rHOLD", "Ash"),
        (5, "2024-02-29", "I", 12, 12, "HOLD\n", "Lake"),
        (5, "2024-02-29", "P", 0, 15, "x", "Birch"),
        (5, "2024-02-29", "S", 900, 20, "HOLD", "Lake"),
        (6, "2024-03-05", "P", 43, -1, "HOLD", "Lake"),
        (6, "2024-03-05", "P", 43, -1, "HOLD", "Ash"),
        (6, "2024-03-05", "I", 4, -2, "HOLD", "Ash"),
        (6, "2024-03-05", "I", 4, 2, "HOLD", "Lake"),
    ]
    for i in range(13):
        day = (date(2024, 2, 22) + timedelta(days=i)).isoformat()
        rows.append((7, day, "P", 3 + i, (-1) ** i * i, None, "Ash"))
    return rows


def _nursery_sparse():
    # Singleton lots, one documented dispatch and no transplants.
    rows: list[tuple] = [(1, "2024-02-29", "D", 1, 1, "sent", "Rose")]
    for i in range(19):
        day = (date(2024, 2, 1) + timedelta(days=i)).isoformat()
        rows.append((2 + i, day, "R", i % 3, i % 3, None, ("Elm", "Ivy", "Rose")[i % 3]))
    return rows


def _nursery_dense():
    # Equal movement counts on either side of New Year, different receipt totals.
    rows = [
        (1, "2023-12-31", "R", 42, -9800, " \t ", "Rose"),
        (1, "2023-12-31", "R", 41, 22, "ok", "Ivy"),
        (1, "2023-12-31", "R", 41, 22, "ok", "Ivy"),
        (1, "2023-12-31", "T", 10, -5, "é", "Elm"),
        (1, "2023-12-31", "T", 12, -6, "é", "Rose"),
        (2, "2023-12-31", "D", 50, -19, "Sent", "Elm"),
        (2, "2023-12-31", "T", 0, 1, "", "Elm"),
        (3, "2023-12-31", "D", 48, 21, "\t", "Ivy"),
        (4, "2023-12-31", "R", 5, 5, None, "Ivy"),
        (1, "2024-01-01", "T", 1, 1, "ok", "Rose"),
        (2, "2024-01-01", "R", 0, 0, "ok", "Elm"),
        (2, "2024-01-01", "T", 1, 0, "ok", "Elm"),
        (2, "2024-01-01", "D", 50, 18, "sent", "Elm"),
        (2, "2024-01-01", "D", 49, 2, "sent ", "Rose"),
        (3, "2024-01-01", "D", 48, -21, None, "Ivy"),
        (4, "2024-01-01", "R", 17, -17, "ok", "Rose"),
        (4, "2024-01-01", "R", 3, -4, "ok", "Ivy"),
        (4, "2024-01-01", "D", 3, 4, " sent", "Ivy"),
        (1, "2024-01-07", "D", 51, 91, "Sent", "Elm"),
        (1, "2024-01-07", "D", 51, -92, "Sent", "Elm"),
        (1, "2024-01-07", "D", 51, 300, "sent", "Rose"),
        (5, "2024-02-23", "R", 1, -1, "\n", "Rose"),
        (5, "2024-02-29", "D", 51, 0, "é", "Elm"),
        (5, "2024-03-01", "D", 34, -1, "e\u0301", "Rose"),
        (6, "2024-02-22", "R", 2, 1, "ok", "Ivy"),
        (6, "2024-02-29", "D", 0, -9, "\u00a0", "Ivy"),
        (7, "2024-02-29", "D", 0, 9, "\t ", "Rose"),
        (7, "2024-02-29", "R", 1, -7, "x", "Rose"),
        (7, "2024-02-29", "T", 19, 1, "x", "Elm"),
        (8, "2024-02-28", "D", 1, -10, "", "Ivy"),
        (8, "2024-02-28", "D", 2, -10, "  ", "Rose"),
        (8, "2024-02-28", "T", 8, 1, None, "Ivy"),
        (9, "2024-03-02", "R", 4, 3, "\n", "Ivy"),
        (9, "2024-03-02", "T", 3, -2, "\r", "Rose"),
        (9, "2024-03-02", "R", 2, -1, "x", "Rose"),
        (9, "2024-03-02", "D", 5, -1, "\n", "Ivy"),
        (10, "2024-12-01", "D", 3, 20000, "Sent", "Elm"),
        (10, "2024-02-01", "T", 2, -500, " ", "Elm"),
        (10, "2024-01-04", "R", 8, 34, "ok", "Elm"),
        (11, "2024-01-04", "T", 1, -5, " \t", "Ivy"),
    ]
    for i in range(14):
        day = (date(2024, 2, 22) + timedelta(days=i)).isoformat()
        rows.append((12, day, "T", i + 1, (-1) ** i, "ok" if i else None, "Rose"))
    return rows


def population(domain: int, k: int) -> list[tuple]:
    """Return visible events with distinct IDs and a derived ninth field."""
    factory = {
        (28, 0): _mill_sparse,
        (28, 1): _mill_dense,
        (29, 0): _nursery_sparse,
        (29, 1): _nursery_dense,
    }[domain, k]
    events = []
    for i, row in enumerate(factory(), 1):
        note = row[5] or ""
        verified = "HOLD" in note.split("\n") if domain == 28 else not note.strip(" \t")
        events.append((domain * 10000 + k * 1000 + i, *row, verified))
    # Neither input position nor ID alone gives the chronological order.
    return events[::-1]
