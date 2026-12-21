"""SQLite answers for the synthetic release. Use the supplied note flags."""

import sqlite3

# Tables are listed in input order. Repeated events remain separate rows.
_TABLES = {
    51: (
        (
            """CREATE TABLE treatments (
                treatment_id INTEGER, batch_id INTEGER, treatment_day TEXT,
                process_code TEXT, fabric_metres INTEGER, dye_cost_cents INTEGER,
                colour_note TEXT, dye_house TEXT, hold_instruction INTEGER
            )""",
            "INSERT INTO treatments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
    52: (
        (
            """CREATE TABLE orders (
                work_order_id INTEGER, request_day TEXT,
                authorised_cents INTEGER, service_region TEXT
            )""",
            "INSERT INTO orders VALUES (?, ?, ?, ?)",
        ),
        (
            """CREATE TABLE operations (
                operation_id INTEGER, work_order_id INTEGER, operation_day TEXT,
                outcome_code TEXT, labour_minutes INTEGER, charge_cents INTEGER,
                technician_note TEXT, workshop TEXT, undocumented INTEGER
            )""",
            "INSERT INTO operations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
    53: (
        (
            """CREATE TABLE checks (
                check_id INTEGER, station_id INTEGER, check_day TEXT,
                diagnosis_code TEXT, reading_count INTEGER, adjustment_cents INTEGER,
                observer_note TEXT, network_name TEXT, exact_hold INTEGER
            )""",
            "INSERT INTO checks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ),
    ),
}


_QUERIES = {
    (51, 0): """
        SELECT COALESCE(SUM(fabric_metres), 0)
        FROM treatments
        WHERE process_code = 'B' AND dye_house IN ('Amber', 'Lichen')
          AND hold_instruction = 1 AND dye_cost_cents > 0
    """,
    (51, 1): """
        SELECT COUNT(*)
        FROM (
            SELECT batch_id
            FROM treatments
            WHERE process_code = 'R' AND dye_house IN ('Lichen', 'Flax')
            GROUP BY batch_id
            HAVING SUM(dye_house = 'Lichen') > SUM(dye_house = 'Flax')
        )
    """,
    (51, 2): """
        WITH scours AS (
            SELECT batch_id, MIN(treatment_day) AS first_scour
            FROM treatments
            WHERE dye_house = 'Amber' AND process_code = 'S'
            GROUP BY batch_id
        ), spans AS (
            SELECT batch_id, first_scour, MIN(treatment_day) AS first_tint
            FROM scours JOIN treatments USING (batch_id)
            WHERE dye_house = 'Amber' AND process_code = 'T'
              AND treatment_day > first_scour
            GROUP BY batch_id, first_scour
        )
        SELECT COALESCE(SUM(CAST(julianday(first_tint) - julianday(first_scour)
                                 AS INTEGER)), 0)
        FROM spans
    """,
    (51, 3): """
        WITH selected AS (
            SELECT * FROM treatments WHERE dye_house IN ('Madder', 'Flax')
        ), held AS (
            SELECT batch_id, MAX(treatment_day) AS last_tint
            FROM selected
            WHERE process_code = 'T' AND hold_instruction = 1
            GROUP BY batch_id
        ), spans AS (
            SELECT batch_id, last_tint, MIN(treatment_day) AS first_fix
            FROM held JOIN selected USING (batch_id)
            WHERE process_code = 'X' AND treatment_day > last_tint
            GROUP BY batch_id, last_tint
        ), costs AS (
            SELECT batch_id, SUM(dye_cost_cents) AS interval_cost
            FROM spans JOIN selected USING (batch_id)
            WHERE treatment_day BETWEEN last_tint AND first_fix
            GROUP BY batch_id
            HAVING MAX(process_code = 'R' AND dye_house = 'Madder') = 1
               AND MAX(process_code = 'R' AND dye_house = 'Flax') = 1
        )
        SELECT COALESCE(SUM(interval_cost), 0)
        FROM costs WHERE interval_cost > 0
    """,
    (52, 0): """
        SELECT COALESCE(SUM(charge_cents), 0)
        FROM orders JOIN operations USING (work_order_id)
        WHERE service_region IN ('Basin', 'Heath') AND workshop = 'Pulley'
          AND outcome_code = 'C' AND labour_minutes >= 45 AND undocumented = 1
    """,
    (52, 1): """
        SELECT COUNT(*)
        FROM (
            SELECT work_order_id
            FROM orders JOIN operations USING (work_order_id)
            WHERE service_region = 'Iron Valley'
            GROUP BY work_order_id
            HAVING COUNT(DISTINCT CASE WHEN outcome_code = 'C' THEN workshop END)
                 > COUNT(DISTINCT CASE WHEN outcome_code = 'K' THEN workshop END)
        )
    """,
    (52, 2): """
        WITH first_service AS (
            SELECT work_order_id, MIN(operation_day) AS first_day
            FROM operations WHERE workshop = 'Spindle'
            GROUP BY work_order_id
        )
        SELECT COALESCE(SUM(CAST(julianday(first_day) - julianday(request_day)
                                 AS INTEGER)), 0)
        FROM orders JOIN first_service USING (work_order_id)
        WHERE service_region = 'Orchard'
    """,
    (52, 3): """
        WITH daily AS (
            SELECT work_order_id, operation_day, SUM(charge_cents) AS charges,
                   MAX(outcome_code = 'C') AS completed,
                   MAX(outcome_code IN ('P', 'K')) AS paused_or_cancelled
            FROM operations
            WHERE workshop IN ('Pulley', 'Piston')
            GROUP BY work_order_id, operation_day
        ), latest AS (
            SELECT work_order_id, MAX(operation_day) AS operation_day
            FROM daily
            GROUP BY work_order_id
            HAVING COUNT(*) >= 2
        )
        SELECT COALESCE(SUM(authorised_cents - charges), 0)
        FROM latest JOIN daily USING (work_order_id, operation_day)
        JOIN orders USING (work_order_id)
        WHERE service_region IN ('Basin', 'Orchard')
          AND completed = 1 AND paused_or_cancelled = 0
    """,
    (53, 0): """
        SELECT COALESCE(SUM(reading_count), 0)
        FROM checks
        WHERE network_name IN ('Dune', 'Estuary') AND diagnosis_code IN ('D', 'L')
          AND reading_count >= 12 AND adjustment_cents < 0
    """,
    (53, 1): """
        SELECT COUNT(DISTINCT station_id)
        FROM (
            SELECT station_id, check_day
            FROM checks
            WHERE network_name = 'Marsh' AND diagnosis_code IN ('V', 'E')
            GROUP BY station_id, check_day
            HAVING COUNT(DISTINCT diagnosis_code) = 2
        )
    """,
    (53, 2): """
        SELECT COALESCE(CAST(julianday(MAX(check_day)) - julianday(MIN(check_day))
                             AS INTEGER), 0)
        FROM checks
        WHERE network_name = 'Ridge' AND diagnosis_code = 'W'
    """,
    (53, 3): """
        WITH daily AS (
            SELECT station_id, check_day, MAX(exact_hold) AS held,
                   MAX(diagnosis_code = 'V') AS passed,
                   SUM(adjustment_cents) AS adjustment
            FROM checks
            WHERE network_name IN ('Prairie', 'Dune')
            GROUP BY station_id, check_day
        ), holds AS (
            SELECT station_id, MIN(check_day) AS first_hold
            FROM daily WHERE held = 1
            GROUP BY station_id
        ), next_pass AS (
            SELECT station_id, MIN(check_day) AS check_day
            FROM holds JOIN daily USING (station_id)
            WHERE passed = 1 AND check_day > first_hold
            GROUP BY station_id
        )
        SELECT COALESCE(SUM(adjustment), 0)
        FROM next_pass JOIN daily USING (station_id, check_day)
        WHERE adjustment < 0
    """,
}


def answer(d: int, i: int, rows: tuple) -> int:
    """Return one integer or raise ValueError for unsupported questions."""
    if type(d) is not int or type(i) is not int or (d, i) not in _QUERIES:
        raise ValueError(f"Unsupported domain or question index ({d}, {i})")
    tables = _TABLES[d]
    if len(rows) != len(tables):
        raise ValueError(f"Expected {len(tables)} input tables for domain {d}")
    db = sqlite3.connect(":memory:")
    try:
        for (create, insert), records in zip(tables, rows, strict=True):
            db.execute(create)
            db.executemany(insert, records)
        return db.execute(_QUERIES[d, i]).fetchone()[0]
    finally:
        db.close()
