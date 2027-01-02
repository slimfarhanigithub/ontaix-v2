"""Independent SQLite reference for the numeric questions on visible rows."""

import sqlite3
from contextlib import closing

# Tables follow the input column order. SQLite retains the native types of
# bound values. The last column of each detail table is a supplied predicate.
_TABLES = {
    51: (
        (
            "treatments",
            """treatment_id, batch_id, treatment_day, process_code,
                          fabric_metres, dye_cost_cents, colour_note, dye_house,
                          hold_instruction""",
        ),
    ),
    52: (
        (
            "orders",
            """work_order_id INTEGER PRIMARY KEY, request_day,
                      authorised_cents, service_region""",
        ),
        (
            "operations",
            """operation_id, work_order_id, operation_day, outcome_code,
                          labour_minutes, charge_cents, technician_note, workshop,
                          undocumented""",
        ),
    ),
    53: (
        (
            "checks",
            """check_id, station_id, check_day, diagnosis_code,
                      reading_count, adjustment_cents, observer_note,
                      network_name, exact_hold""",
        ),
    ),
}


_QUERIES = {
    (51, 0): """
        SELECT COALESCE(SUM(dye_cost_cents), 0)
        FROM treatments
        WHERE process_code IN ('T', 'X') AND dye_house IN ('Amber', 'Flax')
          AND fabric_metres >= 40 AND NOT hold_instruction
    """,
    (51, 1): """
        SELECT COUNT(*) FROM (
            SELECT batch_id FROM treatments
            GROUP BY batch_id
            HAVING COUNT(DISTINCT CASE WHEN process_code = 'R' THEN dye_house END)
                 > COUNT(DISTINCT CASE WHEN process_code = 'B' THEN dye_house END)
        )
    """,
    (51, 2): """
        WITH first_tints AS (
            SELECT batch_id, MIN(treatment_day) AS tinted
            FROM treatments WHERE process_code = 'T'
            GROUP BY batch_id
        ), following_days AS (
            -- A rinse blocking the earliest later fix blocks every later fix.
            SELECT batch_id, tinted,
                   MIN(CASE WHEN process_code = 'X' THEN treatment_day END) AS fixed,
                   MIN(CASE WHEN process_code = 'R' THEN treatment_day END) AS rinsed
            FROM first_tints JOIN treatments USING (batch_id)
            WHERE treatment_day > tinted
            GROUP BY batch_id, tinted
        )
        SELECT COUNT(*) FROM following_days
        WHERE julianday(fixed) - julianday(tinted) BETWEEN 1 AND 7
          AND (rinsed IS NULL OR rinsed >= fixed)
    """,
    (51, 3): """
        WITH tinted AS (
            SELECT batch_id, dye_house, SUM(fabric_metres) AS metres,
                   MIN(treatment_day) AS first_day
            FROM treatments WHERE process_code = 'T'
            GROUP BY batch_id, dye_house
        ), ranked AS (
            SELECT *, ROW_NUMBER() OVER places AS place,
                   LEAD(metres) OVER places AS next_metres
            FROM tinted
            WINDOW places AS (PARTITION BY batch_id ORDER BY metres DESC)
        )
        SELECT COALESCE(SUM(dye_cost_cents), 0)
        FROM ranked JOIN treatments USING (batch_id, dye_house)
        WHERE place = 1 AND (next_metres IS NULL OR metres > next_metres)
          AND julianday(treatment_day) - julianday(first_day) BETWEEN 0 AND 6
    """,
    (52, 0): """
        SELECT COALESCE(SUM(labour_minutes), 0)
        FROM operations JOIN orders USING (work_order_id)
        WHERE service_region IN ('Basin', 'Heath') AND authorised_cents > 0
          AND workshop IN ('Spindle', 'Pulley') AND outcome_code = 'C'
          AND operation_day >= request_day AND charge_cents > 0
    """,
    (52, 1): """
        SELECT COUNT(*) FROM (
            SELECT work_order_id FROM operations JOIN orders USING (work_order_id)
            WHERE service_region IN ('Iron Valley', 'Orchard')
            GROUP BY work_order_id
            HAVING COUNT(DISTINCT CASE WHEN outcome_code = 'C' THEN workshop END)
                 > COUNT(DISTINCT CASE WHEN outcome_code = 'K' THEN workshop END)
        )
    """,
    (52, 2): """
        SELECT COUNT(*) FROM (
            SELECT work_order_id FROM operations JOIN orders USING (work_order_id)
            WHERE operation_day >= request_day
            GROUP BY work_order_id
            HAVING MIN(CASE WHEN outcome_code IN ('A', 'P') THEN operation_day END)
                 < MIN(CASE WHEN outcome_code = 'C' THEN operation_day END)
        )
    """,
    (52, 3): """
        WITH participating AS (
            SELECT work_order_id, workshop, SUM(labour_minutes) AS minutes,
                   SUM(outcome_code = 'C') AS completions,
                   MAX(undocumented) AS has_gap, SUM(charge_cents) AS net
            FROM operations JOIN orders USING (work_order_id)
            WHERE operation_day >= request_day
            GROUP BY work_order_id, workshop
        ), ranked AS (
            SELECT *, ROW_NUMBER() OVER (
                       PARTITION BY work_order_id
                       ORDER BY minutes DESC, completions DESC, workshop ASC
                   ) AS place,
                   SUM(net) OVER (PARTITION BY work_order_id) AS order_net
            FROM participating
        )
        SELECT COALESCE(SUM(order_net - net), 0)
        FROM ranked WHERE place = 1 AND has_gap
    """,
    (53, 0): """
        SELECT COALESCE(SUM(reading_count), 0)
        FROM checks
        WHERE network_name IN ('Marsh', 'Estuary') AND diagnosis_code IN ('D', 'L')
          AND adjustment_cents < 0 AND NOT exact_hold
    """,
    (53, 1): """
        WITH diagnoses AS (
            SELECT station_id,
                   COUNT(DISTINCT CASE WHEN diagnosis_code = 'D' THEN check_day END) AS drift,
                   COUNT(DISTINCT CASE WHEN diagnosis_code = 'E' THEN check_day END) AS faults
            FROM checks GROUP BY station_id
        )
        SELECT COUNT(*) FROM diagnoses WHERE faults > 0 AND drift > faults
    """,
    (53, 2): """
        WITH days AS (
            SELECT station_id, check_day, SUM(diagnosis_code = 'W') AS leaks,
                   MIN(diagnosis_code = 'V') AS all_passed
            FROM checks GROUP BY station_id, check_day
        ), following AS (
            SELECT *, LEAD(check_day) OVER visits AS next_day,
                   LEAD(all_passed) OVER visits AS next_passed
            FROM days
            WINDOW visits AS (PARTITION BY station_id ORDER BY check_day)
        )
        SELECT COALESCE(SUM(leaks), 0) FROM following
        WHERE next_passed AND julianday(next_day) - julianday(check_day) BETWEEN 1 AND 7
    """,
    (53, 3): """
        WITH days AS (
            SELECT network_name, station_id, check_day,
                   ABS(SUM(adjustment_cents)) AS magnitude,
                   SUM(reading_count) AS readings
            FROM checks GROUP BY network_name, station_id, check_day
        ), history AS (
            SELECT *, ROW_NUMBER() OVER recent AS recency,
                   LEAD(readings) OVER recent AS prior_readings
            FROM days
            WINDOW recent AS (PARTITION BY network_name, station_id ORDER BY check_day DESC)
        ), ranked AS (
            SELECT *, ROW_NUMBER() OVER places AS place,
                   LEAD(magnitude) OVER places AS next_magnitude
            FROM history WHERE recency = 1 AND prior_readings IS NOT NULL
            WINDOW places AS (PARTITION BY network_name ORDER BY magnitude DESC)
        )
        SELECT COALESCE(SUM(prior_readings), 0) FROM ranked
        WHERE place = 1 AND (next_magnitude IS NULL OR magnitude > next_magnitude)
    """,
}


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate one question in a fresh database populated only from visible."""
    if type(d) is not int or type(i) is not int or (d, i) not in _QUERIES:
        raise ValueError(f"Unknown numeric question ({d}, {i})")
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA temp_store = MEMORY")
        for (table, columns), rows in zip(_TABLES[d], visible, strict=True):
            db.execute(f"CREATE TABLE {table} ({columns})")
            marks = ", ".join("?" for _ in columns.split(","))
            db.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
        return db.execute(_QUERIES[d, i]).fetchone()[0]
