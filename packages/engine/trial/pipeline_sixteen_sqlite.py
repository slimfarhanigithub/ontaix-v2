"""SQLite reference answers of the twelve numeric questions of the twelfth multistage study.

Each call opens one in-memory database, loads the visible rows of one business into it and runs
one SQL statement for the question asked. The result is a Python int.
"""

import sqlite3

DETAIL_COLUMNS = (
    "id INTEGER, entity INTEGER, day TEXT, code TEXT, qty INTEGER, cents INTEGER, "
    "note TEXT, place TEXT, cond INTEGER"
)
PARENT_COLUMNS = "id INTEGER, day TEXT, cents INTEGER, place TEXT"

SQL_78_0 = """
SELECT COALESCE(SUM(d.cents), 0)
FROM details AS d
JOIN (SELECT entity, MAX(qty) AS top FROM details GROUP BY entity) AS m ON m.entity = d.entity
WHERE d.qty >= m.top - 3
"""

SQL_78_1 = """
SELECT COUNT(*)
FROM (
    SELECT qty,
           MAX(qty) OVER (
               PARTITION BY place ORDER BY day, id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) AS best
    FROM details
    WHERE place IN ('Tanner', 'Weaver', 'Cooper', 'Fletcher')
)
WHERE best IS NULL OR qty > best
"""

SQL_78_2 = """
WITH last_days AS (
    SELECT place, MAX(day) AS day
    FROM details
    WHERE place IN ('Tanner', 'Weaver', 'Cooper', 'Fletcher')
    GROUP BY place, substr(day, 1, 7)
)
SELECT COALESCE(SUM(d.qty), 0)
FROM details AS d
JOIN last_days AS l ON l.place = d.place AND l.day = d.day
"""

SQL_78_3 = """
WITH totals AS (
    SELECT place, entity, SUM(qty) AS total
    FROM details
    WHERE place IN ('Tanner', 'Weaver', 'Cooper', 'Fletcher')
    GROUP BY place, entity
),
ranked AS (
    SELECT place, entity, ROW_NUMBER() OVER (PARTITION BY place ORDER BY total DESC, entity ASC) AS pos
    FROM totals
),
leaders AS (SELECT place, entity FROM ranked WHERE pos = 1)
SELECT COALESCE(SUM(d.cents), 0)
FROM details AS d
WHERE d.entity IN (SELECT entity FROM leaders)
  AND NOT EXISTS (SELECT 1 FROM leaders AS l WHERE l.place = d.place AND l.entity = d.entity)
"""

SQL_79_0 = """
SELECT COALESCE(SUM(cents), 0)
FROM details
WHERE code IN ('P', 'S', 'G', 'B')
  AND day BETWEEN '2021-03-01' AND '2025-10-31'
  AND qty % 5 = 0
"""

SQL_79_1 = """
WITH valleys(valley) AS (VALUES ('Allendale'), ('Bowmont'), ('Coquet'), ('Derwent')),
sums AS (
    SELECT v.valley,
           COALESCE(SUM(CASE WHEN s.place = 'Sheepwash' THEN s.qty END), 0) AS wash,
           COALESCE(SUM(CASE WHEN s.place = 'Lowfold' THEN s.qty END), 0) AS fold
    FROM valleys AS v
    LEFT JOIN parents AS p ON p.place = v.valley
    LEFT JOIN details AS s ON s.entity = p.id AND s.code IN ('S', 'G')
    GROUP BY v.valley
)
SELECT COALESCE(SUM(ABS(wash - fold)), 0) FROM sums
"""

SQL_79_2 = """
WITH spans AS (
    SELECT p.id,
           MIN(p.day, COALESCE(MIN(s.day), p.day)) AS start_day,
           MAX(p.day, COALESCE(MAX(s.day), p.day)) AS end_day
    FROM parents AS p
    LEFT JOIN details AS s ON s.entity = p.id
    GROUP BY p.id, p.day
)
SELECT COALESCE(MAX(n), 0)
FROM (
    SELECT a.id, COUNT(b.id) AS n
    FROM spans AS a
    JOIN spans AS b ON b.start_day <= a.start_day AND a.start_day <= b.end_day
    GROUP BY a.id
)
"""

