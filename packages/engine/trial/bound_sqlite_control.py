"""Offline control for bound-questions.json, using only the supplied visible fixture rows."""

import sqlite3
from contextlib import closing

_TABLES = {
    51: (
        (
            "treatments",
            "treatment_id, batch_id, treatment_day, process, metres, cents, note, house, has_hold",
        ),
    ),
    52: (
        ("orders", "order_id, request_day, authorised, region"),
        (
            "operations",
            "operation_id, order_id, operation_day, outcome, minutes, charge, note, workshop, undocumented",
        ),
    ),
    53: (
        (
            "checks",
            "check_id, station_id, check_day, diagnosis, readings, adjustment, note, network, exact_hold",
        ),
    ),
}

_QUERIES = {
    (51, 0): """
        SELECT COALESCE(SUM(metres), 0)
        FROM treatments
        WHERE house IN ('Lichen', 'Flax') AND has_hold = 1 AND metres >= 10
    """,
    (51, 1): """
        SELECT COUNT(*) FROM (
            SELECT batch_id FROM treatments
            GROUP BY batch_id
            HAVING COUNT(*) FILTER (WHERE process = 'R')
                 > COUNT(*) FILTER (WHERE process = 'B')
        )
    """,
    (51, 2): """
        SELECT COALESCE(SUM(t.cents), 0)
        FROM treatments AS t
        WHERE NOT EXISTS (
            SELECT 1 FROM treatments AS later
            WHERE later.batch_id = t.batch_id AND later.treatment_day > t.treatment_day
        )
    """,
    (52, 0): """
        SELECT COALESCE(SUM(authorised), 0) FROM orders
        WHERE region IN ('Basin', 'Heath')
    """,
    (52, 1): """
        SELECT COALESCE(SUM(minutes), 0) FROM operations
        WHERE outcome = 'C' AND workshop = 'Pulley'
          AND order_id IN (SELECT order_id FROM orders WHERE region IN ('Iron Valley', 'Orchard'))
    """,
    (52, 2): None,  # Neither relation records travel distance.
    (53, 0): """
        SELECT COALESCE(SUM(readings), 0) FROM checks
        WHERE network IN ('Marsh', 'Ridge') AND diagnosis IN ('D', 'L')
    """,
    (53, 1): """
        SELECT COUNT(DISTINCT station_id) FROM (
            SELECT station_id, check_day FROM checks WHERE diagnosis = 'W'
            INTERSECT
            SELECT station_id, check_day FROM checks WHERE diagnosis = 'E'
        )
    """,
    (53, 2): """
        SELECT COUNT(*) FROM (
            SELECT station_id FROM checks
            GROUP BY station_id HAVING SUM(adjustment) > 5000
        )
    """,
}


def expected(d: int, i: int, rows: tuple[list[tuple], ...]) -> int | None:
    """Evaluate one registered question. Empty aggregates are zero."""
    query = _QUERIES[d, i]
    if query is None:
        return None
    with closing(sqlite3.connect(":memory:")) as db:
        for (table, columns), records in zip(_TABLES[d], rows, strict=True):
            db.execute(f"CREATE TABLE {table} ({columns})")
            placeholders = ", ".join("?" for _ in columns.split(","))
            db.executemany(f"INSERT INTO {table} VALUES ({placeholders})", records)
        (result,) = db.execute(query).fetchone()
        return result
