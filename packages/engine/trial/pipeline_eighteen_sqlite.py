"""SQLite reference answers of the fifteen questions of the eighteenth pipeline study.

Each call opens one in-memory database, loads the visible rows of one business and runs one SQL
statement for the asked question. Question 4 of each business asks for a missing fact and has no
number, so only indexes 0 to 3 are answered.
"""

import sqlite3

DETAIL_COLUMNS = (
    "id INTEGER, entity_id INTEGER, day TEXT, code TEXT, quantity INTEGER, cents INTEGER, "
    "note TEXT, place TEXT, condition INTEGER"
)
PARENT_COLUMNS = "proposal_id INTEGER, proposal_day TEXT, allocation_cents INTEGER, programme TEXT"

# Largest integer whose square fits in a signed 64-bit integer, plus one: the upper bound of the
# integer square root search.
ISQRT_BOUND = 3037000500

SCREENINGS_EXACTLY_ONE_FLAG = """
SELECT COALESCE(SUM(quantity), 0)
FROM details
WHERE (cents < 0) <> (condition = 1)
"""

SCREENINGS_SPREAD_GAP = f"""
WITH RECURSIVE
auditoriums(place) AS (VALUES ('Odeum'), ('Regal'), ('Lyric'), ('Palace')),
shown AS (
    SELECT a.place AS place,
           COUNT(d.id) AS n,
           COUNT(d.id) * COALESCE(SUM(d.quantity * d.quantity), 0)
               - COALESCE(SUM(d.quantity), 0) * COALESCE(SUM(d.quantity), 0) AS big
    FROM auditoriums AS a
    LEFT JOIN details AS d ON d.place = a.place AND d.code = 'S'
    GROUP BY a.place
),
search(place, n, big, lo, hi) AS (
    SELECT place, n, big, 0, MIN(big, {ISQRT_BOUND - 1}) + 1 FROM shown
    UNION ALL
    SELECT place, n, big,
           CASE WHEN ((lo + hi) / 2) * ((lo + hi) / 2) <= big THEN (lo + hi) / 2 ELSE lo END,
           CASE WHEN ((lo + hi) / 2) * ((lo + hi) / 2) <= big THEN hi ELSE (lo + hi) / 2 END
    FROM search
    WHERE hi - lo > 1
),
spread AS (
    SELECT place, CASE WHEN n <= 1 THEN 0 ELSE lo / n END AS value
    FROM search
    WHERE hi - lo <= 1
)
SELECT MAX(value) - MIN(value) FROM spread
"""

SCREENINGS_DAY_OF_QUARTER = """
SELECT COALESCE(SUM(position), 0)
FROM (
    SELECT CAST(ROUND(
        julianday(day)
        - julianday(printf('%s-%02d-01', substr(day, 1, 4),
                           ((CAST(substr(day, 6, 2) AS INTEGER) - 1) / 3) * 3 + 1))
    ) AS INTEGER) + 1 AS position
    FROM details
    WHERE code = 'O'
)
"""

SCREENINGS_ABOVE_SMALLEST_PEAK = """
WITH peaks AS (
    SELECT MAX(cents) AS peak FROM details WHERE code = 'S' GROUP BY place
),
threshold AS (SELECT MIN(peak) AS value FROM peaks)
SELECT COALESCE(SUM(d.quantity), 0)
FROM details AS d, threshold AS t
WHERE d.cents >= t.value
"""

OBSERVATIONS_SAME_PROPOSAL_PAIRS = """
SELECT COALESCE(SUM(n * (n - 1) / 2), 0)
FROM (
    SELECT COUNT(*) AS n
    FROM details
    WHERE code IN ('E', 'C') AND quantity >= 2
    GROUP BY entity_id
)
"""

OBSERVATIONS_DOME_SYMMETRIC_DIFFERENCES = """
SELECT COALESCE(SUM((kepler <> halley) + (kepler <> herschel) + (halley <> herschel)), 0)
FROM (
    SELECT entity_id,
           MAX(place = 'Kepler') AS kepler,
           MAX(place = 'Halley') AS halley,
           MAX(place = 'Herschel') AS herschel
    FROM details
    WHERE code = 'C'
    GROUP BY entity_id
)
"""

OBSERVATIONS_OPEN_DAYS = """
WITH RECURSIVE
latest AS (
    SELECT entity_id, MAX(day) AS last_day FROM details WHERE code = 'E' GROUP BY entity_id
),
spans AS (
    SELECT MIN(julianday(p.proposal_day), julianday(l.last_day)) AS first_jd,
           MAX(julianday(p.proposal_day), julianday(l.last_day)) AS last_jd
    FROM parents AS p
    JOIN latest AS l ON l.entity_id = p.proposal_id
),
calendar(jd) AS (
    SELECT MIN(first_jd) FROM spans
    UNION ALL
    SELECT jd + 1 FROM calendar WHERE jd + 1 <= (SELECT MAX(last_jd) FROM spans)
)
SELECT COUNT(*)
FROM calendar AS c
WHERE EXISTS (SELECT 1 FROM spans AS s WHERE c.jd BETWEEN s.first_jd AND s.last_jd)
"""

