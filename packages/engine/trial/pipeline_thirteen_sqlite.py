"""SQLite reference answers of the fifteen questions of the ninth multistage study.

Each call builds one in-memory database from the visible rows of one business and runs
one SQL statement for the question asked.
"""

import sqlite3

_DETAIL_COLUMNS = "id, entity, day, code, qty, cents, note, place, cond"
_PARENT_COLUMNS = "tid, tday, rent, parish"

_YEARS = "(VALUES (2019), (2020), (2021), (2022), (2023), (2024), (2025), (2026))"

_SQL_69 = {
    0: """
        SELECT COALESCE(SUM(CASE WHEN cents >= 30000 THEN qty ELSE -qty END), 0)
        FROM d
        WHERE place = 'Stratus' AND code IN ('L', 'H')
          AND day BETWEEN '2022-01-01' AND '2022-12-31'
    """,
    1: f"""
        WITH y(yr) AS {_YEARS}
        SELECT COUNT(*)
        FROM y
        WHERE (SELECT COALESCE(SUM(qty), 0) FROM d
               WHERE code = 'L' AND place = 'Cumulus'
                 AND CAST(substr(day, 1, 4) AS INTEGER) = y.yr)
            > (SELECT COALESCE(SUM(qty), 0) FROM d
               WHERE code = 'L' AND place IN ('Cirrus', 'Stratus')
                 AND CAST(substr(day, 1, 4) AS INTEGER) = y.yr)
    """,
    2: """
        SELECT COUNT(DISTINCT CAST((julianday(day) - julianday('2024-12-30')) / 7 AS INTEGER))
        FROM d
        WHERE code = 'H' AND day BETWEEN '2024-12-30' AND '2025-12-28'
    """,
    3: """
        SELECT COALESCE(SUM(qty), 0)
        FROM d
        WHERE code = 'L' AND day BETWEEN '2023-01-01' AND '2023-12-31'
          AND entity NOT IN (
              SELECT entity FROM d
              WHERE code IN ('G', 'V') AND day BETWEEN '2022-01-01' AND '2022-12-31'
          )
    """,
}

_SQL_70 = {
    0: """
        WITH s AS (
            SELECT COALESCE(SUM(h.qty), 0) AS w,
                   COALESCE(SUM(CASE WHEN p.rent >= 10000 THEN h.qty ELSE 0 END), 0) AS pt
            FROM d AS h JOIN p ON p.tid = h.entity
            WHERE h.code = 'K' AND h.place = 'Spring'
              AND h.day BETWEEN '2023-01-01' AND '2023-12-31'
        )
        SELECT CASE
            WHEN w <= 0 THEN 0
            WHEN pt >= 0 THEN (200 * pt + w) / (2 * w)
            ELSE -((-200 * pt + w) / (2 * w))
        END
        FROM s
    """,
    1: """
        WITH r(parish) AS (VALUES ('Ashcombe'), ('Burleigh'), ('Copthorne'), ('Dunstan')),
        t AS (
            SELECT r.parish AS parish,
                   (SELECT COALESCE(SUM(h.qty), 0)
                    FROM d AS h JOIN p ON p.tid = h.entity
                    WHERE h.code = 'K' AND p.parish = r.parish) AS total
            FROM r
        )
        SELECT 1 + COUNT(*)
        FROM t
        WHERE t.total > (SELECT total FROM t WHERE parish = 'Dunstan')
    """,
    2: """
        WITH a AS (
            SELECT h.qty AS qty, h.day AS day,
                   CAST(substr(p.tday, 1, 4) AS INTEGER) AS y0,
                   substr(p.tday, 5) AS md
            FROM d AS h JOIN p ON p.tid = h.entity
            WHERE h.code = 'K'
        ),
        b AS (
            SELECT qty, day,
                   CASE WHEN md = '-02-29'
                         AND NOT (((y0 + 1) % 4 = 0 AND (y0 + 1) % 100 <> 0) OR (y0 + 1) % 400 = 0)
                        THEN printf('%04d-03-01', y0 + 1)
                        ELSE printf('%04d', y0 + 1) || md END AS a1,
                   CASE WHEN md = '-02-29'
                         AND NOT (((y0 + 2) % 4 = 0 AND (y0 + 2) % 100 <> 0) OR (y0 + 2) % 400 = 0)
                        THEN printf('%04d-03-01', y0 + 2)
                        ELSE printf('%04d', y0 + 2) || md END AS a2
            FROM a
        )
        SELECT COALESCE(SUM(qty), 0) FROM b WHERE day >= a1 AND day < a2
    """,
    3: """
        WITH s AS (
            SELECT
                COALESCE(SUM(CASE WHEN day BETWEEN '2022-01-01' AND '2022-12-31'
                                  THEN cents ELSE 0 END), 0) AS v22,
                COALESCE(SUM(CASE WHEN day BETWEEN '2022-01-01' AND '2022-12-31'
                                  THEN qty ELSE 0 END), 0) AS k22,
                COALESCE(SUM(CASE WHEN day BETWEEN '2023-01-01' AND '2023-12-31'
                                  THEN qty ELSE 0 END), 0) AS k23
            FROM d
            WHERE code = 'K'
        ),
        n AS (SELECT k23 * v22 AS num, k22 AS den FROM s)
        SELECT CASE
            WHEN den <= 0 THEN 0
            WHEN num >= 0 THEN (2 * num + den) / (2 * den)
            ELSE -((-2 * num + den) / (2 * den))
        END
        FROM n
    """,
}

