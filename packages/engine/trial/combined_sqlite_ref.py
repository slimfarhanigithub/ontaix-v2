"""Independent SQLite answers to the twelve numerical questions, given scoped rows."""

import sqlite3
from contextlib import closing

_SQL = {
    (38, 0): """
        SELECT COALESCE(SUM(quantity), 0)
        FROM events
        WHERE location IN ('Indigo', 'Snow') AND status = 'W' AND cents < 0
    """,
    (38, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity FROM events GROUP BY entity
            HAVING MAX(status = 'R') AND NOT MAX(status = 'W')
        )
    """,
    (38, 2): """
        SELECT COUNT(*) FROM (
            SELECT location, day FROM events GROUP BY location, day
            HAVING SUM(cents) < 0 AND MAX(cents) > 0
        )
    """,
    (38, 3): """
        WITH steps AS (
            SELECT quantity,
                   ROW_NUMBER() OVER lot AS ordinal,
                   LAG(quantity) OVER lot AS previous_quantity
            FROM events
            WINDOW lot AS (PARTITION BY entity ORDER BY day, id)
        )
        SELECT COUNT(*) FROM steps
        WHERE ordinal = 2 AND quantity < previous_quantity
    """,
    (39, 0): """
        SELECT COALESCE(SUM(quantity), 0)
        FROM events JOIN consignments USING (entity)
        WHERE district = 'Delta' AND status = 'I' AND flag = 1
    """,
    (39, 1): """
        SELECT COALESCE(SUM(retainer), 0) FROM consignments
        WHERE entity IN (
            SELECT entity FROM events
            WHERE location IN ('Sable', 'Thistle')
            GROUP BY entity HAVING COUNT(DISTINCT location) = 2
        )
    """,
    (39, 2): """
        SELECT COUNT(*) FROM (
            SELECT entity FROM consignments LEFT JOIN events USING (entity)
            GROUP BY entity, retainer
            HAVING COALESCE(SUM(cents), 0) > retainer
        )
    """,
    (39, 3): """
        WITH first_days AS (
            SELECT entity, MIN(day) AS day
            FROM events JOIN consignments USING (entity)
            WHERE day >= booking_day
            GROUP BY entity
        )
        SELECT COALESCE(SUM(quantity), 0)
        FROM events JOIN first_days USING (entity, day)
    """,
    (40, 0): """
        SELECT COALESCE(SUM(cents), 0) FROM events
        WHERE status = 'T' AND location IN ('Atrium', 'Market') AND quantity >= 15
    """,
    (40, 1): """
        SELECT COUNT(DISTINCT entity) FROM (
            SELECT entity, location FROM events GROUP BY entity, location
            HAVING MIN(flag) = 0 AND MAX(flag) = 1
        )
    """,
    (40, 2): """
        SELECT COUNT(*) FROM (
            SELECT day FROM events
            WHERE status = 'H' AND location IN ('Forum', 'Park')
            GROUP BY day
            HAVING SUM(CASE WHEN location = 'Forum' THEN quantity ELSE -quantity END) > 0
        )
    """,
    (40, 3): """
        WITH sessions AS (
            SELECT status,
                   LEAD(quantity) OVER (PARTITION BY entity ORDER BY day, id) AS following_minutes
            FROM events
        )
        SELECT COALESCE(SUM(following_minutes), 0) FROM sessions WHERE status = 'R'
    """,
}


def answer(d: int, i: int, rows: tuple) -> int:
    """Query an isolated in-memory database. Unsupported questions raise ValueError."""
    if (d, i) not in _SQL:
        raise ValueError(f"No numerical question for domain {d}, index {i}")
    with closing(sqlite3.connect(":memory:")) as db:
        if d == 39:
            parents, details = rows
            db.execute("CREATE TABLE consignments (entity, booking_day, retainer, district)")
            db.executemany("INSERT INTO consignments VALUES (?, ?, ?, ?)", parents)
        else:
            (details,) = rows
        db.execute("CREATE TABLE events (id, entity, day, status, quantity, cents, note, location, flag)")
        db.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", details)
        return db.execute(_SQL[d, i]).fetchone()[0]
