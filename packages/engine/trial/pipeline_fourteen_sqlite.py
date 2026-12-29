"""SQLite reference answers of the fifteen questions of the tenth multistage study.

Each call opens one in-memory database, loads the visible rows of one business and runs one SQL
statement for the question asked.
"""

import sqlite3

DETAIL_TABLE = (
    "CREATE TABLE t (id INTEGER, entity_id INTEGER, day TEXT, code TEXT, qty INTEGER,"
    " cents INTEGER, note TEXT, place TEXT, cond INTEGER)"
)
PARENT_TABLE = "CREATE TABLE p (pledge_id INTEGER, pledge_day TEXT, cents INTEGER, town TEXT)"

QUERIES: dict[tuple[int, int], str] = {
    (72, 0): """
        SELECT COALESCE(SUM(qty), 0) FROM t
        WHERE code IN ('F', 'R') AND place IN ('Garnet', 'Jasper')
          AND cond = 0 AND note IS NOT NULL AND length(note) <= 15
    """,
    (72, 1): """
        WITH r AS (
            SELECT place, SUM(code = 'F') AS f, SUM(code IN ('S', 'F')) AS d FROM t GROUP BY place
        ),
        b AS (SELECT f, d FROM r WHERE place = 'Beryl' AND d > 0)
        SELECT COUNT(*) FROM r CROSS JOIN b
        WHERE r.place IN ('Cobalt', 'Garnet', 'Jasper') AND r.d > 0 AND r.f * b.d > b.f * r.d
    """,
    (72, 2): """
        SELECT COUNT(*) FROM t AS a
        WHERE a.place IN ('Beryl', 'Cobalt', 'Garnet', 'Jasper') AND substr(a.day, 1, 4) = '2025'
          AND EXISTS (
              SELECT 1 FROM t AS b
              WHERE b.place IN ('Beryl', 'Cobalt', 'Garnet', 'Jasper') AND substr(b.day, 1, 4) = '2024'
                AND substr(b.day, 6, 5) = substr(a.day, 6, 5)
          )
    """,
    (72, 3): """
        WITH c AS (SELECT entity_id, COUNT(DISTINCT code) AS n FROM t GROUP BY entity_id)
        SELECT COALESCE(SUM(cents), 0) FROM t
        WHERE entity_id IN (SELECT entity_id FROM c WHERE n = (SELECT MAX(n) FROM c))
    """,
    (73, 0): """
        SELECT COALESCE(SUM(abs(cents) % 100), 0) FROM t
        WHERE code IN ('C', 'D') AND place IN ('Grange', 'Pavilion', 'Lyceum') AND qty >= 2
          AND day BETWEEN '2020-01-01' AND '2025-12-31'
    """,
    (73, 1): """
        WITH towns(town) AS (VALUES ('Abbotsford'), ('Bramley'), ('Chesham'), ('Dorrington')),
        halls(hall) AS (VALUES ('Grange'), ('Pavilion'), ('Lyceum')),
        s AS (
            SELECT p.town AS town, t.place AS hall, SUM(t.qty) AS tins
            FROM t JOIN p ON p.pledge_id = t.entity_id
            WHERE t.code = 'D'
            GROUP BY p.town, t.place
        ),
        g AS (
            SELECT towns.town AS town, halls.hall AS hall, COALESCE(s.tins, 0) AS tins
            FROM towns CROSS JOIN halls
            LEFT JOIN s ON s.town = towns.town AND s.hall = halls.hall
        ),
        o AS (
            SELECT town,
                   SUM(tins) OVER (
                       PARTITION BY town ORDER BY tins DESC, hall
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                   ) AS cum,
                   ROW_NUMBER() OVER (PARTITION BY town ORDER BY tins DESC, hall) AS k,
                   SUM(tins) OVER (PARTITION BY town) AS total
            FROM g
        ),
        m AS (SELECT town, MIN(k) AS k FROM o WHERE total > 0 AND 2 * cum >= total GROUP BY town)
        SELECT COALESCE(SUM(k), 0) FROM m
    """,
    # Days are numbered from Monday 29 December 1969 as day 0; a = number + 1 is the count of days
    # from day 0 up to and including the day, and (a / 7) * 5 + min(a % 7, 5) counts its weekdays.
    (73, 2): """
        WITH x AS (
            SELECT CAST(julianday(p.pledge_day) - julianday('1969-12-29') AS INTEGER) + 1 AS a,
                   CAST(julianday(t.day) - julianday('1969-12-29') AS INTEGER) + 1 AS b
            FROM t JOIN p ON p.pledge_id = t.entity_id
            WHERE t.code = 'D' AND t.place = 'Lyceum' AND substr(t.day, 1, 4) = '2025'
        )
        SELECT COALESCE(SUM(
            CASE WHEN b > a
                 THEN (b / 7) * 5 + min(b % 7, 5) - (a / 7) * 5 - min(a % 7, 5)
                 ELSE 0 END
        ), 0) FROM x
    """,
    (73, 3): """
        WITH h AS (SELECT entity_id AS pledge_id, COUNT(DISTINCT place) AS n FROM t GROUP BY entity_id)
        SELECT COALESCE(SUM(CASE WHEN h.n = 1 THEN p.cents ELSE -p.cents END), 0)
        FROM h JOIN p ON p.pledge_id = h.pledge_id
    """,
    (74, 0): """
        WITH n AS (
            SELECT entity_id, substr(day, 1, 4) AS year, COUNT(*) AS visits FROM t
            GROUP BY entity_id, substr(day, 1, 4)
        )
        SELECT COALESCE(SUM(t.cents), 0) FROM t
        JOIN n ON n.entity_id = t.entity_id AND n.year = substr(t.day, 1, 4)
        WHERE t.code IN ('W', 'P') AND n.visits <= 2
    """,
    (74, 1): """
        WITH z AS (
            SELECT place, COUNT(DISTINCT entity_id) AS a,
                   COUNT(DISTINCT CASE WHEN code = 'P' THEN entity_id END) AS b
            FROM t WHERE day BETWEEN '2023-01-01' AND '2024-12-31' GROUP BY place
        )
        SELECT COUNT(*) FROM z
        WHERE place IN ('Arden', 'Belmont', 'Cranford', 'Dalton', 'Eskdale') AND a > 0 AND 4 * b >= a
    """,
    (74, 2): """
        WITH m AS (
            SELECT place, MAX(day) AS last_day FROM t
            WHERE code = 'P' AND substr(day, 1, 4) = '2025' GROUP BY place
        )
        SELECT COALESCE(CAST(julianday(MAX(last_day)) - julianday(MIN(last_day)) AS INTEGER), 0)
        FROM m
    """,
    (74, 3): """
        WITH n AS (
            SELECT COUNT(*) AS n FROM t
            WHERE place = 'Dalton' AND cond = 1 AND substr(day, 1, 4) = '2023'
        ),
        r AS (
            SELECT cents, ROW_NUMBER() OVER (ORDER BY day, id) AS k FROM t
            WHERE place = 'Dalton' AND code = 'P' AND substr(day, 1, 4) = '2024'
        )
        SELECT COALESCE(SUM(r.cents), 0) FROM r CROSS JOIN n WHERE r.k <= n.n
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the visible rows."""
    query = QUERIES.get((domain, index))
    if query is None:
        raise ValueError(f"unknown question: domain {domain!r}, index {index!r}")
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(DETAIL_TABLE)
        if domain == 73:
            parents, details = visible
            connection.execute(PARENT_TABLE)
            connection.executemany("INSERT INTO p VALUES (?, ?, ?, ?)", [tuple(row) for row in parents])
        else:
            (details,) = visible
        connection.executemany(
            "INSERT INTO t VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:8], int(bool(row[8]))) for row in details],
        )
        value = connection.execute(query).fetchone()[0]
    finally:
        connection.close()
    return int(value)