_SQL_71 = {
    0: """
        SELECT COALESCE(SUM(CASE code WHEN 'N' THEN qty WHEN 'R' THEN 2 * qty ELSE 0 END), 0)
        FROM d
        WHERE place = 'Quarto' AND day BETWEEN '2024-03-01' AND '2025-02-28'
    """,
    1: """
        WITH r(room) AS (VALUES ('Vellum'), ('Folio'), ('Quarto'), ('Octavo'), ('Parchment')),
        b AS (
            SELECT r.room AS room,
                   (SELECT COUNT(DISTINCT entity) FROM d
                    WHERE code = 'I' AND place = r.room
                      AND day BETWEEN '2024-01-01' AND '2024-12-31') AS boxes
            FROM r
        )
        SELECT COALESCE(SUM(boxes), 0)
               - 4 * (SELECT boxes FROM b WHERE room = 'Parchment')
        FROM b
        WHERE room <> 'Parchment'
    """,
    2: """
        SELECT COALESCE(SUM(CAST(julianday('2024-12-31') - julianday(day) AS INTEGER)), 0)
        FROM d
        WHERE code = 'Q' AND place = 'Folio' AND day BETWEEN '2024-01-01' AND '2024-12-31'
    """,
    3: f"""
        WITH y(yr) AS {_YEARS},
        t AS (
            SELECT y.yr AS yr,
                   (SELECT COALESCE(SUM(cents), 0) FROM d
                    WHERE code = 'D' AND CAST(substr(day, 1, 4) AS INTEGER) = y.yr) AS total
            FROM y
        ),
        best AS (SELECT yr FROM t ORDER BY total DESC, yr ASC LIMIT 1)
        SELECT COUNT(DISTINCT entity)
        FROM d
        WHERE code = 'R' AND place = 'Octavo'
          AND CAST(substr(day, 1, 4) AS INTEGER) = (SELECT yr FROM best)
    """,
}

_SQL = {69: _SQL_69, 70: _SQL_70, 71: _SQL_71}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on `visible`."""
    if domain not in _SQL:
        raise ValueError(f"unknown domain: {domain!r}")
    statements = _SQL[domain]
    if index not in statements:
        raise ValueError(f"unknown index: {index!r}")
    if domain == 70:
        parents, details = visible
    else:
        (details,) = visible
        parents = []
    connection = sqlite3.connect(":memory:")
    try:
        _load(connection, parents, details)
        row = connection.execute(statements[index]).fetchone()
    finally:
        connection.close()
    value = row[0]
    if type(value) is not int:
        raise ArithmeticError(f"non-integer result for {domain}/{index}: {value!r}")
    return value


def _load(connection: sqlite3.Connection, parents: list[tuple], details: list[tuple]) -> None:
    connection.execute(
        "CREATE TABLE p (tid INTEGER PRIMARY KEY, tday TEXT NOT NULL, rent INTEGER NOT NULL,"
        " parish TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE d (id INTEGER PRIMARY KEY, entity INTEGER NOT NULL, day TEXT NOT NULL,"
        " code TEXT NOT NULL, qty INTEGER NOT NULL, cents INTEGER NOT NULL, note TEXT,"
        " place TEXT NOT NULL, cond INTEGER NOT NULL)"
    )
    connection.executemany(f"INSERT INTO p ({_PARENT_COLUMNS}) VALUES (?, ?, ?, ?)", parents)
    connection.executemany(
        f"INSERT INTO d ({_DETAIL_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(*row[:8], int(row[8])) for row in details],
    )
