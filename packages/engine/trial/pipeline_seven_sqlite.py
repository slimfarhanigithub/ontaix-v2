"""SQLite reference answers for the fifteen questions of the three businesses.

Each call opens one in-memory SQLite database, loads the visible rows of one business into it and runs
one SQL statement that computes the answer to the requested question.
"""

import sqlite3

DETAILS_DDL = (
    "CREATE TABLE details ("
    "id INTEGER NOT NULL, entity_id INTEGER NOT NULL, day TEXT NOT NULL, code TEXT NOT NULL, "
    "quantity INTEGER NOT NULL, cents INTEGER NOT NULL, note TEXT, place TEXT NOT NULL, "
    "cond INTEGER NOT NULL)"
)
PARENTS_DDL = (
    "CREATE TABLE parents ("
    "id INTEGER NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL, region TEXT NOT NULL)"
)

SQL_51_0 = """
SELECT COUNT(DISTINCT entity_id)
FROM details
WHERE code = 'X'
  AND place = 'Flax'
  AND day BETWEEN '2026-03-01' AND '2026-05-31'
  AND quantity > 120
"""

SQL_51_1 = """
WITH houses(place) AS (VALUES ('Amber'), ('Madder'), ('Lichen'), ('Flax')),
changes AS (
    SELECT h.place,
           COALESCE((SELECT SUM(d.quantity) FROM details AS d
                     WHERE d.place = h.place AND d.code = 'T'
                       AND d.day BETWEEN '2026-01-01' AND '2026-12-31'), 0)
         - COALESCE((SELECT SUM(d.quantity) FROM details AS d
                     WHERE d.place = h.place AND d.code = 'T'
                       AND d.day BETWEEN '2025-01-01' AND '2025-12-31'), 0) AS change
    FROM houses AS h
)
SELECT MAX(change) FROM changes
"""

SQL_51_2 = """
WITH days AS (
    SELECT DISTINCT day
    FROM details
    WHERE place = 'Madder' AND day BETWEEN '2025-01-01' AND '2025-12-31'
),
gaps AS (
    SELECT CAST(ROUND(julianday(day) - julianday(LAG(day) OVER (ORDER BY day))) AS INTEGER) AS gap
    FROM days
)
SELECT COALESCE(MAX(gap), 0) FROM gaps
"""

SQL_51_3 = """
WITH chosen AS (
    SELECT entity_id
    FROM details
    WHERE code = 'S'
    GROUP BY entity_id
    ORDER BY SUM(quantity) DESC, entity_id ASC
    LIMIT 1
)
SELECT COALESCE(SUM(cents), 0)
FROM details
WHERE cond = 1 AND entity_id IN (SELECT entity_id FROM chosen)
"""

SQL_52_0 = """
SELECT COALESCE(MAX(quantity), 0)
FROM details
WHERE place = 'Piston'
  AND code = 'P'
  AND day BETWEEN '2026-07-01' AND '2026-12-31'
  AND cents <= 15000
"""

SQL_52_1 = """
WITH regions(region) AS (VALUES ('Iron Valley'), ('Basin'), ('Orchard'), ('Heath'))
SELECT COUNT(*)
FROM regions AS r
WHERE COALESCE((SELECT SUM(d.cents) FROM details AS d JOIN parents AS p ON p.id = d.entity_id
                WHERE d.code = 'C' AND p.region = r.region), 0)
    > COALESCE((SELECT SUM(p.cents) FROM parents AS p WHERE p.region = r.region), 0)
"""

SQL_52_2 = """
SELECT COALESCE(MAX(CAST(ROUND(julianday(d.day) - julianday(p.day)) AS INTEGER)), 0)
FROM details AS d
JOIN parents AS p ON p.id = d.entity_id
WHERE d.code = 'C' AND p.region = 'Heath'
"""

SQL_52_3 = """
WITH regions(region) AS (VALUES ('Iron Valley'), ('Basin'), ('Orchard'), ('Heath')),
chosen AS (
    SELECT r.region
    FROM regions AS r
    ORDER BY COALESCE((SELECT SUM(p.cents) FROM parents AS p
                       WHERE p.region = r.region
                         AND p.day BETWEEN '2026-01-01' AND '2026-12-31'), 0) DESC,
             r.region ASC
    LIMIT 1
),
operations AS (
    SELECT d.code, d.quantity
    FROM details AS d
    JOIN parents AS p ON p.id = d.entity_id
    WHERE p.region = (SELECT region FROM chosen)
),
totals AS (
    SELECT COUNT(*) AS n, COALESCE(SUM(quantity), 0) AS s FROM operations
)
SELECT COUNT(*)
FROM operations, totals
WHERE operations.code IN ('Q', 'P')
  AND operations.quantity * totals.n > totals.s
"""

SQL_53_0 = """
SELECT COUNT(DISTINCT entity_id)
FROM details
WHERE place = 'Estuary' AND code = 'V' AND cents <= -2500
"""

SQL_53_1 = """
SELECT COALESCE((SELECT SUM(cents) FROM details WHERE code = 'E' AND place = 'Marsh'), 0)
     - COALESCE((SELECT SUM(cents) FROM details WHERE code = 'E' AND place = 'Dune'), 0)
"""

SQL_53_2 = """
SELECT COUNT(DISTINCT day)
FROM details
WHERE place = 'Prairie'
  AND code = 'D'
  AND day BETWEEN '2025-10-01' AND '2025-12-31'
  AND strftime('%w', day) IN ('1', '2', '3', '4', '5')
"""

SQL_53_3 = """
WITH chosen AS (
    SELECT entity_id
    FROM details
    WHERE cond = 1
    GROUP BY entity_id
    ORDER BY COUNT(*) DESC, entity_id ASC
    LIMIT 1
)
SELECT COALESCE(SUM(quantity), 0)
FROM details
WHERE cond = 0 AND entity_id IN (SELECT entity_id FROM chosen)
"""

STATEMENTS: dict[tuple[int, int], str] = {
    (51, 0): SQL_51_0,
    (51, 1): SQL_51_1,
    (51, 2): SQL_51_2,
    (51, 3): SQL_51_3,
    (52, 0): SQL_52_0,
    (52, 1): SQL_52_1,
    (52, 2): SQL_52_2,
    (52, 3): SQL_52_3,
    (53, 0): SQL_53_0,
    (53, 1): SQL_53_1,
    (53, 2): SQL_53_2,
    (53, 3): SQL_53_3,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the whole-number answer to one question on the visible rows of its business."""
    if type(domain) is not int or type(index) is not int or (domain, index) not in STATEMENTS:
        raise ValueError(f"unknown question: domain {domain!r}, index {index!r}")
    if domain == 52:
        parents, details = visible
    else:
        (details,) = visible
        parents = []
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(DETAILS_DDL)
        connection.execute(PARENTS_DDL)
        connection.executemany(
            "INSERT INTO details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:8], 1 if row[8] else 0) for row in details],
        )
        connection.executemany("INSERT INTO parents VALUES (?, ?, ?, ?)", [tuple(row) for row in parents])
        value = connection.execute(STATEMENTS[(domain, index)]).fetchone()[0]
    finally:
        connection.close()
    if type(value) is not int:
        raise ValueError(f"non-integer result {value!r} for domain {domain}, index {index}")
    return value