OBSERVATIONS_EARLIEST_CALIBRATED_EXPOSURES = """
WITH calibrated AS (
    SELECT DISTINCT entity_id FROM details WHERE code = 'C'
),
ranked AS (
    SELECT p.proposal_id,
           ROW_NUMBER() OVER (
               PARTITION BY p.programme ORDER BY p.proposal_day, p.proposal_id
           ) AS rank
    FROM parents AS p
    JOIN calibrated AS c ON c.entity_id = p.proposal_id
)
SELECT COALESCE(SUM(d.quantity), 0)
FROM details AS d
JOIN ranked AS r ON r.proposal_id = d.entity_id
WHERE r.rank = 1
"""

GAMES_SHARED_MOVE_COUNTS = """
SELECT COALESCE(SUM(n), 0)
FROM (
    SELECT COUNT(*) AS n
    FROM details
    WHERE quantity >= 40
    GROUP BY place, quantity
    HAVING COUNT(*) >= 2
)
"""

GAMES_MORE_YEARS_THAN_HALLS = """
SELECT COUNT(*)
FROM (
    SELECT entity_id
    FROM details
    GROUP BY entity_id
    HAVING COUNT(DISTINCT substr(day, 1, 4)) > COUNT(DISTINCT place)
)
"""

GAMES_BEST_MONTH_SUM = """
WITH RECURSIVE
years(y) AS (SELECT 2019 UNION ALL SELECT y + 1 FROM years WHERE y < 2026),
months(m) AS (SELECT 1 UNION ALL SELECT m + 1 FROM months WHERE m < 12),
totals AS (
    SELECT substr(day, 1, 7) AS period, SUM(cents) AS total FROM details GROUP BY period
),
ranked AS (
    SELECT y.y AS y, m.m AS m,
           ROW_NUMBER() OVER (
               PARTITION BY y.y ORDER BY COALESCE(t.total, 0) DESC, m.m
           ) AS rank
    FROM years AS y
    CROSS JOIN months AS m
    LEFT JOIN totals AS t ON t.period = printf('%04d-%02d', y.y, m.m)
)
SELECT COALESCE(SUM(m), 0) FROM ranked WHERE rank = 1
"""

GAMES_NEW_WINNERS_PRIZE = """
WITH first_wins AS (
    SELECT entity_id, substr(MIN(day), 1, 4) AS year FROM details WHERE code = 'W' GROUP BY entity_id
),
chosen AS (
    SELECT year FROM first_wins GROUP BY year ORDER BY COUNT(*) DESC, year LIMIT 1
)
SELECT COALESCE(SUM(d.cents), 0)
FROM details AS d
JOIN first_wins AS f ON f.entity_id = d.entity_id
WHERE f.year = (SELECT year FROM chosen)
"""

QUERIES: dict[tuple[int, int], str] = {
    (84, 0): SCREENINGS_EXACTLY_ONE_FLAG,
    (84, 1): SCREENINGS_SPREAD_GAP,
    (84, 2): SCREENINGS_DAY_OF_QUARTER,
    (84, 3): SCREENINGS_ABOVE_SMALLEST_PEAK,
    (85, 0): OBSERVATIONS_SAME_PROPOSAL_PAIRS,
    (85, 1): OBSERVATIONS_DOME_SYMMETRIC_DIFFERENCES,
    (85, 2): OBSERVATIONS_OPEN_DAYS,
    (85, 3): OBSERVATIONS_EARLIEST_CALIBRATED_EXPOSURES,
    (86, 0): GAMES_SHARED_MOVE_COUNTS,
    (86, 1): GAMES_MORE_YEARS_THAN_HALLS,
    (86, 2): GAMES_BEST_MONTH_SUM,
    (86, 3): GAMES_NEW_WINNERS_PRIZE,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the visible rows."""
    if domain not in (84, 85, 86):
        raise ValueError(f"unknown domain: {domain}")
    query = QUERIES.get((domain, index))
    if query is None:
        raise ValueError(f"unknown index: {index}")
    if domain == 85:
        parents, details = visible
    else:
        (details,) = visible
        parents = []
    connection = sqlite3.connect(":memory:")
    try:
        _load(connection, parents, details)
        value = connection.execute(query).fetchone()[0]
    finally:
        connection.close()
    return int(value if value is not None else 0)


def _load(connection: sqlite3.Connection, parents: list[tuple], details: list[tuple]) -> None:
    """Create the parent and detail tables and insert the rows, the condition as 0 or 1."""
    connection.execute(f"CREATE TABLE parents ({PARENT_COLUMNS})")
    connection.execute(f"CREATE TABLE details ({DETAIL_COLUMNS})")
    connection.executemany("INSERT INTO parents VALUES (?, ?, ?, ?)", [tuple(row) for row in parents])
    connection.executemany(
        "INSERT INTO details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(*row[:8], 1 if row[8] else 0) for row in details],
    )
