"""Independent SQLite answers over the caller's visible rows, with ISO dates."""

import sqlite3
from contextlib import closing

_SQL = {
    # SQLite divides integer operands toward zero. For positive metres,
    # quotients 2, 3 and 4 cover exactly [2, 5), even for large integers.
    (51, 0): """
        SELECT SUM(qty)
        FROM details
        WHERE code = 'S' AND area IN ('Flax', 'Madder')
          AND qty > 0 AND cents / qty BETWEEN 2 AND 4
    """,
    (51, 1): """
        SELECT COUNT(*) FROM (
            SELECT area FROM details
            WHERE qty > 0
            GROUP BY area
            HAVING share_gt(SUM(qty * flag), SUM(qty), SUM(flag), COUNT(*))
        )
    """,
    (51, 2): """
        WITH first_steps AS (
            SELECT entity,
                   MIN(day) FILTER (WHERE code = 'T') AS tinted,
                   MIN(day) FILTER (WHERE code = 'X') AS fixed
            FROM details
            GROUP BY entity
        )
        SELECT COUNT(*) FROM first_steps
        WHERE julianday(fixed) - julianday(tinted) BETWEEN 1 AND 3
    """,
    (51, 3): """
        WITH days AS (
            SELECT area, day, SUM(cents) AS cost,
                   SUM(qty) FILTER (WHERE code = 'T') AS metres
            FROM details
            GROUP BY area, day
            HAVING COUNT(*) FILTER (WHERE code = 'T') > 0
        ), ranked AS (
            SELECT cost, DENSE_RANK() OVER (
                PARTITION BY area ORDER BY metres DESC
            ) AS level
            FROM days
        )
        SELECT SUM(cost) FROM ranked WHERE level <= 2
    """,
    (52, 0): """
        SELECT SUM(cents)
        FROM details
        WHERE flag = 1 AND area IN ('Spindle', 'Pulley')
          AND qty >= 30 AND qty < 120
    """,
    (52, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity FROM details
            GROUP BY entity
            HAVING SUM(qty) FILTER (WHERE code IN ('P', 'K'))
                 > SUM(qty) FILTER (WHERE code = 'C')
        )
    """,
    (52, 2): """
        WITH completions AS (
            SELECT entity, MIN(day) AS first_day
            FROM details WHERE code = 'C'
            GROUP BY entity
        )
        SELECT COUNT(*) FROM parents JOIN completions USING (entity)
        WHERE date(first_day, 'start of month')
            = date(request_day, 'start of month', '+1 month')
    """,
    (52, 3): """
        WITH totals AS (
            SELECT entity, SUM(qty) AS minutes, SUM(cents) AS charges
            FROM details
            GROUP BY entity
        ), ranked AS (
            SELECT MAX(COALESCE(charges, 0) - authorised, 0) AS overspend,
                   ROW_NUMBER() OVER (
                       PARTITION BY region ORDER BY COALESCE(minutes, 0) DESC, entity
                   ) AS place
            FROM parents LEFT JOIN totals USING (entity)
        )
        SELECT SUM(overspend) FROM ranked WHERE place <= 3
    """,
    (53, 0): """
        SELECT COUNT(*) FROM details
        WHERE code = 'V' AND area = 'Ridge' AND cents >= 100 AND cents < 500
    """,
    (53, 1): """
        SELECT COUNT(*) FROM (
            SELECT entity FROM details
            GROUP BY entity
            HAVING SUM(qty) FILTER (WHERE code = 'W') > SUM(qty) FILTER (WHERE code = 'E')
               AND COUNT(*) FILTER (WHERE code = 'W') < COUNT(*) FILTER (WHERE code = 'E')
        )
    """,
    (53, 2): """
        WITH prairie AS (
            SELECT day, qty, date(day, 'start of month') AS month
            FROM details WHERE area = 'Prairie'
        )
        SELECT COUNT(*) FROM (
            SELECT month FROM prairie
            GROUP BY month
            HAVING SUM(CASE WHEN day >= date(month, '+1 month', '-7 days') THEN qty ELSE 0 END)
                 > SUM(CASE WHEN day < date(month, '+7 days') THEN qty ELSE 0 END)
        )
    """,
    (53, 3): """
        WITH failures AS (
            SELECT area, entity, SUM(qty) AS readings, SUM(cents) AS adjustment
            FROM details
            WHERE code <> 'V'
            GROUP BY area, entity
        ), ranked AS (
            SELECT adjustment, RANK() OVER (
                PARTITION BY area ORDER BY readings DESC
            ) AS place
            FROM failures
        )
        SELECT SUM(adjustment) FROM ranked WHERE place <= 3
    """,
}


def _share_gt(part: int, total: int, count: int, size: int) -> bool:
    # SQLite can silently promote overflowing cross-products to floating point.
    return part * size > count * total


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Run one fixed query, binding input values only as row parameters."""
    try:
        sql = _SQL[d, i]
    except KeyError:
        raise ValueError(f"Unknown numerical question {d}/{i}") from None

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA temp_store = MEMORY")
        db.create_function("share_gt", 4, _share_gt, deterministic=True)
        if d == 52:
            parents, details = visible
            db.execute("""
                CREATE TABLE parents (
                    entity INTEGER PRIMARY KEY, request_day TEXT,
                    authorised INTEGER, region TEXT
                )
            """)
            db.executemany("INSERT INTO parents VALUES (?, ?, ?, ?)", parents)
        else:
            (details,) = visible

        db.execute("""
            CREATE TABLE details (
                id INTEGER PRIMARY KEY, entity INTEGER, day TEXT, code TEXT,
                qty INTEGER, cents INTEGER, note TEXT, area TEXT, flag INTEGER
            )
        """)
        db.executemany("INSERT INTO details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", details)
        (value,) = db.execute(sql).fetchone()
        return 0 if value is None else value
