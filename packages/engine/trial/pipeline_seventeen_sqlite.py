"""SQLite reference answers of the fifteen questions of the seventeenth pipeline study.

Each call creates one in-memory database, loads the visible rows of one business into it and runs one
SQL statement for the question asked. Question 4 of every business has no number and is refused.
"""

import sqlite3
from contextlib import closing

_PEAL_COLUMNS = (
    "peal_id INTEGER, band_id INTEGER, peal_day TEXT, peal_code TEXT, change_count INTEGER, "
    "peal_fee_cents INTEGER, conductor_note TEXT, bell_tower TEXT, held_peal INTEGER"
)
_EXPEDITION_COLUMNS = "expedition_id INTEGER, expedition_day TEXT, grant_cents INTEGER, biome TEXT"
_ACCESSION_COLUMNS = (
    "accession_id INTEGER, expedition_id INTEGER, accession_day TEXT, accession_code TEXT, "
    "packet_count INTEGER, storage_cents INTEGER, curator_note TEXT, seed_vault TEXT, "
    "held_accession INTEGER"
)
_LESSON_COLUMNS = (
    "lesson_id INTEGER, swimmer_id INTEGER, lesson_day TEXT, lesson_code TEXT, lap_count INTEGER, "
    "lesson_cents INTEGER, instructor_note TEXT, pool TEXT, unassessed INTEGER"
)

# Table name and column list of each table, in the order of the tuples of `visible`.
_TABLES: dict[int, tuple[tuple[str, str, int], ...]] = {
    81: (("peals", _PEAL_COLUMNS, 9),),
    82: (("expeditions", _EXPEDITION_COLUMNS, 4), ("accessions", _ACCESSION_COLUMNS, 9)),
    83: (("lessons", _LESSON_COLUMNS, 9),),
}

# Rung and Called peals whose fee is at least 15% of a positive total of their tower and year.
_SQL_81_0 = """
SELECT COUNT(*)
FROM peals AS r
JOIN (
    SELECT bell_tower, substr(peal_day, 1, 4) AS y, SUM(peal_fee_cents) AS t
    FROM peals
    GROUP BY bell_tower, substr(peal_day, 1, 4)
) AS g ON g.bell_tower = r.bell_tower AND g.y = substr(r.peal_day, 1, 4)
WHERE r.peal_code IN ('C', 'R') AND g.t > 0 AND 100 * r.peal_fee_cents >= 15 * g.t
"""

# Total shortfall of every peal below the largest change count of its tower and calendar year.
_SQL_81_1 = """
SELECT COALESCE(SUM(m - change_count), 0)
FROM (
    SELECT change_count,
        MAX(change_count) OVER (PARTITION BY bell_tower, substr(peal_day, 1, 4)) AS m
    FROM peals
)
"""

# Changes of non-Abandoned peals from Advent Sunday to 24 December of the same year.
_SQL_81_2 = """
SELECT COALESCE(SUM(change_count), 0)
FROM peals
WHERE peal_code IN ('C', 'R', 'B', 'E')
  AND peal_day >= date(substr(peal_day, 1, 4) || '-11-27', 'weekday 0')
  AND peal_day <= substr(peal_day, 1, 4) || '-12-24'
"""

# Peals that are not held whose fee lies in the fee range of the held peals of their tower.
_SQL_81_3 = """
SELECT COUNT(*)
FROM peals AS r
JOIN (
    SELECT bell_tower, MIN(peal_fee_cents) AS lo, MAX(peal_fee_cents) AS hi
    FROM peals
    WHERE held_peal = 1
    GROUP BY bell_tower
) AS g ON g.bell_tower = r.bell_tower
WHERE r.held_peal = 0 AND r.peal_fee_cents BETWEEN g.lo AND g.hi
"""

# Packets of Dried or Banked accessions in a later calendar year than their expedition.
_SQL_82_0 = """
SELECT COALESCE(SUM(a.packet_count), 0)
FROM accessions AS a
JOIN expeditions AS e ON e.expedition_id = a.expedition_id
WHERE a.accession_code IN ('D', 'K')
  AND CAST(substr(a.accession_day, 1, 4) AS INTEGER) > CAST(substr(e.expedition_day, 1, 4) AS INTEGER)
"""

# Largest per-biome floor of Banked packets over the number of expeditions of the biome.
_SQL_82_1 = """
SELECT COALESCE(MAX(CASE WHEN num % den < 0 THEN num / den - 1 ELSE num / den END), 0)
FROM (
    SELECT e.biome, COUNT(*) AS den, COALESCE(SUM(k.s), 0) AS num
    FROM expeditions AS e
    LEFT JOIN (
        SELECT expedition_id, SUM(packet_count) AS s
        FROM accessions
        WHERE accession_code = 'K'
        GROUP BY expedition_id
    ) AS k ON k.expedition_id = e.expedition_id
    GROUP BY e.biome
)
"""

