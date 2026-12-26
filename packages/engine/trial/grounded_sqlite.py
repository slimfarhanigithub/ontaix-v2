"""In-memory SQLite reference for the numeric fabric, maintenance and instrument questions."""

import sqlite3
from contextlib import closing

_TABLES = {
    51: (
        (
            """
            CREATE TABLE treatments (
                treatment_id INTEGER, batch_id INTEGER, treatment_day TEXT, process_code TEXT,
                fabric_metres INTEGER, dye_cost_cents INTEGER, colour_note TEXT, dye_house TEXT,
                hold_instruction INTEGER
            )
            """,
            "INSERT INTO treatments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
    52: (
        (
            """
            CREATE TABLE work_orders (
                work_order_id INTEGER, request_day TEXT, authorised_cents INTEGER, service_region TEXT
            )
            """,
            "INSERT INTO work_orders VALUES (?, ?, ?, ?)",
        ),
        (
            """
            CREATE TABLE operations (
                operation_id INTEGER, work_order_id INTEGER, operation_day TEXT, outcome_code TEXT,
                labour_minutes INTEGER, charge_cents INTEGER, technician_note TEXT, workshop TEXT,
                undocumented INTEGER
            )
            """,
            "INSERT INTO operations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
    53: (
        (
            """
            CREATE TABLE checks (
                check_id INTEGER, station_id INTEGER, check_day TEXT, diagnosis_code TEXT,
                reading_count INTEGER, adjustment_cents INTEGER, observer_note TEXT, network_name TEXT,
                exact_hold INTEGER
            )
            """,
            "INSERT INTO checks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
}


_QUERIES = {
    (51, 0): """
        SELECT COALESCE(SUM(dye_cost_cents), 0)
        FROM treatments
        WHERE process_code = 'T'
          AND dye_house IN ('Amber', 'Lichen')
          AND fabric_metres >= 120
          AND hold_instruction = 0
    """,
    (51, 1): """
        WITH totals AS (
            SELECT batch_id,
                   SUM(fabric_metres) FILTER (WHERE process_code = 'B') AS bleached,
                   SUM(fabric_metres) FILTER (WHERE process_code = 'S') AS scoured
            FROM treatments
            GROUP BY batch_id
        )
        SELECT COUNT(*) FROM totals
        WHERE bleached > scoured
    """,
    (51, 2): """
        WITH last_days AS (
            SELECT batch_id,
                   MAX(treatment_day) FILTER (WHERE process_code = 'R') AS last_rinse,
                   MAX(treatment_day) FILTER (WHERE process_code = 'X') AS last_fix
            FROM treatments
            GROUP BY batch_id
        )
        SELECT COUNT(*) FROM last_days
        WHERE last_rinse > last_fix
    """,
    (51, 3): """
        WITH tinted AS (
            SELECT dye_house, substr(treatment_day, 1, 7) AS month, batch_id,
                   SUM(fabric_metres) AS metres, MAX(treatment_day) AS last_tint
            FROM treatments
            WHERE process_code = 'T'
            GROUP BY dye_house, month, batch_id
        ),
        ranked AS (
            SELECT *, RANK() OVER (PARTITION BY dye_house, month ORDER BY metres DESC) AS place
            FROM tinted
        )
        SELECT COALESCE(SUM(f.dye_cost_cents), 0)
        FROM ranked AS r
        JOIN treatments AS f ON f.dye_house = r.dye_house
                            AND substr(f.treatment_day, 1, 7) = r.month
                            AND f.batch_id = r.batch_id
        WHERE r.place = 1 AND f.process_code = 'X' AND f.treatment_day > r.last_tint
    """,
    (52, 0): """
        SELECT COALESCE(SUM(labour_minutes), 0)
        FROM work_orders JOIN operations USING (work_order_id)
        WHERE service_region IN ('Iron Valley', 'Orchard')
          AND undocumented = 1 AND outcome_code = 'C'
          AND workshop = 'Piston' AND charge_cents > 0
    """,
    (52, 1): """
        WITH totals AS (
            SELECT work_order_id,
                   SUM(CASE WHEN outcome_code = 'P' AND workshop = 'Pulley'
                            THEN labour_minutes ELSE 0 END) AS paused,
                   SUM(CASE WHEN outcome_code = 'C' AND workshop = 'Spindle'
                            THEN labour_minutes ELSE 0 END) AS completed
            FROM work_orders LEFT JOIN operations USING (work_order_id)
            WHERE service_region = 'Basin'
            GROUP BY work_order_id
        )
        SELECT COUNT(*) FROM totals
        WHERE paused > completed
    """,
    (52, 2): """
        WITH milestones AS (
            SELECT work_order_id,
                   MIN(operation_day) FILTER (WHERE outcome_code = 'K') AS first_cancelled,
                   MIN(operation_day) FILTER (WHERE outcome_code = 'C') AS first_completed
            FROM work_orders JOIN operations USING (work_order_id)
            WHERE service_region = 'Heath'
            GROUP BY work_order_id
        )
        SELECT COUNT(DISTINCT work_order_id)
        FROM milestones JOIN operations USING (work_order_id)
        WHERE outcome_code = 'A'
          AND operation_day > first_cancelled
          AND operation_day < first_completed
    """,
    (52, 3): """
        WITH eligible AS (
            SELECT service_region, work_order_id, SUM(charge_cents) - authorised_cents AS excess,
                   SUM(labour_minutes) FILTER (WHERE outcome_code = 'C') AS completed_minutes
            FROM work_orders JOIN operations USING (work_order_id)
            GROUP BY service_region, work_order_id, authorised_cents
            HAVING COUNT(DISTINCT workshop) FILTER (WHERE outcome_code = 'C') >= 2
        ),
        ranked AS (
            SELECT *, RANK() OVER (PARTITION BY service_region ORDER BY excess DESC) AS place
            FROM eligible
            WHERE excess > 0
        )
        SELECT COALESCE(SUM(completed_minutes), 0) FROM ranked
        WHERE place = 1
    """,
    (53, 0): """
        SELECT COALESCE(SUM(adjustment_cents), 0)
        FROM checks
        WHERE network_name IN ('Marsh', 'Estuary') AND diagnosis_code = 'W'
          AND reading_count >= 10 AND exact_hold = 1
    """,
    (53, 1): """
        WITH totals AS (
            SELECT station_id,
                   COUNT(*) FILTER (WHERE diagnosis_code = 'D') AS drift,
                   COUNT(*) FILTER (WHERE diagnosis_code = 'L') AS signal_loss
            FROM checks
            GROUP BY station_id
        )
        SELECT COUNT(*) FROM totals
        WHERE drift > 0 AND signal_loss > drift
    """,
    (53, 2): """
        WITH faults AS (
            SELECT station_id, MIN(check_day) AS first_fault
            FROM checks
            WHERE diagnosis_code = 'E'
            GROUP BY station_id
        )
        SELECT COUNT(DISTINCT station_id)
        FROM faults JOIN checks USING (station_id)
        WHERE diagnosis_code = 'V'
          AND check_day > first_fault
          AND date(check_day, '-7 days') <= first_fault
    """,
    (53, 3): """
        WITH eligible AS (
            SELECT network_name, station_id, SUM(reading_count) AS readings, MAX(check_day) AS last_day
            FROM checks
            GROUP BY network_name, station_id
            HAVING COUNT(DISTINCT check_day) >= 2
        ),
        ranked AS (
            SELECT *, RANK() OVER (PARTITION BY network_name ORDER BY readings DESC) AS place
            FROM eligible
        )
        SELECT COALESCE(SUM(adjustment_cents), 0)
        FROM ranked JOIN checks USING (network_name, station_id)
        WHERE place = 1 AND check_day = last_day
    """,
}


def answer(d: int, i: int, rows: tuple[list[tuple], ...]) -> int:
    """Load the supplied tables in schema order and return the single numeric result."""
    query = _QUERIES.get((d, i))
    if query is None:
        raise ValueError(f"Unsupported domain or question index: {d}, {i}")
    tables = _TABLES[d]
    if len(rows) != len(tables):
        raise ValueError(f"Expected {len(tables)} tables for domain {d}")
    with closing(sqlite3.connect(":memory:")) as db:
        for (create, insert), records in zip(tables, rows, strict=True):
            db.execute(create)
            db.executemany(insert, records)
        return db.execute(query).fetchone()[0]
