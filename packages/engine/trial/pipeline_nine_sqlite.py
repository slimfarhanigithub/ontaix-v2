"""SQLite reference answers of the fifth multistage study.

Each call loads the visible rows into one in-memory database and answers one question with one SQL
statement. Detail rows go to table `d`, the jobs of business 58 to table `p`. All arithmetic is on
integers.
"""

import sqlite3
from contextlib import closing

_DETAIL_TABLE = (
    "CREATE TABLE d (id INTEGER, entity_id INTEGER, day TEXT, code TEXT, quantity INTEGER, "
    "cents INTEGER, note TEXT, place TEXT, cond INTEGER)"
)
_PARENT_TABLE = "CREATE TABLE p (job_id INTEGER, job_day TEXT, quote_cents INTEGER, area TEXT)"

_QUERIES: dict[tuple[int, int], str] = {
    (57, 0): """
        SELECT COALESCE(SUM(cents - 4000), 0) FROM d
        WHERE code = 'W' AND place IN ('Alder', 'Briar') AND cents > 4000
    """,
    (57, 1): """
        SELECT COUNT(*) FROM (
            SELECT MAX(cents) AS m, SUM(cents) AS s FROM d GROUP BY entity_id
        ) WHERE m > s - m
    """,
    (57, 2): """
        SELECT COUNT(*) FROM (
            SELECT DISTINCT entity_id, substr(day, 1, 7) FROM d
            WHERE code IN ('W', 'P') AND CAST(substr(day, 9, 2) AS INTEGER) BETWEEN 1 AND 15
        )
    """,
    (57, 3): """
        WITH f AS (SELECT entity_id, MIN(day) AS first_day FROM d WHERE code = 'D' GROUP BY entity_id)
        SELECT COUNT(*) FROM d JOIN f ON f.entity_id = d.entity_id
        WHERE d.code = 'R' AND d.day > f.first_day
    """,
    (58, 0): """
        WITH t AS (
            SELECT SUM(cents) AS s, SUM(quantity) AS b FROM d
            WHERE place = 'Quarry' AND code = 'U' AND quantity BETWEEN 1 AND 40
        )
        SELECT CASE
            WHEN b IS NULL THEN 0
            WHEN s < 0 AND s % b != 0 THEN s / b - 1
            ELSE s / b
        END FROM t
    """,
    (58, 1): """
        WITH r(area) AS (VALUES ('Eastgate'), ('Millbrook'), ('Southfield'), ('Westcliff')),
        a AS (
            SELECT r.area, COALESCE((SELECT SUM(quote_cents) FROM p WHERE p.area = r.area), 0) AS q,
                COALESCE((SELECT SUM(d.quantity) FROM d JOIN p ON p.job_id = d.entity_id
                          WHERE p.area = r.area), 0) AS b
            FROM r
        ),
        k AS (
            SELECT area, ROW_NUMBER() OVER (ORDER BY q DESC, area ASC) AS rq,
                ROW_NUMBER() OVER (ORDER BY b DESC, area ASC) AS rb
            FROM a
        )
        SELECT COUNT(*) FROM k WHERE rq = rb
    """,
    (58, 2): """
        WITH RECURSIVE u AS (
            SELECT CAST(substr(day, 1, 4) AS INTEGER) * 12 + CAST(substr(day, 6, 2) AS INTEGER) - 1 AS mi,
                quantity AS q
            FROM d WHERE code = 'U'
        ),
        s AS (SELECT mi, SUM(q) AS t FROM u GROUP BY mi),
        r(mi) AS (
            SELECT MIN(mi) FROM u
            UNION ALL
            SELECT mi + 1 FROM r WHERE mi < (SELECT MAX(mi) FROM u)
        ),
        m AS (SELECT r.mi, COALESCE(s.t, 0) AS t FROM r LEFT JOIN s ON s.mi = r.mi WHERE r.mi IS NOT NULL)
        SELECT COUNT(*) FROM m AS cur JOIN m AS prev ON prev.mi = cur.mi - 1 WHERE cur.t > prev.t
    """,
    (58, 3): """
        WITH top AS (SELECT job_id FROM p ORDER BY quote_cents DESC, job_id ASC LIMIT 10)
        SELECT COALESCE(SUM(quantity), 0) FROM d
        WHERE entity_id IN (SELECT job_id FROM top) AND cond = 0
    """,
    (59, 0): """
        SELECT COUNT(*) FROM (
            SELECT SUM(cents) AS s FROM d WHERE code = 'W' GROUP BY entity_id
        ) WHERE s BETWEEN 5000 AND 20000
    """,
    (59, 1): """
        WITH a(place) AS (VALUES ('Linnet'), ('Wren'), ('Plover'), ('Siskin'), ('Finch')),
        c AS (
            SELECT a.place,
                (SELECT COUNT(DISTINCT entity_id) FROM d WHERE d.code = 'F' AND d.place = a.place) AS n
            FROM a
        ),
        o AS (SELECT n, ROW_NUMBER() OVER (ORDER BY n DESC) AS rn FROM c)
        SELECT MAX(CASE WHEN rn = 1 THEN n END) - MAX(CASE WHEN rn = 2 THEN n END) FROM o
    """,
    (59, 2): """
        SELECT COUNT(*) FROM (
            SELECT substr(day, 1, 7) FROM d
            WHERE place IN ('Linnet', 'Wren', 'Plover', 'Siskin', 'Finch')
            GROUP BY substr(day, 1, 7)
            HAVING COUNT(DISTINCT place) = 5
        )
    """,
    (59, 3): """
        WITH g AS (SELECT entity_id FROM d GROUP BY entity_id HAVING COUNT(DISTINCT place) >= 2)
        SELECT COALESCE(SUM(cents), 0) FROM d
        WHERE entity_id IN (SELECT entity_id FROM g) AND cond = 1
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the whole-number answer of one question on the visible rows of one population."""
    query = _QUERIES.get((domain, index))
    if query is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    if domain == 58:
        parents, details = visible
    else:
        (details,) = visible
        parents = []
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute(_DETAIL_TABLE)
        connection.execute(_PARENT_TABLE)
        connection.executemany(
            "INSERT INTO d VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:8], 1 if row[8] else 0) for row in details],
        )
        connection.executemany("INSERT INTO p VALUES (?, ?, ?, ?)", [tuple(row) for row in parents])
        value = connection.execute(query).fetchone()[0]
    return int(value)
