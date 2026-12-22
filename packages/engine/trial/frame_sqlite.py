"""Independent SQLite answers for the numerical development-frame questions."""

import sqlite3
from contextlib import closing

_QUERIES = {
    (51, 0): """
        SELECT coalesce(sum(units), 0)
        FROM detail
        WHERE (status = 'T' AND location = 'Madder' AND flagged)
           OR (status = 'X' AND location = 'Lichen' AND NOT flagged)
    """,
    (51, 1): """
        SELECT count(*) FROM (
            SELECT entity FROM detail GROUP BY entity
            -- Missing treatments produce NULL and cannot satisfy the comparison.
            HAVING sum(cents) FILTER (WHERE status = 'T')
                 > sum(cents) FILTER (WHERE status = 'X')
        )
    """,
    (51, 2): """
        SELECT count(DISTINCT s.day)
        FROM detail AS s JOIN detail AS r ON r.day = date(s.day, '+1 day')
        WHERE s.status = 'S' AND s.location = 'Amber'
          AND r.status = 'R' AND r.location = 'Flax'
    """,
    (51, 3): """
        WITH holds AS (
            SELECT entity, min(day) AS held FROM detail WHERE flagged GROUP BY entity
        ), intervals AS (
            SELECT entity, held, min(day) AS fixed
            FROM holds JOIN detail USING (entity)
            WHERE status = 'X' AND day > held
            GROUP BY entity, held
        )
        SELECT coalesce(sum(cents), 0)
        FROM intervals JOIN detail USING (entity)
        WHERE status = 'R' AND day > held AND day < fixed
    """,
    (52, 0): """
        SELECT count(DISTINCT entity)
        FROM detail
        WHERE (status = 'P' AND location = 'Spindle' AND flagged)
           OR (status = 'C' AND location = 'Piston' AND NOT flagged)
    """,
    (52, 1): """
        SELECT count(*) FROM (
            SELECT location FROM detail GROUP BY location
            HAVING count(DISTINCT entity) FILTER (WHERE status = 'A')
                 > count(DISTINCT entity) FILTER (WHERE status = 'K')
        )
    """,
    (52, 2): """
        SELECT count(*) FROM (
            SELECT entity FROM work_order JOIN detail USING (entity)
            WHERE status = 'C'
            GROUP BY entity, opened
            HAVING min(day) BETWEEN opened AND date(opened, '+6 days')
        )
    """,
    (52, 3): """
        WITH totals AS (
            SELECT entity, region, coalesce(sum(units), 0) AS minutes,
                   coalesce(sum(cents), 0) - authorised AS overrun
            FROM work_order LEFT JOIN detail USING (entity)
            GROUP BY entity, region, authorised
        ), ranked AS (
            SELECT minutes, rank() OVER (PARTITION BY region ORDER BY overrun DESC) AS place
            FROM totals WHERE overrun > 0
        )
        SELECT coalesce(sum(minutes), 0) FROM ranked WHERE place = 1
    """,
    (53, 0): """
        SELECT count(*)
        FROM detail
        WHERE (status = 'D' AND location = 'Ridge' AND flagged)
           OR (status = 'L' AND location = 'Marsh' AND NOT flagged)
    """,
    (53, 1): """
        WITH networks(location) AS (
            VALUES ('Dune'), ('Marsh'), ('Ridge'), ('Prairie'), ('Estuary')
        ), totals AS (
            SELECT location, coalesce(sum(units), 0) AS readings
            FROM networks LEFT JOIN detail USING (location)
            GROUP BY location
        )
        SELECT max(readings) - min(readings) FROM totals
    """,
    (53, 2): """
        SELECT coalesce(max(stations), 0) FROM (
            SELECT count(DISTINCT entity) AS stations FROM detail
            WHERE status = 'W'
            -- The week ends on this Sunday, including when day itself is Sunday.
            GROUP BY date(day, 'weekday 0')
        )
    """,
    (53, 3): """
        WITH days AS (
            SELECT entity, day, sum(units) AS readings
            FROM detail GROUP BY entity, day
            HAVING count(*) FILTER (WHERE status <> 'V' OR flagged) = 0
        ), stations AS (
            SELECT entity, min(readings) AS lowest
            FROM days GROUP BY entity HAVING count(*) >= 2
        )
        SELECT coalesce(sum(lowest), 0) FROM stations
    """,
}


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate one original question index over the already scoped tables."""
    if type(d) is not int or type(i) is not int or (d, i) not in _QUERIES:
        raise ValueError("Unknown numerical frame question")
    with closing(sqlite3.connect(":memory:")) as db:
        if d == 52:
            db.execute("""
                CREATE TABLE work_order (
                    entity INTEGER PRIMARY KEY, opened TEXT, authorised INTEGER, region TEXT
                )
            """)
            db.executemany("INSERT INTO work_order VALUES (?, ?, ?, ?)", visible[0])
        db.execute("""
            CREATE TABLE detail (
                id INTEGER PRIMARY KEY, entity INTEGER, day TEXT, status TEXT, units INTEGER,
                cents INTEGER, note TEXT, location TEXT, flagged INTEGER
            )
        """)
        db.executemany("INSERT INTO detail VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", visible[-1])
        return db.execute(_QUERIES[d, i]).fetchone()[0]
