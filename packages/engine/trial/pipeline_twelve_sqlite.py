"""SQLite reference answers to the twelve numeric questions of the eighth multistage study.

Each call loads the visible rows into one in-memory database and runs one SQL statement.
All arithmetic is integer arithmetic.
"""

import sqlite3

_DETAIL_TABLE = (
    "CREATE TABLE details (id INTEGER, entity_id INTEGER, day TEXT, code TEXT, quantity INTEGER,"
    " cents INTEGER, note TEXT, place TEXT, cond INTEGER)"
)
_PARENT_TABLE = "CREATE TABLE parents (member_id INTEGER, join_day TEXT, fee INTEGER, ward TEXT)"


def _day_number(column: str) -> str:
    """Return an SQL integer expression counting days from a fixed origin for an ISO date column."""
    year = f"CAST(substr({column}, 1, 4) AS INTEGER)"
    month = f"CAST(substr({column}, 6, 2) AS INTEGER)"
    day = f"CAST(substr({column}, 9, 2) AS INTEGER)"
    shifted_year = f"({year} - ({month} <= 2))"
    shifted_month = f"(({month} + 9) % 12)"
    return (
        f"({shifted_year} * 365 + {shifted_year} / 4 - {shifted_year} / 100 + {shifted_year} / 400"
        f" + (153 * {shifted_month} + 2) / 5 + {day} - 1)"
    )


