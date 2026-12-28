"""SQLite answers for the calibration bank, in question order."""

import sqlite3
from contextlib import closing

GAPS = [
    "fuel consumption in litres",
    "fuel consumption in liters",
    "litres of fuel consumed",
    "liters of fuel consumed",
    "fuel used in litres",
    "fuel used in liters",
    "fuel consumed in litres",
    "fuel consumed in liters",
]


_QUERIES = (
    """
    SELECT COALESCE(SUM(cents), 0)
    FROM events
    WHERE location = 'Alto' AND cents < 0
    """,
    """
    SELECT COALESCE(SUM(c.retainer), 0)
    FROM consignments AS c
    WHERE NOT EXISTS (
        SELECT 1 FROM events AS e
        WHERE e.entity = c.id AND e.status = 'R' AND e.day >= c.booking_day
    )
    """,
    """
    SELECT COUNT(*) FROM (
        SELECT location
        FROM events
        GROUP BY location
        HAVING MAX(CASE WHEN status = 'T' THEN quantity END)
             > MAX(CASE WHEN status = 'H' THEN quantity END)
    )
    """,
)


def answer(i: int, rows: tuple) -> int:
    """Return one numerical answer for already scoped input rows."""
    if not 0 <= i < len(_QUERIES):
        raise ValueError(f"No numerical answer for question {i}")
    with closing(sqlite3.connect(":memory:")) as db:
        if i == 1:
            parents, details = rows
            db.execute("CREATE TABLE consignments (id, booking_day, retainer, district)")
            db.executemany("INSERT INTO consignments VALUES (?, ?, ?, ?)", parents)
        else:
            (details,) = rows
        db.execute("CREATE TABLE events (id, entity, day, status, quantity, cents, note, location, flag)")
        db.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", details)
        return db.execute(_QUERIES[i]).fetchone()[0]
