"""SQLite reference answers of the fifteen business questions of the multistage study.

Each call opens one in-memory database, loads the visible rows into it and runs one SQL
statement for the question asked. Question 4 of each business has no number.
"""

import sqlite3

_DETAIL_TABLE = (
    "CREATE TABLE detail (id INTEGER, entity INTEGER, day TEXT, code TEXT, qty INTEGER, "
    "cents INTEGER, note TEXT, place TEXT, cond INTEGER)"
)
_PARENT_TABLE = "CREATE TABLE parent (studio_id INTEGER, lease_day TEXT, lease_cents INTEGER, district TEXT)"

_YEARS = "years(y) AS (VALUES (2019), (2020), (2021), (2022), (2023), (2024), (2025), (2026))"

_SQL: dict[tuple[int, int], str] = {
    (75, 0): """
        SELECT COUNT(*) FROM (
            SELECT entity FROM detail WHERE code = 'C' GROUP BY entity HAVING MIN(qty) >= 2
        )
    """,
    (75, 1): """
        WITH locks(l) AS (VALUES ('Anchor'), ('Beacon'), ('Capstan'), ('Davit')),
        pairs AS (SELECT a.l AS la, b.l AS lb FROM locks a JOIN locks b ON a.l < b.l),
        seen AS (SELECT DISTINCT entity, place FROM detail)
        SELECT MAX(n) FROM (
            SELECT (
                SELECT COUNT(*) FROM seen x JOIN seen y
                    ON x.entity = y.entity AND x.place = p.la AND y.place = p.lb
            ) AS n
            FROM pairs p
        )
    """,
    (75, 2): f"""
        WITH {_YEARS},
        firsts AS (
            SELECT CAST(substr(day, 1, 4) AS INTEGER) AS y, MIN(day) AS first_day
            FROM detail WHERE code = 'C' GROUP BY 1
        )
        SELECT COALESCE(SUM(CAST(strftime('%j', f.first_day) AS INTEGER)), 0)
        FROM years JOIN firsts f ON f.y = years.y
    """,
    (75, 3): """
        WITH firsts AS (
            SELECT entity, CAST(substr(MIN(day), 1, 4) AS INTEGER) AS first_year
            FROM detail GROUP BY entity
        )
        SELECT COUNT(*) FROM firsts f
        WHERE f.first_year < 2026 AND EXISTS (
            SELECT 1 FROM detail d
            WHERE d.entity = f.entity AND CAST(substr(d.day, 1, 4) AS INTEGER) = f.first_year + 1
        )
    """,
    (76, 0): """
        SELECT COALESCE(SUM(cents), 0) FROM (
            SELECT cents, ROW_NUMBER() OVER (PARTITION BY entity ORDER BY day, id) AS rank_in_studio
            FROM detail
        )
        WHERE rank_in_studio >= 6
    """,
    (76, 1): f"""
        WITH {_YEARS},
        kilns(k) AS (VALUES ('Ember'), ('Flint'), ('Slate')),
        totals AS (
            SELECT years.y AS y, kilns.k AS k, COALESCE((
                SELECT SUM(d.qty) FROM detail d
                WHERE d.code = 'F' AND d.place = kilns.k
                    AND CAST(substr(d.day, 1, 4) AS INTEGER) = years.y
            ), 0) AS total
            FROM years CROSS JOIN kilns
        ),
        ranked AS (
            SELECT y, k, ROW_NUMBER() OVER (PARTITION BY y ORDER BY total DESC, k ASC) AS position
            FROM totals
        ),
        leaders AS (SELECT y, k FROM ranked WHERE position = 1)
        SELECT COUNT(*) FROM leaders cur JOIN leaders prev ON prev.y = cur.y - 1
        WHERE cur.k <> prev.k
    """,
    (76, 2): """
        SELECT COALESCE(SUM(MAX(0,
            (CAST(substr(d.day, 1, 4) AS INTEGER)
                - CASE WHEN substr(d.day, 6, 5) < '04-01' THEN 1 ELSE 0 END)
            - (CAST(substr(p.lease_day, 1, 4) AS INTEGER)
                + CASE WHEN substr(p.lease_day, 6, 5) >= '04-01' THEN 1 ELSE 0 END)
            + 1
        )), 0)
        FROM detail d JOIN parent p ON p.studio_id = d.entity
        WHERE d.code = 'G' AND d.place = 'Flint'
    """,
    (76, 3): """
        WITH largest AS (
            SELECT place, MAX(qty) AS top_qty FROM detail
            WHERE code = 'L' AND place IN ('Ember', 'Flint', 'Slate') GROUP BY place
        )
        SELECT COUNT(*) FROM detail d JOIN largest m ON m.place = d.place
        WHERE d.code = 'U' AND 2 * d.qty >= m.top_qty
    """,
    (77, 0): """
        SELECT COALESCE(SUM(ABS(cents - 100000)), 0) FROM detail
        WHERE code IN ('H', 'S') AND place IN ('Weirside', 'Holloway')
            AND day BETWEEN '2021-03-01' AND '2024-06-30'
    """,
    (77, 1): f"""
        WITH {_YEARS},
        reaches(r) AS (VALUES ('Millrace'), ('Weirside'), ('Fordham'), ('Brookend'), ('Holloway')),
        totals AS (
            SELECT reaches.r AS r, years.y AS y, COALESCE((
                SELECT SUM(d.cents) FROM detail d
                WHERE d.place = reaches.r AND CAST(substr(d.day, 1, 4) AS INTEGER) = years.y
            ), 0) AS total
            FROM reaches CROSS JOIN years
        ),
        wins AS (
            SELECT a.r AS ra, b.r AS rb, SUM(CASE WHEN a.total > b.total THEN 1 ELSE 0 END) AS won
            FROM totals a JOIN totals b ON a.y = b.y AND a.r <> b.r
            GROUP BY a.r, b.r
        )
        SELECT COUNT(*) FROM wins WHERE won >= 5
    """,
    (77, 2): """
        SELECT COUNT(*) FROM (
            SELECT substr(day, 1, 7) AS month FROM detail
            WHERE day BETWEEN '2019-01-01' AND '2026-12-31'
            GROUP BY month
            HAVING SUM(CASE WHEN code = 'C' THEN 1 ELSE 0 END) > 0
                AND SUM(CASE WHEN code = 'H' THEN 1 ELSE 0 END) = 0
        )
    """,
    (77, 3): """
        WITH selected AS (
            SELECT entity FROM detail GROUP BY entity
            HAVING SUM(CASE WHEN code = 'H' THEN cents ELSE 0 END)
                > SUM(CASE WHEN code = 'S' THEN cents ELSE 0 END)
        )
        SELECT COALESCE(SUM(qty), 0) FROM detail
        WHERE code IN ('C', 'V') AND entity IN (SELECT entity FROM selected)
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the visible rows."""
    if domain not in (75, 76, 77):
        raise ValueError(f"unknown domain: {domain!r}")
    sql = _SQL.get((domain, index))
    if sql is None:
        raise ValueError(f"unknown index for domain {domain}: {index!r}")
    connection = sqlite3.connect(":memory:")
    try:
        _load(connection, domain, visible)
        row = connection.execute(sql).fetchone()
    finally:
        connection.close()
    value = row[0] if row is not None and row[0] is not None else 0
    return int(value)


def _load(connection: sqlite3.Connection, domain: int, visible: tuple[list[tuple], ...]) -> None:
    """Create the tables of the business and insert the visible rows."""
    connection.execute(_DETAIL_TABLE)
    if domain == 76:
        parents, details = visible
        connection.execute(_PARENT_TABLE)
        connection.executemany("INSERT INTO parent VALUES (?, ?, ?, ?)", [tuple(p) for p in parents])
    else:
        (details,) = visible
    rows = [(*row[:8], int(bool(row[8]))) for row in details]
    connection.executemany("INSERT INTO detail VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
