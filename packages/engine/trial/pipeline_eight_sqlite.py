"""SQLite reference answers for the fifteen questions of the fourth multistage study.

Each call loads `visible` into a fresh in-memory database and runs one SQL statement for the question.
Averages are compared by cross-multiplying sums and counts, so every comparison stays in integers.
"""

import sqlite3

_DETAIL_SCHEMA = (
    "CREATE TABLE d (id INTEGER, entity INTEGER, day TEXT, code TEXT, qty INTEGER, cents INTEGER, "
    "note TEXT, place TEXT, cond INTEGER)"
)
_PARENT_SCHEMA = "CREATE TABLE p (booking_id INTEGER, booking_day TEXT, deposit INTEGER, district TEXT)"

_QUERIES: dict[tuple[int, int], str] = {
    (54, 0): (
        "SELECT COALESCE(MAX(cents) - MIN(cents), 0) FROM d "
        "WHERE place IN ('Clover', 'Linden') AND code = 'Q' AND qty >= 6"
    ),
    (54, 1): (
        "SELECT COUNT(*) FROM ("
        " SELECT SUM(CASE WHEN place = 'Clover' THEN qty ELSE 0 END) AS sc,"
        " SUM(CASE WHEN place = 'Clover' THEN 1 ELSE 0 END) AS nc,"
        " SUM(CASE WHEN place = 'Heather' THEN qty ELSE 0 END) AS sh,"
        " SUM(CASE WHEN place = 'Heather' THEN 1 ELSE 0 END) AS nh"
        " FROM d GROUP BY entity"
        ") WHERE nc > 0 AND nh > 0 AND sc * nh > sh * nc"
    ),
    (54, 2): (
        "SELECT COALESCE(SUM(span), 0) FROM ("
        " SELECT CAST(ROUND(julianday(MAX(day)) - julianday(MIN(day))) AS INTEGER) AS span"
        " FROM d GROUP BY entity"
        ")"
    ),
    (54, 3): (
        "SELECT COUNT(*) FROM d, (SELECT SUM(qty) AS s, COUNT(*) AS n FROM d WHERE place = 'Sage') AS a "
        "WHERE d.place = 'Sage' AND a.n > 0 AND d.qty * a.n > a.s"
    ),
    (55, 0): (
        "SELECT COALESCE(SUM(deposit), 0) FROM p WHERE booking_id IN ("
        " SELECT entity FROM d WHERE code = 'S' GROUP BY entity HAVING SUM(qty) >= 100"
        ")"
    ),
    (55, 1): (
        "SELECT COUNT(*) FROM ("
        " SELECT SUM(deposit) AS s, COUNT(*) AS n FROM p"
        " WHERE district IN ('North Bank', 'Old Town', 'Riverside', 'Harbour') GROUP BY district"
        ") AS g, (SELECT SUM(deposit) AS s, COUNT(*) AS n FROM p) AS o "
        "WHERE o.n > 0 AND g.s * o.n > o.s * g.n"
    ),
    (55, 2): (
        "SELECT COUNT(*) FROM d JOIN p ON p.booking_id = d.entity "
        "WHERE d.code IN ('K', 'P', 'S', 'F') AND substr(d.day, 1, 7) = substr(p.booking_day, 1, 7)"
    ),
    (55, 3): (
        "SELECT COUNT(*) FROM d JOIN p ON p.booking_id = d.entity, ("
        " SELECT SUM(cents) AS s, COUNT(*) AS n FROM d WHERE place = 'Saffron' AND code = 'S'"
        ") AS a "
        "WHERE d.code = 'S' AND p.district = 'Harbour' AND a.n > 0 AND d.cents * a.n > a.s"
    ),
    (56, 0): (
        "SELECT COALESCE(MAX(cents), 0) FROM d "
        "WHERE place = 'Shingle' AND code <> 'X' AND qty BETWEEN 5 AND 40"
    ),
    (56, 1): (
        "SELECT COUNT(*) FROM (SELECT SUM(cents) AS t FROM d GROUP BY entity) AS v, "
        "(SELECT SUM(cents) AS s, COUNT(DISTINCT entity) AS n FROM d) AS a "
        "WHERE a.n > 0 AND v.t * a.n > a.s"
    ),
    (56, 2): (
        "SELECT COALESCE(SUM(d.cents), 0) FROM d, (SELECT MAX(day) AS r FROM d) AS m "
        "WHERE d.place = 'Saltmarsh' AND d.code <> 'X' "
        "AND d.day >= date(m.r, '-29 days') AND d.day <= m.r"
    ),
    (56, 3): (
        "SELECT COUNT(*) FROM d, (SELECT SUM(cents) AS s, COUNT(*) AS n FROM d WHERE code = 'L') AS a "
        "WHERE a.n > 0 AND d.cents * a.n > a.s"
    ),
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the whole-number answer of question `index` of business `domain` on `visible`."""
    query = _QUERIES.get((domain, index))
    if query is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    if domain == 55:
        parents, details = visible
    else:
        parents, details = [], visible[0]
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(_DETAIL_SCHEMA)
        connection.execute(_PARENT_SCHEMA)
        connection.executemany(
            "INSERT INTO d VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(*row[:8], int(row[8])) for row in details],
        )
        connection.executemany("INSERT INTO p VALUES (?, ?, ?, ?)", list(parents))
        (value,) = connection.execute(query).fetchone()
    finally:
        connection.close()
    return int(value)