SQL_79_3 = """
WITH g AS (
    SELECT MAX(p.cents) AS top
    FROM parents AS p
    WHERE EXISTS (SELECT 1 FROM details AS s WHERE s.entity = p.id AND s.cond = 1)
)
SELECT COALESCE(SUM(s.cents), 0)
FROM details AS s
JOIN parents AS p ON p.id = s.entity
JOIN g ON 2 * p.cents >= g.top
WHERE s.code IN ('S', 'B')
"""

SQL_80_0 = """
SELECT COALESCE(SUM(cents), 0)
FROM (
    SELECT cents
    FROM details
    WHERE code IN ('O', 'L') AND day BETWEEN '2020-07-01' AND '2025-06-30'
    ORDER BY cents DESC
    LIMIT 12
)
"""

SQL_80_1 = """
WITH branches(branch) AS (
    VALUES ('Northgate'), ('Southgate'), ('Eastgate'), ('Westgate'), ('Riverside')
),
sums AS (
    SELECT b.branch,
           COALESCE(SUM(CASE WHEN d.code = 'I' THEN d.qty END), 0) AS issued,
           COALESCE(SUM(CASE WHEN d.code = 'R' THEN d.qty END), 0) AS returned
    FROM branches AS b
    LEFT JOIN details AS d ON d.place = b.branch
    GROUP BY b.branch
),
ranks AS (
    SELECT ROW_NUMBER() OVER (ORDER BY issued DESC, branch ASC) AS rank_issued,
           ROW_NUMBER() OVER (ORDER BY returned DESC, branch ASC) AS rank_returned
    FROM sums
)
SELECT COALESCE(SUM(ABS(rank_issued - rank_returned)), 0) FROM ranks
"""

SQL_80_2 = """
WITH RECURSIVE winters(year) AS (
    SELECT 2019
    UNION ALL
    SELECT year + 1 FROM winters WHERE year < 2027
),
loans AS (
    SELECT CAST(substr(day, 1, 4) AS INTEGER) + (substr(day, 6, 2) = '12') AS year, qty
    FROM details
    WHERE code IN ('I', 'N') AND substr(day, 6, 2) IN ('12', '01', '02')
),
sums AS (
    SELECT w.year, COALESCE(SUM(l.qty), 0) AS total
    FROM winters AS w
    LEFT JOIN loans AS l ON l.year = w.year
    GROUP BY w.year
)
SELECT year FROM sums ORDER BY total DESC, year ASC LIMIT 1
"""

SQL_80_3 = """
WITH lost AS (
    SELECT entity, COUNT(*) AS n FROM details WHERE code = 'L' GROUP BY entity
),
top_cards AS (
    SELECT entity FROM lost WHERE n = (SELECT MAX(n) FROM lost)
),
top_branches AS (
    SELECT DISTINCT place FROM details
    WHERE code = 'L' AND entity IN (SELECT entity FROM top_cards)
)
SELECT COALESCE(SUM(cents), 0)
FROM details
WHERE code = 'O'
  AND place IN (SELECT place FROM top_branches)
  AND entity NOT IN (SELECT entity FROM top_cards)
"""

STATEMENTS: dict[tuple[int, int], str] = {
    (78, 0): SQL_78_0,
    (78, 1): SQL_78_1,
    (78, 2): SQL_78_2,
    (78, 3): SQL_78_3,
    (79, 0): SQL_79_0,
    (79, 1): SQL_79_1,
    (79, 2): SQL_79_2,
    (79, 3): SQL_79_3,
    (80, 0): SQL_80_0,
    (80, 1): SQL_80_1,
    (80, 2): SQL_80_2,
    (80, 3): SQL_80_3,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the visible rows."""
    statement = STATEMENTS.get((domain, index))
    if statement is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    if domain == 79:
        parents, details = visible
    else:
        (details,) = visible
        parents = []
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(f"CREATE TABLE details ({DETAIL_COLUMNS})")
        connection.execute(f"CREATE TABLE parents ({PARENT_COLUMNS})")
        connection.executemany(
            "INSERT INTO details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:8], int(row[8])) for row in details],
        )
        connection.executemany("INSERT INTO parents VALUES (?, ?, ?, ?)", [tuple(row) for row in parents])
        row = connection.execute(statement).fetchone()
    finally:
        connection.close()
    if row is None or row[0] is None:
        return 0
    return int(row[0])
