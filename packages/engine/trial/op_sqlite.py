"""SQLite answers to the numerical Operation Five questions on visible synthetic rows."""

import sqlite3
from contextlib import closing

_QUERIES = {
    (51, 0): """
        SELECT COALESCE(SUM(quantity), 0)
        FROM detail
        WHERE area IN ('Amber', 'Flax') AND status = 'X' AND cents >= 500 AND NOT flagged
    """,
    (51, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity FROM detail GROUP BY entity
            -- A missing house yields NULL, so the comparison requires visits to both.
            HAVING SUM(cents) FILTER (WHERE area = 'Lichen')
                 > SUM(cents) FILTER (WHERE area = 'Madder')
        )
    """,
    (51, 2): """
        SELECT COUNT(DISTINCT first_day.entity)
        FROM detail AS first_day
        JOIN detail AS last_day
          ON last_day.entity = first_day.entity
         AND last_day.day = date(first_day.day, '-1 day')
        WHERE strftime('%d', first_day.day) = '01'
    """,
    (51, 3): """
        WITH daily AS (
            SELECT entity, day, SUM(cents) AS cost FROM detail GROUP BY entity, day
        ), changes AS (
            SELECT entity, cost - LAG(cost) OVER (PARTITION BY entity ORDER BY day) AS delta
            FROM daily
        ), rises AS (
            SELECT entity, MAX(delta) AS largest FROM changes WHERE delta > 0 GROUP BY entity
        )
        SELECT COALESCE(SUM(largest), 0) FROM rises
    """,
    (52, 0): """
        SELECT COALESCE(SUM(cents), 0)
        FROM detail
        WHERE area = 'Pulley' AND status IN ('A', 'P') AND flagged
          AND quantity >= 30 AND quantity < 90
    """,
    (52, 1): """
        WITH regions(region) AS (
            VALUES ('Iron Valley'), ('Basin'), ('Orchard'), ('Heath')
        ), eligible AS (
            SELECT region, authorised FROM work_orders
            WHERE id IN (SELECT entity FROM detail WHERE status = 'C')
        ), totals AS (
            SELECT COALESCE(SUM(authorised), 0) AS total
            FROM regions LEFT JOIN eligible USING (region)
            GROUP BY region
        )
        SELECT MAX(total) - MIN(total) FROM totals
    """,
    (52, 2): """
        SELECT COUNT(*) FROM (
            SELECT date(day, 'weekday 0') AS sunday
            FROM detail WHERE area = 'Spindle'
            GROUP BY sunday
            HAVING SUM(CASE WHEN strftime('%w', day) IN ('0', '6')
                            THEN quantity ELSE -quantity END) > 0
        )
    """,
    (52, 3): """
        WITH completed AS (
            SELECT entity, SUM(cents) AS charges
            FROM detail WHERE status = 'C'
            GROUP BY entity HAVING COUNT(*) FILTER (WHERE area = 'Piston') > 0
        )
        SELECT COALESCE(SUM(charges - authorised), 0)
        FROM completed JOIN work_orders ON entity = id
        WHERE charges > authorised
    """,
    (53, 0): """
        SELECT COUNT(*) FROM detail
        WHERE area IN ('Dune', 'Estuary') AND cents <= -100 AND NOT flagged
    """,
    (53, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity FROM detail GROUP BY entity
            HAVING COUNT(*) FILTER (WHERE status IN ('L', 'E'))
                 > COUNT(*) FILTER (WHERE status = 'V')
        )
    """,
    (53, 2): """
        SELECT COUNT(*) FROM (
            SELECT DISTINCT entity, day FROM detail
            WHERE status IN ('D', 'W') AND strftime('%w', day) IN ('0', '6')
        )
    """,
    (53, 3): """
        WITH monthly AS (
            SELECT -SUM(cents) AS loss FROM detail
            WHERE NOT flagged GROUP BY entity, strftime('%Y-%m', day)
        )
        SELECT COALESCE(SUM(loss - 500), 0) FROM monthly WHERE loss > 500
    """,
}


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate one fixed query in a fresh database populated only with the supplied rows."""
    if type(d) is not int or type(i) is not int or (d, i) not in _QUERIES:
        raise ValueError("Unknown numerical question")

    with closing(sqlite3.connect(":memory:")) as db:
        if d == 52:
            orders, details = visible
            db.execute("""
                CREATE TABLE work_orders (id INTEGER, opened TEXT, authorised INTEGER, region TEXT)
            """)
            db.executemany("INSERT INTO work_orders VALUES (?, ?, ?, ?)", orders)
        else:
            (details,) = visible
        db.execute("""
            CREATE TABLE detail (
                id INTEGER, entity INTEGER, day TEXT, status TEXT, quantity INTEGER,
                cents INTEGER, note TEXT, area TEXT, flagged INTEGER
            )
        """)
        db.executemany("INSERT INTO detail VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", details)
        return db.execute(_QUERIES[d, i]).fetchone()[0]
