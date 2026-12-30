"""SQLite reference answers for the four numeric questions of businesses 63, 64 and 65.

Each call loads the visible rows into a fresh in-memory database and runs one SQL statement.
"""

import sqlite3

_DETAIL_COLUMNS = (
    "id INTEGER, entity_id INTEGER, day TEXT, code TEXT, qty INTEGER, cents INTEGER, "
    "note TEXT, place TEXT, cond INTEGER"
)
_PARENT_COLUMNS = "lease_id INTEGER, lease_day TEXT, bond INTEGER, county TEXT"

_SQL: dict[tuple[int, int], str] = {
    (63, 0): """
        WITH s AS (
            SELECT qty, ROW_NUMBER() OVER (ORDER BY qty) AS rn, COUNT(*) OVER () AS n
            FROM d WHERE code = 'O' AND place = 'Aurora' AND cents >= 5000
        )
        SELECT COALESCE((SELECT qty FROM s WHERE rn = (n + 1) / 2), 0)
    """,
    (63, 1): """
        WITH s AS (
            SELECT place, entity_id, SUM(cents) AS tot FROM d WHERE code = 'H'
            GROUP BY place, entity_id HAVING SUM(cents) > 0
        ),
        r AS (
            SELECT place, tot, ROW_NUMBER() OVER (PARTITION BY place ORDER BY tot DESC) AS rn FROM s
        )
        SELECT COUNT(*) FROM r AS a JOIN r AS b ON a.place = b.place AND a.rn = 1 AND b.rn = 2
        WHERE a.tot - b.tot >= b.tot
    """,
    (63, 2): """
        WITH g AS (
            SELECT entity_id, day FROM d WHERE code <> 'N'
            GROUP BY entity_id, day HAVING COUNT(*) >= 2
        )
        SELECT COALESCE(SUM(d.qty), 0) FROM d JOIN g ON d.entity_id = g.entity_id AND d.day = g.day
        WHERE d.code <> 'N'
    """,
    (63, 3): """
        WITH s AS (
            SELECT entity_id, place, SUM(cents) AS tot FROM d GROUP BY entity_id, place
        ),
        r AS (
            SELECT entity_id, place, RANK() OVER (PARTITION BY entity_id ORDER BY tot DESC) AS rk FROM s
        ),
        h AS (
            SELECT entity_id, MIN(place) AS place FROM r WHERE rk = 1
            GROUP BY entity_id HAVING COUNT(*) = 1
        )
        SELECT COALESCE(SUM(d.cents), 0) FROM d JOIN h ON d.entity_id = h.entity_id
        WHERE d.place <> h.place
    """,
    (64, 0): """
        SELECT COALESCE(SUM(cents * qty), 0) FROM d
        WHERE code = 'M' AND place IN ('Puffin', 'Gannet') AND cond = 0 AND qty BETWEEN 3 AND 8
    """,
    (64, 1): """
        WITH a AS (
            SELECT p.county,
                CASE WHEN (
                    SELECT COUNT(DISTINCT d.place) FROM d
                    WHERE d.entity_id = p.lease_id AND d.place IN ('Gannet', 'Puffin', 'Cormorant')
                ) = 3 THEN 1 ELSE 0 END AS all_three,
                CASE WHEN NOT EXISTS (SELECT 1 FROM d WHERE d.entity_id = p.lease_id)
                    THEN 1 ELSE 0 END AS no_call
            FROM p WHERE p.county IN ('Avonshire', 'Brackley', 'Cresswell', 'Dunholme')
        )
        SELECT COUNT(*) FROM (
            SELECT county FROM a GROUP BY county HAVING SUM(all_three) > SUM(no_call)
        )
    """,
    (64, 2): """
        SELECT COUNT(*) FROM (
            SELECT 1 FROM d GROUP BY entity_id, day HAVING COUNT(DISTINCT place) >= 2
        )
    """,
    (64, 3): """
        SELECT COALESCE(SUM(d.cents), 0) FROM d
        WHERE d.entity_id IN (SELECT entity_id FROM d WHERE cond = 1)
        AND NOT EXISTS (
            SELECT 1 FROM d AS h WHERE h.entity_id = d.entity_id AND h.cond = 1 AND h.place = d.place
        )
    """,
    (65, 0): """
        SELECT COALESCE((
            SELECT qty FROM d
            WHERE code = 'T' AND place IN ('Allegro', 'Vivace') AND cents >= 8000
            GROUP BY qty ORDER BY COUNT(*) DESC, qty ASC LIMIT 1
        ), 0)
    """,
    (65, 1): """
        WITH s AS (
            SELECT entity_id, place, COUNT(*) AS n FROM d GROUP BY entity_id, place
        ),
        r AS (
            SELECT entity_id, place,
                ROW_NUMBER() OVER (PARTITION BY entity_id ORDER BY n DESC, place ASC) AS rn
            FROM s
        )
        SELECT COALESCE(MAX(k), 0) FROM (
            SELECT COUNT(*) AS k FROM r WHERE rn = 1 GROUP BY place
        )
    """,
    (65, 2): """
        SELECT COALESCE(SUM(
            CASE WHEN CAST(substr(day, 6, 2) AS INTEGER) IN (10, 11, 12, 1, 2, 3) THEN 1 ELSE -1 END
        ), 0) FROM d WHERE code IN ('T', 'V')
    """,
    (65, 3): """
        WITH s AS (
            SELECT cents, ROW_NUMBER() OVER (ORDER BY cents) AS rn, COUNT(*) OVER () AS n
            FROM d WHERE code = 'T'
        ),
        m AS (SELECT cents AS med FROM s WHERE rn = (n + 1) / 2)
        SELECT COUNT(*) FROM (
            SELECT d.entity_id FROM d JOIN m WHERE d.code = 'T'
            GROUP BY d.entity_id
            HAVING SUM(CASE WHEN d.cents > m.med THEN 1 ELSE 0 END)
                > SUM(CASE WHEN d.cents <= m.med THEN 1 ELSE 0 END)
        )
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the whole-number answer of one question on the given visible rows."""
    sql = _SQL.get((domain, index))
    if sql is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    connection = sqlite3.connect(":memory:")
    try:
        _load(connection, domain, visible)
        value = connection.execute(sql).fetchone()[0]
    finally:
        connection.close()
    if type(value) is not int:
        raise ValueError(f"non-integer result for domain {domain}, index {index}: {value!r}")
    return value


def _load(connection: sqlite3.Connection, domain: int, visible: tuple[list[tuple], ...]) -> None:
    """Create the tables of the business and insert its rows, conditions stored as 0 or 1."""
    if domain == 64:
        parents, details = visible
        connection.execute(f"CREATE TABLE p ({_PARENT_COLUMNS})")
        connection.executemany("INSERT INTO p VALUES (?, ?, ?, ?)", parents)
    else:
        (details,) = visible
    connection.execute(f"CREATE TABLE d ({_DETAIL_COLUMNS})")
    connection.executemany(
        "INSERT INTO d VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(*row[:8], 1 if row[8] else 0) for row in details],
    )