_SQL: dict[tuple[int, int], str] = {
    (66, 0): """
        SELECT CASE WHEN COUNT(*) < 3 THEN 0 ELSE SUM(cents) - MAX(cents) - MIN(cents) END
        FROM details
        WHERE place = 'Barrow' AND code = 'P' AND cond = 0 AND day >= '2025-01-01'
    """,
    (66, 1): """
        SELECT COALESCE(SUM(diff), 0)
        FROM (
            SELECT SUM(CASE code WHEN 'P' THEN quantity WHEN 'F' THEN -quantity ELSE 0 END) AS diff
            FROM details
            WHERE place IN ('Hopfield', 'Maltby', 'Barrow', 'Kilnsey')
            GROUP BY place
        )
        WHERE diff > 0
    """,
    (66, 2): """
        SELECT COUNT(DISTINCT day)
        FROM details
        WHERE day >= '2025-01-01' AND day <= '2025-12-31'
          AND place IN ('Hopfield', 'Maltby', 'Barrow')
          AND day NOT IN (SELECT day FROM details WHERE place = 'Kilnsey')
    """,
    (66, 3): """
        WITH daily AS (
            SELECT day, SUM(quantity) AS litres FROM details WHERE place = 'Hopfield' GROUP BY day
        ),
        total AS (SELECT SUM(litres) AS t FROM daily),
        running AS (
            SELECT day, SUM(litres) OVER (ORDER BY day ROWS UNBOUNDED PRECEDING) AS c FROM daily
        ),
        threshold AS (
            SELECT MIN(running.day) AS d FROM running, total WHERE total.t > 0 AND 2 * running.c >= total.t
        )
        SELECT COUNT(details.id)
        FROM details, threshold
        WHERE details.place IN ('Maltby', 'Barrow', 'Kilnsey') AND details.day < threshold.d
    """,
    (67, 0): """
        SELECT COUNT(DISTINCT cents)
        FROM details
        WHERE code IN ('F', 'A') AND place = 'Crag' AND quantity >= 2 AND quantity <= 6
    """,
    (67, 1): """
        WITH wards(name) AS (VALUES ('Elmfield'), ('Fernside'), ('Glenrock'), ('Holloway'))
        SELECT SUM(ABS(
            COALESCE((
                SELECT SUM(details.cents)
                FROM details JOIN parents ON parents.member_id = details.entity_id
                WHERE parents.ward = wards.name AND details.code <> 'A'
            ), 0)
            - COALESCE((SELECT SUM(parents.fee) FROM parents WHERE parents.ward = wards.name), 0)
        ))
        FROM wards
    """,
    (67, 2): """
        WITH parts AS (
            SELECT
                CAST(substr(parents.join_day, 1, 4) AS INTEGER) * 12
                    + CAST(substr(parents.join_day, 6, 2) AS INTEGER) AS join_month,
                CAST(substr(parents.join_day, 9, 2) AS INTEGER) AS join_dom,
                CAST(substr(details.day, 1, 4) AS INTEGER) * 12
                    + CAST(substr(details.day, 6, 2) AS INTEGER) AS climb_month,
                CAST(substr(details.day, 9, 2) AS INTEGER) AS climb_dom,
                CAST(strftime('%d', details.day, 'start of month', '+1 month', '-1 day') AS INTEGER)
                    AS climb_last_dom
            FROM details JOIN parents ON parents.member_id = details.entity_id
            WHERE details.code IN ('B', 'L') AND details.day >= parents.join_day
        )
        SELECT COALESCE(SUM(
            climb_month - join_month
            - CASE WHEN MIN(join_dom, climb_last_dom) > climb_dom THEN 1 ELSE 0 END
        ), 0)
        FROM parts
    """,
    (67, 3): """
        WITH ordered AS (
            SELECT
                details.entity_id AS member_id,
                parents.fee AS fee,
                SUM(details.cents) OVER w AS running,
                ROW_NUMBER() OVER w AS position,
                COUNT(*) OVER (PARTITION BY details.entity_id) AS sessions
            FROM details JOIN parents ON parents.member_id = details.entity_id
            WHERE parents.fee > 0
            WINDOW w AS (
                PARTITION BY details.entity_id ORDER BY details.day, details.id ROWS UNBOUNDED PRECEDING
            )
        ),
        break_even AS (
            SELECT member_id, MIN(position) AS k, MAX(sessions) AS n
            FROM ordered
            WHERE running >= fee
            GROUP BY member_id
        )
        SELECT COALESCE(SUM(n - k), 0) FROM break_even
    """,
    (68, 0): """
        WITH agg AS (
            SELECT COUNT(*) AS c, COALESCE(SUM(cents), 0) AS s
            FROM details
            WHERE code = 'S' AND place = 'Saltgate' AND quantity >= 2 AND quantity <= 8
        )
        SELECT CASE
            WHEN c = 0 THEN 0
            WHEN s >= 0 THEN s / c + (2 * (s % c) >= c)
            ELSE -((-s) / c + (2 * ((-s) % c) >= c))
        END
        FROM agg
    """,
    (68, 1): """
        WITH zones(name) AS (VALUES ('Highmoor'), ('Lowfell'), ('Ridgeway'), ('Saltgate'), ('Wolds'))
        SELECT MAX(ABS(COALESCE((
            SELECT SUM(CASE code WHEN 'S' THEN quantity WHEN 'W' THEN -quantity ELSE 0 END)
            FROM details
            WHERE details.place = zones.name
        ), 0)))
        FROM zones
    """,
    (68, 2): f"""
        WITH days AS (
            SELECT DISTINCT day FROM details WHERE place = 'Highmoor' AND code = 'S'
        ),
        numbered AS (SELECT {_day_number("day")} AS n FROM days)
        SELECT COALESCE(MAX(n) - MIN(n) + 1 - COUNT(*), 0) FROM numbered
    """,
    (68, 3): """
        WITH steps AS (
            SELECT quantity - LAG(quantity) OVER (PARTITION BY entity_id ORDER BY day, id) AS d
            FROM details
            WHERE code = 'S'
        )
        SELECT COALESCE(SUM(d), 0) FROM steps WHERE d > 0
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the integer answer to question `index` of business `domain` on the visible rows."""
    sql = _SQL.get((domain, index))
    if sql is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(_DETAIL_TABLE)
        if domain == 67:
            parents, details = visible
            connection.execute(_PARENT_TABLE)
            connection.executemany("INSERT INTO parents VALUES (?, ?, ?, ?)", parents)
        else:
            (details,) = visible
        connection.executemany(
            "INSERT INTO details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:8], int(row[8])) for row in details],
        )
        value = connection.execute(sql).fetchone()[0]
    finally:
        connection.close()
    if value is None:
        return 0
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"non-integer result for domain {domain}, index {index}: {value!r}")
    return int(value)
