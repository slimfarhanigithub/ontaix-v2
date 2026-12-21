"""Independent SQLite answers for the five-way trial's scoped fixture rows."""

import sqlite3
from contextlib import closing

_TABLES = {
    38: (
        (
            """CREATE TABLE kiln_steps (
                step_id INTEGER PRIMARY KEY, lot_id, step_day, stage_code, tile_count,
                variance_cents, log_text, kiln, blank_log
            )""",
            "INSERT INTO kiln_steps VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
    39: (
        (
            """CREATE TABLE consignments (
                consignment_id INTEGER PRIMARY KEY, booking_day, retainer_cents, district
            )""",
            "INSERT INTO consignments VALUES (?, ?, ?, ?)",
        ),
        (
            """CREATE TABLE consignment_entries (
                entry_id INTEGER PRIMARY KEY, consignment_id, entry_day, action_code,
                crate_count, toll_cents, seal_note, quay, hold_line
            )""",
            "INSERT INTO consignment_entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
    40: (
        (
            """CREATE TABLE rental_sessions (
                session_id INTEGER PRIMARY KEY, bike_id, session_day, category_code,
                duration_minutes, balance_cents, rider_note, station, hold_marker
            )""",
            "INSERT INTO rental_sessions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
}

_QUERIES = {
    (38, 0): """
        SELECT COALESCE(SUM(tile_count), 0)
        FROM kiln_steps
        WHERE kiln IN ('Violet', 'Snow') AND blank_log AND stage_code IN ('F', 'G')
    """,
    (38, 1): """
        SELECT COUNT(*) FROM (
            SELECT lot_id FROM kiln_steps
            GROUP BY lot_id HAVING COUNT(DISTINCT kiln) >= 2
        )
    """,
    (38, 2): """
        WITH work AS (
            SELECT stage_code, tile_count, step_day,
                   MAX(step_day) OVER (PARTITION BY lot_id) AS last_day
            FROM kiln_steps
            WHERE kiln IN ('Alto', 'Indigo')
        )
        SELECT COALESCE(SUM(tile_count), 0)
        FROM work WHERE step_day = last_day AND stage_code IN ('R', 'W')
    """,
    (38, 3): """
        SELECT COALESCE(SUM(variance_cents) FILTER (WHERE stage_code = 'F'), 0)
             - COALESCE(SUM(variance_cents) FILTER (WHERE stage_code = 'D'), 0)
        FROM kiln_steps
    """,
    (39, 0): """
        SELECT COALESCE(SUM(toll_cents), 0)
        FROM consignment_entries JOIN consignments USING (consignment_id)
        WHERE quay = 'Spruce' AND district IN ('Canal', 'North Shore')
    """,
    (39, 1): """
        SELECT COUNT(*) FROM consignments AS c
        WHERE NOT EXISTS (
            SELECT 1 FROM consignment_entries AS e WHERE e.consignment_id = c.consignment_id
        )
    """,
    (39, 2): """
        SELECT COALESCE(SUM(retainer_cents), 0) FROM consignments
        WHERE consignment_id IN (
            SELECT consignment_id FROM consignment_entries GROUP BY consignment_id
            HAVING SUM(CASE WHEN action_code = 'L' THEN crate_count ELSE 0 END)
                 > SUM(CASE WHEN action_code = 'R' THEN crate_count ELSE 0 END)
        )
    """,
    (39, 3): """
        SELECT COUNT(DISTINCT consignment_id)
        FROM consignment_entries JOIN consignments USING (consignment_id)
        WHERE hold_line AND entry_day > booking_day
    """,
    (40, 0): """
        SELECT COALESCE(SUM(duration_minutes), 0)
        FROM rental_sessions
        WHERE station = 'Old Mill' AND category_code = 'H' AND NOT hold_marker
    """,
    (40, 1): """
        SELECT COUNT(DISTINCT bike_id)
        FROM rental_sessions AS s JOIN rental_sessions AS t USING (bike_id, session_day)
        WHERE s.category_code = 'S' AND t.category_code = 'T'
    """,
    (40, 2): """
        WITH hires AS (
            SELECT balance_cents, ROW_NUMBER() OVER (
                PARTITION BY bike_id ORDER BY duration_minutes DESC, session_day, session_id
            ) AS position
            FROM rental_sessions WHERE category_code = 'H'
        )
        SELECT COALESCE(SUM(balance_cents), 0) FROM hires WHERE position = 1
    """,
    (40, 3): """
        SELECT COALESCE(MAX(minutes), 0) FROM (
            SELECT SUM(duration_minutes) AS minutes
            FROM rental_sessions GROUP BY station, session_day
        )
    """,
}


def answer(d: int, i: int, rows: tuple) -> int:
    """Evaluate one numerical request on the supplied tables in fixture order."""
    if (d, i) not in _QUERIES:
        raise ValueError(f"No numerical question for domain {d}, index {i}")
    with closing(sqlite3.connect(":memory:")) as db:
        for (create, insert), records in zip(_TABLES[d], rows, strict=True):
            db.execute(create)
            db.executemany(insert, records)
        [(value,)] = db.execute(_QUERIES[d, i])
        if type(value) is not int:
            raise TypeError("Expected one integer from SQLite")
        return value
