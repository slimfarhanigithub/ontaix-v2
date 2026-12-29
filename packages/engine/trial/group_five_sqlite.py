"""SQLite answers to the group-five integer questions on prefiltered rows."""

import sqlite3
from contextlib import closing
from typing import Any, cast


class _ExactSum:
    """Keep the accumulator in Python and return decimal text across SQLite's int64 boundary."""

    def __init__(self):
        self.total = 0

    def step(self, value):
        if value is not None:
            self.total += value

    def finalize(self):
        return str(self.total)


def _integer_order(left, right):
    a, b = int(left), int(right)
    return (a > b) - (a < b)


_TABLES = {
    38: (
        (
            "kiln_steps",
            "step_id, lot_id, step_day, stage_code, tile_count, variance_cents, log_text, kiln, blank_log",
        ),
    ),
    39: (
        ("consignments", "consignment_id, booking_day, retainer_cents, district"),
        (
            "consignment_entries",
            "entry_id, consignment_id, entry_day, action_code, "
            "crate_count, toll_cents, seal_note, quay, hold_line",
        ),
    ),
    40: (
        (
            "rental_sessions",
            "session_id, bike_id, session_day, category_code, "
            "duration_minutes, balance_cents, rider_note, station, hold_marker",
        ),
    ),
}


_QUERIES = {
    (38, 0): """
        SELECT exact_sum(tile_count)
        FROM kiln_steps
        WHERE stage_code IN ('F', 'G') AND kiln = 'Indigo'
          AND blank_log AND variance_cents < 0
    """,
    (38, 1): """
        SELECT count(DISTINCT lot_id) FROM (
            SELECT lot_id, step_day
            FROM kiln_steps
            WHERE stage_code = 'G'
            GROUP BY lot_id, step_day
            HAVING count(DISTINCT kiln) >= 2
        )
    """,
    (38, 2): """
        SELECT count(*) FROM (
            SELECT kiln, step_day
            FROM kiln_steps
            WHERE stage_code IN ('F', 'D')
            GROUP BY kiln, step_day
            HAVING exact_sum(CASE WHEN stage_code = 'F' THEN tile_count ELSE 0 END)
                       COLLATE integer_order
                 > exact_sum(CASE WHEN stage_code = 'D' THEN tile_count ELSE 0 END)
        )
    """,
    (38, 3): """
        WITH rejections AS (
            SELECT lot_id, min(step_day) AS rejected_on
            FROM kiln_steps
            WHERE stage_code = 'R'
            GROUP BY lot_id
        ), first_rework AS (
            SELECT lot_id, min(step_day) AS step_day
            FROM kiln_steps JOIN rejections USING (lot_id)
            WHERE stage_code = 'W' AND step_day > rejected_on
            GROUP BY lot_id
        )
        SELECT exact_sum(variance_cents)
        FROM kiln_steps JOIN first_rework USING (lot_id, step_day)
        WHERE stage_code = 'W'
    """,
    (39, 0): """
        SELECT exact_sum(toll_cents)
        FROM consignment_entries JOIN consignments USING (consignment_id)
        WHERE action_code = 'L' AND quay IN ('Sable', 'Thistle')
          AND NOT hold_line AND entry_day = booking_day
    """,
    (39, 1): """
        SELECT count(*) FROM (
            SELECT consignment_id
            FROM consignment_entries
            WHERE action_code = 'I' AND quay IN ('Spruce', 'Sable')
            GROUP BY consignment_id
            HAVING count(DISTINCT quay) = 2
               AND exact_sum(crate_count) FILTER (WHERE quay = 'Spruce') COLLATE integer_order
                 > exact_sum(crate_count) FILTER (WHERE quay = 'Sable')
        )
    """,
    (39, 2): """
        WITH qualifying_quays AS (
            SELECT entry_day, quay
            FROM consignment_entries
            WHERE action_code IN ('A', 'R')
            GROUP BY entry_day, quay
            HAVING count(DISTINCT action_code) = 2
        )
        SELECT count(*) FROM (
            SELECT entry_day FROM qualifying_quays
            GROUP BY entry_day HAVING count(*) >= 2
        )
    """,
    (39, 3): """
        WITH holds AS (
            SELECT consignment_id, min(entry_day) AS held_on
            FROM consignment_entries
            WHERE hold_line
            GROUP BY consignment_id
        ), releases AS (
            SELECT consignment_id, entry_day, exact_sum(crate_count) AS crates,
                   row_number() OVER (PARTITION BY consignment_id ORDER BY entry_day) AS seq
            FROM consignment_entries JOIN holds USING (consignment_id)
            WHERE action_code = 'R' AND entry_day > held_on
            GROUP BY consignment_id, entry_day
        )
        SELECT exact_sum(retainer_cents)
        FROM consignments JOIN releases USING (consignment_id)
        WHERE district IN ('Delta', 'North Shore') AND seq = 1
          AND crates COLLATE integer_order >= '10'
    """,
    (40, 0): """
        SELECT exact_sum(duration_minutes)
        FROM rental_sessions
        WHERE category_code = 'H' AND station IN ('Old Mill', 'Park')
          AND duration_minutes >= 20 AND balance_cents > 0 AND NOT hold_marker
    """,
    (40, 1): """
        SELECT count(DISTINCT bike_id) FROM (
            SELECT bike_id, session_day
            FROM rental_sessions
            WHERE category_code IN ('H', 'S')
            GROUP BY bike_id, session_day
            HAVING count(DISTINCT category_code) = 2
        )
    """,
    (40, 2): """
        SELECT count(*) FROM (
            SELECT station, session_day
            FROM rental_sessions
            GROUP BY station, session_day
            HAVING exact_sum(balance_cents) COLLATE integer_order < '0'
               AND count(*) FILTER (WHERE category_code = 'H' AND balance_cents > 0) > 0
        )
    """,
    (40, 3): """
        WITH ranked AS (
            SELECT bike_id, station,
                   rank() OVER (
                       PARTITION BY bike_id
                       ORDER BY exact_sum(duration_minutes) COLLATE integer_order DESC
                   ) AS place
            FROM rental_sessions
            WHERE category_code = 'H'
            GROUP BY bike_id, station
        ), winners AS (
            SELECT bike_id, min(station) AS station
            FROM ranked
            WHERE place = 1
            GROUP BY bike_id HAVING count(*) = 1
        )
        SELECT count(DISTINCT r.bike_id)
        FROM rental_sessions AS r
        JOIN winners USING (bike_id, station)
        JOIN rental_sessions AS h ON h.bike_id = r.bike_id AND h.session_day = r.session_day
        WHERE r.category_code = 'R' AND h.category_code = 'H' AND h.station <> r.station
    """,
}


def answer(d: int, i: int, visible: tuple) -> int:
    """Load authorized tables in release order and return one scalar answer."""
    if (d, i) not in _QUERIES:
        raise ValueError(f"Unsupported question {(d, i)}")
    with closing(sqlite3.connect(":memory:")) as db:
        # The local stub only admits integer finalizers. SQLite also accepts decimal text.
        db.create_aggregate("exact_sum", 1, cast(Any, _ExactSum))
        db.create_collation("integer_order", _integer_order)
        for (table, columns), rows in zip(_TABLES[d], visible, strict=True):
            db.execute(f"CREATE TABLE {table} ({columns})")
            params = ", ".join("?" for _ in columns.split(","))
            db.executemany(f"INSERT INTO {table} VALUES ({params})", rows)
        (result,) = db.execute(_QUERIES[d, i]).fetchone()
        return 0 if result is None else int(result)
