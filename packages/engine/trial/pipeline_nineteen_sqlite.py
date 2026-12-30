"""SQLite reference answers of the twelve numeric questions of businesses 87, 88 and 89.

Each call opens one in-memory database, loads the visible rows into tables and runs one SQL statement
for the asked question. Conditions are stored as 0 or 1 and days as ISO text.
"""

import sqlite3

DETAIL_COLUMNS = (
    "id INTEGER, entity_id INTEGER, day TEXT, code TEXT, quantity INTEGER, cents INTEGER, "
    "note TEXT, place TEXT, condition INTEGER"
)
PARENT_COLUMNS = "loft_id INTEGER, loft_day TEXT, subscription_cents INTEGER, federation TEXT"

# Rows outside the listed places and regions are not loaded, so they never reach a calculation.
DETAIL_TABLES = {87: "lettings", 88: "races", 89: "readings"}
PLACES = {
    87: frozenset({"Cornhill", "Haymarket", "Shambles", "Butterwalk"}),
    88: frozenset({"Thurso", "Berwick", "Tours"}),
    89: frozenset({"Ure", "Swale", "Nidd", "Wharfe", "Aire"}),
}
FEDERATIONS_88 = frozenset({"Pennine", "Solway", "Severn", "Wessex"})

QUERIES: dict[tuple[int, int], str] = {
    # SQLite integer division truncates toward zero, as the question asks.
    (87, 0): """
        SELECT COALESCE(SUM(cents / quantity), 0)
        FROM lettings
        WHERE code IN ('L', 'V')
          AND day BETWEEN '2020-04-01' AND '2025-10-31'
          AND quantity <> 0
    """,
    (87, 1): """
        SELECT COALESCE((
            SELECT quantity
            FROM lettings
            WHERE code = 'L'
            GROUP BY quantity
            ORDER BY SUM(cents) DESC, quantity ASC
            LIMIT 1
        ), 0)
    """,
    # The Monday on or before a day is six days back, then forward to the next Monday.
    (87, 2): """
        WITH weeks AS (
            SELECT date(day, '-6 days', 'weekday 1') AS monday
            FROM lettings
        )
        SELECT COUNT(*)
        FROM weeks
        WHERE strftime('%Y-%m', monday) <> strftime('%Y-%m', monday, '+6 days')
    """,
    (87, 3): """
        WITH traders AS (
            SELECT entity_id
            FROM lettings
            GROUP BY entity_id
            HAVING 3 * SUM(CASE WHEN code IN ('D', 'F') THEN 1 ELSE 0 END) >= COUNT(*)
        )
        SELECT COALESCE(SUM(cents), 0)
        FROM lettings
        WHERE code = 'L' AND entity_id IN (SELECT entity_id FROM traders)
    """,
    (88, 0): """
        WITH periods AS (
            SELECT
                l.loft_id,
                l.loft_day AS start_day,
                (
                    SELECT MIN(n.loft_day)
                    FROM lofts AS n
                    WHERE n.federation = l.federation AND n.loft_day > l.loft_day
                ) AS end_day
            FROM lofts AS l
        )
        SELECT COUNT(*)
        FROM races AS r
        JOIN periods AS p ON p.loft_id = r.entity_id
        WHERE r.day >= p.start_day AND (p.end_day IS NULL OR r.day < p.end_day)
    """,
    # The position-two entry is a value, so the order among tied lofts does not change it.
    (88, 1): """
        WITH totals AS (
            SELECT
                l.federation,
                COALESCE(SUM(CASE WHEN r.code = 'I' THEN r.quantity END), 0) AS total
            FROM lofts AS l
            LEFT JOIN races AS r ON r.entity_id = l.loft_id
            GROUP BY l.loft_id, l.federation
        ),
        ranked AS (
            SELECT
                total,
                ROW_NUMBER() OVER (PARTITION BY federation ORDER BY total DESC) AS position
            FROM totals
        )
        SELECT COALESCE(SUM(total), 0)
        FROM ranked
        WHERE position = 2
    """,
    # Julian day numbers of two dates differ by a whole number, so the comparison is exact.
    (88, 2): """
        WITH anniversaries AS (
            SELECT
                r.quantity,
                r.day,
                CAST(substr(r.day, 1, 4) AS INTEGER) AS year,
                substr(l.loft_day, 6, 5) AS month_day
            FROM races AS r
            JOIN lofts AS l ON l.loft_id = r.entity_id
            WHERE r.code IN ('B', 'I', 'K', 'S')
        ),
        dated AS (
            SELECT
                quantity,
                day,
                substr(day, 1, 4) || '-' || CASE
                    WHEN month_day = '02-29'
                        AND NOT (year % 4 = 0 AND (year % 100 <> 0 OR year % 400 = 0))
                    THEN '02-28'
                    ELSE month_day
                END AS anniversary
            FROM anniversaries
        )
        SELECT COALESCE(SUM(quantity), 0)
        FROM dated
        WHERE abs(julianday(day) - julianday(anniversary)) <= 30
    """,
    # The exact share is compared without division: pool times race count against the subscription.
    (88, 3): """
        WITH counts AS (
            SELECT entity_id, COUNT(*) AS race_count
            FROM races
            GROUP BY entity_id
        )
        SELECT COUNT(*)
        FROM races AS r
        JOIN counts AS c ON c.entity_id = r.entity_id
        JOIN lofts AS l ON l.loft_id = r.entity_id
        WHERE r.day BETWEEN '2023-01-01' AND '2026-12-31'
          AND r.cents * c.race_count > l.subscription_cents
    """,
    # Line feeds are counted by the length removed when they are deleted from the note.
    (89, 0): """
        SELECT COALESCE(SUM(length(note) - length(replace(note, char(10), '')) + 1), 0)
        FROM readings
        WHERE quantity >= 2
          AND code IN ('G', 'F', 'V')
          AND note IS NOT NULL
          AND note <> ''
    """,
    (89, 1): """
        WITH catchments(place) AS (
            VALUES ('Ure'), ('Swale'), ('Nidd'), ('Wharfe'), ('Aire')
        ),
        totals AS (
            SELECT
                c.place,
                COALESCE(SUM(CASE WHEN r.code IN ('G', 'V') THEN r.cents END), 0) AS total
            FROM catchments AS c
            LEFT JOIN readings AS r ON r.place = c.place
            GROUP BY c.place
        )
        SELECT MIN(abs(a.total - b.total))
        FROM totals AS a
        JOIN totals AS b ON a.place < b.place
    """,
    (89, 2): """
        SELECT COALESCE(SUM(
            CAST(strftime('%d', day, 'start of month', '+1 month', '-1 day') AS INTEGER)
        ), 0)
        FROM readings
        WHERE code IN ('F', 'R')
    """,
    (89, 3): """
        WITH places AS (
            SELECT entity_id, COUNT(DISTINCT place) AS place_count
            FROM readings
            GROUP BY entity_id
        )
        SELECT COALESCE(SUM(r.cents), 0)
        FROM readings AS r
        JOIN places AS p ON p.entity_id = r.entity_id
        WHERE r.code IN ('F', 'R') AND r.quantity > p.place_count
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` over the visible rows."""
    if type(domain) is not int or type(index) is not int or (domain, index) not in QUERIES:
        raise ValueError(f"unknown question: domain {domain!r}, index {index!r}")
    if domain == 88:
        parents, details = visible
    else:
        (details,) = visible
        parents = None
    table = DETAIL_TABLES[domain]
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(f"CREATE TABLE {table} ({DETAIL_COLUMNS})")
        connection.executemany(
            f"INSERT INTO {table} VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:8], 1 if row[8] else 0) for row in details if row[7] in PLACES[domain]],
        )
        if parents is not None:
            connection.execute(f"CREATE TABLE lofts ({PARENT_COLUMNS})")
            connection.executemany(
                "INSERT INTO lofts VALUES (?, ?, ?, ?)",
                [tuple(row) for row in parents if row[3] in FEDERATIONS_88],
            )
        (value,) = connection.execute(QUERIES[(domain, index)]).fetchone()
    finally:
        connection.close()
    if type(value) is not int:
        raise ValueError(f"question {domain}/{index} gave a non-integer result: {value!r}")
    return value