# Largest Banked packet total over every 30-day window starting from 2019-01-01 to 2026-12-02.
_SQL_82_2 = """
WITH RECURSIVE starts(d) AS (
    SELECT '2019-01-01'
    UNION ALL
    SELECT date(d, '+1 day') FROM starts WHERE d < '2026-12-02'
)
SELECT MAX(t)
FROM (
    SELECT s.d, COALESCE(SUM(a.packet_count), 0) AS t
    FROM starts AS s
    LEFT JOIN accessions AS a
        ON a.accession_code = 'K' AND a.accession_day BETWEEN s.d AND date(s.d, '+29 days')
    GROUP BY s.d
)
"""

# Grant of the expeditions in both top tens: by grant, and by signed storage total.
_SQL_82_3 = """
WITH by_grant AS (
    SELECT expedition_id FROM expeditions ORDER BY grant_cents DESC, expedition_id ASC LIMIT 10
),
totals AS (
    SELECT e.expedition_id, COALESCE(SUM(a.storage_cents), 0) AS s
    FROM expeditions AS e
    LEFT JOIN accessions AS a ON a.expedition_id = e.expedition_id
    GROUP BY e.expedition_id
),
by_storage AS (
    SELECT expedition_id FROM totals ORDER BY s DESC, expedition_id ASC LIMIT 10
)
SELECT COALESCE(SUM(grant_cents), 0)
FROM expeditions
WHERE expedition_id IN (SELECT expedition_id FROM by_grant)
  AND expedition_id IN (SELECT expedition_id FROM by_storage)
"""

# Part of the charge of Attended or Passed lessons between 1,000 and 10,000 cents.
_SQL_83_0 = """
SELECT COALESCE(SUM(MIN(MAX(lesson_cents, 1000), 10000) - 1000), 0)
FROM lessons
WHERE lesson_code IN ('A', 'P')
"""

# Distinct pools leading at least one status by signed lengths, every pool taking part.
_SQL_83_1 = """
WITH codes(code) AS (VALUES ('B'), ('A'), ('M'), ('P'), ('O')),
pools(pool) AS (VALUES ('Lido'), ('Plunge'), ('Shallows'), ('Deepend'), ('Splash')),
sums AS (
    SELECT c.code, p.pool, COALESCE(SUM(l.lap_count), 0) AS t
    FROM codes AS c
    CROSS JOIN pools AS p
    LEFT JOIN lessons AS l ON l.lesson_code = c.code AND l.pool = p.pool
    GROUP BY c.code, p.pool
),
tops AS (
    SELECT code, MAX(t) AS mx FROM sums GROUP BY code
)
SELECT COUNT(DISTINCT s.pool)
FROM sums AS s
JOIN tops AS m ON m.code = s.code AND s.t = m.mx
"""

# Month-and-day dates with lessons in at least two distinct years.
_SQL_83_2 = """
SELECT COUNT(*)
FROM (
    SELECT substr(lesson_day, 6, 5) AS md
    FROM lessons
    GROUP BY substr(lesson_day, 6, 5)
    HAVING COUNT(DISTINCT substr(lesson_day, 1, 4)) >= 2
)
"""

# Charges of every lesson of the swimmers whose last lesson is Missed or Postponed.
_SQL_83_3 = """
WITH ranked AS (
    SELECT swimmer_id, lesson_code,
        ROW_NUMBER() OVER (PARTITION BY swimmer_id ORDER BY lesson_day DESC, lesson_id DESC) AS rn
    FROM lessons
),
kept AS (
    SELECT swimmer_id FROM ranked WHERE rn = 1 AND lesson_code IN ('M', 'O')
)
SELECT COALESCE(SUM(lesson_cents), 0)
FROM lessons
WHERE swimmer_id IN (SELECT swimmer_id FROM kept)
"""

_STATEMENTS: dict[tuple[int, int], str] = {
    (81, 0): _SQL_81_0,
    (81, 1): _SQL_81_1,
    (81, 2): _SQL_81_2,
    (81, 3): _SQL_81_3,
    (82, 0): _SQL_82_0,
    (82, 1): _SQL_82_1,
    (82, 2): _SQL_82_2,
    (82, 3): _SQL_82_3,
    (83, 0): _SQL_83_0,
    (83, 1): _SQL_83_1,
    (83, 2): _SQL_83_2,
    (83, 3): _SQL_83_3,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the rows of `visible`."""
    if domain not in _TABLES:
        raise ValueError(f"unknown domain {domain!r}")
    statement = _STATEMENTS.get((domain, index))
    if statement is None:
        raise ValueError(f"unknown index {index!r} for domain {domain}")
    tables = _TABLES[domain]
    if len(visible) != len(tables):
        raise ValueError(f"domain {domain} expects {len(tables)} tables, got {len(visible)}")
    with closing(sqlite3.connect(":memory:")) as connection:
        for (name, columns, width), rows in zip(tables, visible, strict=True):
            connection.execute(f"CREATE TABLE {name} ({columns})")
            marks = ", ".join("?" * width)
            connection.executemany(f"INSERT INTO {name} VALUES ({marks})", rows)
        row = connection.execute(statement).fetchone()
    value = row[0] if row is not None else None
    if value is None:
        return 0
    if type(value) is not int:
        raise TypeError(f"question {domain}/{index} gave a non-integer value {value!r}")
    return value
