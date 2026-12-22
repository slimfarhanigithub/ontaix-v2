"""Independent SQLite answers for the numerical clause contrasts.

The caller supplies permission-filtered rows. Only the fixed statements below
run against the temporary database. All row values are bound parameters.
"""

import sqlite3
from contextlib import closing

_SQL = {
    (51, 0): """
        SELECT COALESCE(SUM(qty), 0)
        FROM detail
        WHERE code = 'B' AND area IN ('Amber', 'Lichen')
          AND qty > 0 AND cents > qty AND cents <= 4 * qty
    """,
    (51, 1): """
        WITH houses AS (
            SELECT SUM(CASE WHEN flag THEN qty ELSE 0 END) AS held_metres,
                   SUM(qty) AS metres,
                   COUNT(*) FILTER (WHERE flag) AS held_passes,
                   COUNT(*) AS passes
            FROM detail
            WHERE qty > 0
            GROUP BY area
        )
        SELECT COUNT(*) FROM houses
        WHERE share_less(held_metres, metres, held_passes, passes)
    """,
    (51, 2): """
        WITH batches AS (
            SELECT MAX(day) FILTER (WHERE code = 'R') AS last_rinse,
                   MIN(day) FILTER (WHERE code = 'X') AS first_fix
            FROM detail
            GROUP BY entity_id
        )
        SELECT COUNT(*) FROM batches
        WHERE julianday(first_fix) - julianday(last_rinse) BETWEEN 2 AND 5
    """,
    (51, 3): """
        WITH daily AS (
            SELECT area, day, SUM(qty) FILTER (WHERE code = 'B') AS bleached,
                   SUM(cents) AS all_costs
            FROM detail
            GROUP BY area, day
            HAVING COUNT(*) FILTER (WHERE code = 'B') > 0
        ), ranked AS (
            SELECT all_costs, RANK() OVER (
                PARTITION BY area ORDER BY bleached DESC
            ) AS place
            FROM daily
        )
        SELECT COALESCE(SUM(all_costs), 0) FROM ranked WHERE place = 1
    """,
    (51, 4): """
        SELECT COUNT(*) FROM (
            SELECT entity_id FROM detail
            GROUP BY entity_id
            HAVING COUNT(*) FILTER (WHERE code = 'S') > 0
               AND COUNT(*) FILTER (WHERE code = 'S') < COUNT(*) FILTER (WHERE code = 'R')
               AND SUM(qty) FILTER (WHERE code = 'S') > SUM(qty) FILTER (WHERE code = 'R')
        )
    """,
    (52, 0): """
        SELECT COALESCE(SUM(cents), 0)
        FROM detail
        WHERE flag AND area IN ('Piston', 'Pulley') AND qty > 15 AND qty <= 90
    """,
    (52, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity_id FROM detail
            GROUP BY entity_id
            HAVING SUM(qty) FILTER (WHERE code IN ('Q', 'A'))
                 < SUM(qty) FILTER (WHERE code = 'K')
        )
    """,
    (52, 2): """
        WITH completions AS (
            SELECT entity_id, MAX(day) AS last_completion
            FROM detail WHERE code = 'C'
            GROUP BY entity_id
        )
        SELECT COUNT(*) FROM parent JOIN completions USING (entity_id)
        WHERE substr(last_completion, 1, 7) = substr(request_day, 1, 7)
    """,
    (52, 3): """
        WITH orders AS (
            SELECT p.entity_id, p.region, p.authorised,
                   COALESCE(SUM(d.qty), 0) AS minutes,
                   COALESCE(SUM(d.cents), 0) AS charges
            FROM parent AS p LEFT JOIN detail AS d USING (entity_id)
            GROUP BY p.entity_id, p.region, p.authorised
        ), ranked AS (
            SELECT MAX(charges - authorised, 0) AS overspend,
                   ROW_NUMBER() OVER (
                       PARTITION BY region ORDER BY minutes DESC, entity_id DESC
                   ) AS place
            FROM orders
        )
        SELECT COALESCE(SUM(overspend), 0) FROM ranked WHERE place <= 2
    """,
    (52, 4): """
        SELECT COUNT(*) FROM (
            SELECT substr(day, 1, 7) AS month FROM detail
            WHERE area = 'Spindle'
            GROUP BY month
            HAVING SUM(CASE WHEN substr(day, 9, 2) <= '05' THEN qty ELSE 0 END)
                 > SUM(CASE WHEN day >= date(day, 'start of month', '+1 month', '-5 days')
                            THEN qty ELSE 0 END)
        )
    """,
    (53, 0): """
        SELECT COUNT(*) FROM detail
        WHERE area = 'Dune' AND code = 'D' AND qty >= 3 AND qty < 40
    """,
    (53, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity_id FROM detail
            GROUP BY entity_id
            HAVING COUNT(*) FILTER (WHERE code = 'L') > 0
               AND COUNT(*) FILTER (WHERE code = 'L') < COUNT(*) FILTER (WHERE code = 'D')
               AND SUM(qty) FILTER (WHERE code = 'L') > SUM(qty) FILTER (WHERE code = 'D')
        )
    """,
    (53, 2): """
        SELECT COUNT(*) FROM (
            SELECT substr(day, 1, 7) AS month FROM detail
            WHERE area = 'Marsh'
            GROUP BY month
            HAVING SUM(CASE WHEN substr(day, 9, 2) <= '03' THEN qty ELSE 0 END)
                 > SUM(CASE WHEN day >= date(day, 'start of month', '+1 month', '-3 days')
                            THEN qty ELSE 0 END)
        )
    """,
    (53, 3): """
        WITH leaks AS (
            SELECT area, entity_id, SUM(qty) AS readings, SUM(cents) AS adjustment
            FROM detail WHERE code = 'W'
            GROUP BY area, entity_id
        ), ranked AS (
            SELECT adjustment, RANK() OVER (
                PARTITION BY area ORDER BY readings DESC
            ) AS place
            FROM leaks
        )
        SELECT COALESCE(SUM(adjustment), 0) FROM ranked WHERE place <= 2
    """,
    (53, 4): """
        WITH stations AS (
            SELECT MIN(day) FILTER (WHERE code = 'E') AS first_fault,
                   MAX(day) FILTER (WHERE code = 'V') AS last_pass
            FROM detail
            GROUP BY entity_id
        )
        SELECT COUNT(*) FROM stations
        WHERE julianday(last_pass) - julianday(first_fault) BETWEEN 1 AND 5
    """,
}


def _share_less(a: int, b: int, c: int, d: int) -> bool:
    # SQLite would promote overflowing integer products to floating point.
    return a * d < c * b


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Return one scalar using (details,) or, for 52, (parents, details)."""
    try:
        statement = _SQL[d, i]
    except KeyError:
        raise ValueError(f"Unknown numerical contrast ({d}, {i})") from None

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA temp_store = MEMORY")
        db.create_function("share_less", 4, _share_less)
        if d == 52:
            parents, details = visible
            db.execute("""
                CREATE TABLE parent (
                    entity_id INTEGER PRIMARY KEY, request_day TEXT,
                    authorised INTEGER, region TEXT
                )
            """)
            db.executemany("INSERT INTO parent VALUES (?, ?, ?, ?)", parents)
        else:
            (details,) = visible
        db.execute("""
            CREATE TABLE detail (
                id INTEGER PRIMARY KEY, entity_id INTEGER, day TEXT, code TEXT,
                qty INTEGER, cents INTEGER, note TEXT, area TEXT, flag INTEGER
            )
        """)
        db.executemany("INSERT INTO detail VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", details)
        return db.execute(statement).fetchone()[0]
