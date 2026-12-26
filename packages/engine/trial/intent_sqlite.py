"""Independent SQLite answers to the numerical T-001 intent questions."""

import sqlite3
from contextlib import closing

_QUERIES = {
    (51, 0): """
        SELECT COALESCE(SUM(cents), 0)
        FROM details
        WHERE area = 'Amber' AND status = 'T'
          AND ABS(units) BETWEEN 1 AND 50 AND verified = 0
    """,
    (51, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity
            FROM details
            WHERE status = 'X'
            GROUP BY entity
            HAVING SUM(cents) FILTER (WHERE area = 'Madder')
                 > SUM(cents) FILTER (WHERE area = 'Lichen')
        )
    """,
    (51, 2): """
        SELECT COUNT(DISTINCT tint.entity)
        FROM details AS tint
        JOIN details AS rinse ON rinse.entity = tint.entity
                             AND rinse.day = DATE(tint.day, '+1 day')
        WHERE tint.area = 'Flax' AND tint.status = 'T'
          AND rinse.area = 'Flax' AND rinse.status = 'R'
          AND STRFTIME('%d', rinse.day) = '01'
    """,
    (51, 3): """
        WITH holds AS (
            SELECT entity, MIN(day) AS held
            FROM details WHERE verified = 1
            GROUP BY entity
        ), intervals AS (
            SELECT entity, held, MIN(day) AS fixed
            FROM holds JOIN details USING (entity)
            WHERE status = 'X' AND day > held
            GROUP BY entity, held
        ), balances AS (
            SELECT entity, area, SUM(cents) AS net
            FROM intervals JOIN details USING (entity)
            WHERE day > held AND day <= fixed
            GROUP BY entity, area
        )
        SELECT COALESCE(SUM(net), 0) FROM balances WHERE net > 0
    """,
    (52, 0): """
        SELECT COALESCE(SUM(cents), 0)
        FROM work_orders JOIN details USING (entity)
        WHERE region = 'Iron Valley' AND authorised >= 25000
          AND status = 'C' AND area = 'Spindle' AND verified = 1
    """,
    (52, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity
            FROM details
            WHERE status = 'C'
            GROUP BY entity
            HAVING SUM(units) FILTER (WHERE area = 'Spindle')
                 > SUM(units) FILTER (WHERE area = 'Pulley')
               AND SUM(cents) FILTER (WHERE area = 'Spindle')
                 < SUM(cents) FILTER (WHERE area = 'Pulley')
        )
    """,
    (52, 2): """
        WITH starts AS (
            SELECT entity, MIN(day) AS started
            FROM details WHERE status = 'A'
            GROUP BY entity
        )
        SELECT COUNT(*) FROM work_orders JOIN starts USING (entity)
        WHERE opened < (SELECT DATE(MIN(opened), '+14 days') FROM work_orders)
          AND started = DATE(opened, '+1 day')
    """,
    (52, 3): """
        WITH charges AS (
            SELECT entity, SUM(cents) AS net
            FROM details WHERE status = 'C'
            GROUP BY entity
        ), balances AS (
            SELECT region, SUM(COALESCE(net, 0) - authorised) AS deficit
            FROM work_orders LEFT JOIN charges USING (entity)
            GROUP BY region
        )
        SELECT COALESCE(SUM(deficit), 0) FROM balances WHERE deficit > 0
    """,
    (53, 0): """
        SELECT COALESCE(SUM(ABS(cents)), 0)
        FROM details
        WHERE area IN ('Dune', 'Prairie') AND status = 'V' AND ABS(cents) >= 50
    """,
    (53, 1): """
        WITH daily AS (
            SELECT entity, day, COUNT(*) AS checks
            FROM details GROUP BY entity, day
        ), stations AS (
            SELECT entity, SUM(checks) AS total, COUNT(*) AS active_days
            FROM daily GROUP BY entity
        )
        SELECT COALESCE(SUM(checks), 0)
        FROM daily JOIN stations USING (entity)
        WHERE checks * active_days > total
    """,
    (53, 2): """
        SELECT COUNT(*) FROM (
            SELECT STRFTIME('%Y-%m', day) AS month
            FROM details WHERE area = 'Dune' AND status = 'E'
            GROUP BY month
            HAVING MIN(STRFTIME('%w', day) IN ('0', '6')) = 0
               AND MAX(STRFTIME('%w', day) IN ('0', '6')) = 1
        )
    """,
    (53, 3): """
        WITH daily AS (
            SELECT entity, day, SUM(cents) AS net
            FROM details GROUP BY entity, day
        ), peaks AS (
            SELECT entity, MAX(net) AS peak
            FROM daily GROUP BY entity
        )
        SELECT COALESCE(SUM(peak - 100), 0) FROM peaks WHERE peak > 100
    """,
}


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate an original question index using only the supplied visible rows."""
    if type(d) is not int or type(i) is not int or (d, i) not in _QUERIES:
        raise ValueError("Unknown numerical intent question")

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            """CREATE TABLE details (
                id INTEGER, entity INTEGER, day TEXT, status TEXT, units INTEGER,
                cents INTEGER, note TEXT, area TEXT, verified INTEGER
            )"""
        )
        db.executemany("INSERT INTO details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", visible[-1])
        if d == 52:
            db.execute(
                """CREATE TABLE work_orders (
                    entity INTEGER PRIMARY KEY, opened TEXT, authorised INTEGER, region TEXT
                )"""
            )
            db.executemany("INSERT INTO work_orders VALUES (?, ?, ?, ?)", visible[0])
        result: int = db.execute(_QUERIES[d, i]).fetchone()[0]
        return result
