"""Compute entity-level reference answers from already scoped trial populations."""

import sqlite3
from contextlib import closing

_SELECT_ONE = """
    WITH ranked AS (
        SELECT cents, ROW_NUMBER() OVER (
            PARTITION BY entity_id
            ORDER BY quantity {direction}, detail_day, detail_id
        ) AS position
        FROM detail WHERE status = ?
    )
    SELECT COALESCE(SUM(cents), 0) FROM ranked WHERE position = 1
"""

_FLAGGED = """
    SELECT COUNT(DISTINCT entity_id)
    FROM parent JOIN detail USING (entity_id)
    WHERE flagged AND detail_day {comparison} parent_day
"""

_PARENT_QUERIES = {
    "before": _FLAGGED.format(comparison="<"),
    "after": _FLAGGED.format(comparison=">"),
    "same": _FLAGGED.format(comparison="="),
    "empty": """
        SELECT COUNT(*) FROM parent
        WHERE NOT EXISTS (SELECT 1 FROM detail WHERE detail.entity_id = parent.entity_id)
    """,
}

_QUERIES = {
    **_PARENT_QUERIES,
    "max": _SELECT_ONE.format(direction="DESC"),
    "min": _SELECT_ONE.format(direction="ASC"),
    "places": """
        SELECT COUNT(*) FROM (
            SELECT entity_id FROM detail
            GROUP BY entity_id HAVING COUNT(DISTINCT location) >= 2
        )
    """,
    "peak": """
        SELECT COALESCE(MAX(daily_total), 0) FROM (
            SELECT SUM(quantity) AS daily_total FROM detail GROUP BY location, detail_day
        )
    """,
}


def answer(rows: tuple, op: str, code: str | None = None) -> int:
    """Use a fresh in-memory database for each visible population and operation."""
    if op not in _QUERIES:
        raise ValueError(f"Unknown operation {op!r}")
    if len(rows) not in (1, 2) or (op in _PARENT_QUERIES and len(rows) != 2):
        raise ValueError(f"Unexpected table count for {op!r}")
    filtered = op in ("min", "max")
    if filtered and code is None:
        raise ValueError(f"Missing status code for {op!r}")

    with closing(sqlite3.connect(":memory:")) as db:
        if op in _PARENT_QUERIES:
            db.execute("CREATE TABLE parent (entity_id INTEGER PRIMARY KEY, parent_day, amount, region)")
            db.executemany("INSERT INTO parent VALUES (?, ?, ?, ?)", rows[0])
        db.execute(
            """CREATE TABLE detail (
                detail_id INTEGER PRIMARY KEY, entity_id, detail_day, status, quantity,
                cents, note, location, flagged
            )"""
        )
        db.executemany("INSERT INTO detail VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows[-1])
        [(value,)] = db.execute(_QUERIES[op], (code,) if filtered else ())
        if type(value) is not int:
            raise TypeError("Expected one integer from SQLite")
        return value
