"""Whole-number answers to the twelve numeric questions of businesses 51, 52 and 53, computed in SQLite."""

from __future__ import annotations

import sqlite3
from contextlib import closing

_DETAIL_PLACEHOLDERS = "(?, ?, ?, ?, ?, ?, ?, ?, ?)"
_PARENT_PLACEHOLDERS = "(?, ?, ?, ?)"

# Per business: one (table definition, insert statement) pair per element of `visible`, in its order.
_TABLES: dict[int, tuple[tuple[str, str], ...]] = {
    51: (
        (
            """
            CREATE TABLE dye_treatments (
                treatment_id INTEGER,
                batch_id INTEGER,
                treatment_day TEXT,
                process_code TEXT,
                fabric_metres INTEGER,
                dye_cost_cents INTEGER,
                colour_note TEXT,
                dye_house TEXT,
                hold_instruction INTEGER
            )
            """,
            f"INSERT INTO dye_treatments VALUES {_DETAIL_PLACEHOLDERS}",
        ),
    ),
    52: (
        (
            """
            CREATE TABLE work_orders (
                work_order_id INTEGER,
                request_day TEXT,
                authorised_cents INTEGER,
                service_region TEXT
            )
            """,
            f"INSERT INTO work_orders VALUES {_PARENT_PLACEHOLDERS}",
        ),
        (
            """
            CREATE TABLE maintenance_operations (
                operation_id INTEGER,
                work_order_id INTEGER,
                operation_day TEXT,
                outcome_code TEXT,
                labour_minutes INTEGER,
                charge_cents INTEGER,
                technician_note TEXT,
                workshop TEXT,
                undocumented INTEGER
            )
            """,
            f"INSERT INTO maintenance_operations VALUES {_DETAIL_PLACEHOLDERS}",
        ),
    ),
    53: (
        (
            """
            CREATE TABLE instrument_checks (
                check_id INTEGER,
                station_id INTEGER,
                check_day TEXT,
                diagnosis_code TEXT,
                reading_count INTEGER,
                adjustment_cents INTEGER,
                observer_note TEXT,
                network_name TEXT,
                exact_hold INTEGER
            )
            """,
            f"INSERT INTO instrument_checks VALUES {_DETAIL_PLACEHOLDERS}",
        ),
    ),
}

# One statement per (business, index). Each returns one row with one whole number.
_QUERIES: dict[tuple[int, int], str] = {
    # Largest signed metres of one scouring at Madder costing strictly less than 10,000 cents.
    (51, 0): """
        SELECT COALESCE(MAX(fabric_metres), 0)
        FROM dye_treatments
        WHERE dye_house = 'Madder'
          AND process_code = 'S'
          AND dye_cost_cents < 10000
    """,
    # Highest minus lowest of the signed fixed metres of the four dye houses, a house without
    # fixing counting 0.
    (51, 1): """
        WITH houses (dye_house) AS (VALUES ('Amber'), ('Madder'), ('Lichen'), ('Flax'))
        SELECT MAX(fixed_metres) - MIN(fixed_metres)
        FROM (
            SELECT COALESCE(SUM(t.fabric_metres), 0) AS fixed_metres
            FROM houses AS h
            LEFT JOIN dye_treatments AS t ON t.dye_house = h.dye_house AND t.process_code = 'X'
            GROUP BY h.dye_house
        )
    """,
    # Distinct Saturdays and Sundays of the second quarter of 2026 with a bleaching at Amber.
    (51, 2): """
        SELECT COUNT(DISTINCT treatment_day)
        FROM dye_treatments
        WHERE dye_house = 'Amber'
          AND process_code = 'B'
          AND treatment_day BETWEEN '2026-04-01' AND '2026-06-30'
          AND strftime('%w', treatment_day) IN ('0', '6')
    """,
    # Hold instructions on the batch with the highest signed total cost, lowest batch on a tie.
    (51, 3): """
        SELECT COUNT(*)
        FROM dye_treatments
        WHERE hold_instruction = 1
          AND batch_id = (
              SELECT batch_id
              FROM dye_treatments
              GROUP BY batch_id
              ORDER BY SUM(dye_cost_cents) DESC, batch_id ASC
              LIMIT 1
          )
    """,
    # Heath work orders requested in the second half of 2026, authorised for 100,000 cents or
    # more, with at least one cancelled operation.
    (52, 0): """
        SELECT COUNT(DISTINCT w.work_order_id)
        FROM work_orders AS w
        WHERE w.service_region = 'Heath'
          AND w.request_day BETWEEN '2026-07-01' AND '2026-12-31'
          AND w.authorised_cents >= 100000
          AND EXISTS (
              SELECT 1
              FROM maintenance_operations AS o
              WHERE o.work_order_id = w.work_order_id
                AND o.outcome_code = 'K'
          )
    """,
    # Undocumented operations on Basin work orders minus those on Orchard work orders.
    (52, 1): """
        SELECT COALESCE(SUM(CASE w.service_region WHEN 'Basin' THEN 1 ELSE -1 END), 0)
        FROM maintenance_operations AS o
        JOIN work_orders AS w ON w.work_order_id = o.work_order_id
        WHERE o.undocumented = 1
          AND w.service_region IN ('Basin', 'Orchard')
    """,
    # Completed operations carried out 31 calendar days or more after the request day.
    (52, 2): """
        SELECT COUNT(*)
        FROM maintenance_operations AS o
        JOIN work_orders AS w ON w.work_order_id = o.work_order_id
        WHERE o.outcome_code = 'C'
          AND CAST(julianday(o.operation_day) - julianday(w.request_day) AS INTEGER) > 30
    """,
    # Started, undocumented operations of the region with the largest signed authorised total,
    # first region alphabetically on a tie.
    (52, 3): """
        SELECT COUNT(*)
        FROM maintenance_operations AS o
        JOIN work_orders AS w ON w.work_order_id = o.work_order_id
        WHERE o.outcome_code = 'A'
          AND o.undocumented = 1
          AND w.service_region = (
              SELECT service_region
              FROM work_orders
              GROUP BY service_region
              ORDER BY SUM(authorised_cents) DESC, service_region ASC
              LIMIT 1
          )
    """,
    # Distinct days with a Power fault check of fewer than 15 readings at Ridge.
    (53, 0): """
        SELECT COUNT(DISTINCT check_day)
        FROM instrument_checks
        WHERE network_name = 'Ridge'
          AND diagnosis_code = 'E'
          AND reading_count < 15
    """,
    # Highest number, over stations, of distinct days with a Prairie check that is not Passed.
    (53, 1): """
        SELECT COALESCE(MAX(failed_days), 0)
        FROM (
            SELECT COUNT(DISTINCT check_day) AS failed_days
            FROM instrument_checks
            WHERE network_name = 'Prairie'
              AND diagnosis_code <> 'V'
            GROUP BY station_id
        )
    """,
    # Longest run of consecutive calendar days with a Leak check at Marsh. Within one run the
    # day number minus the rank of the day is constant.
    (53, 2): """
        WITH leak_days (day_number) AS (
            SELECT DISTINCT CAST(julianday(check_day) AS INTEGER)
            FROM instrument_checks
            WHERE network_name = 'Marsh'
              AND diagnosis_code = 'W'
        )
        SELECT COALESCE(MAX(run_length), 0)
        FROM (
            SELECT COUNT(*) AS run_length
            FROM (
                SELECT day_number - ROW_NUMBER() OVER (ORDER BY day_number) AS run_key
                FROM leak_days
            )
            GROUP BY run_key
        )
    """,
    # Signed adjustments of every check that is not Passed, on the day with the most exact hold
    # markers at Marsh, earliest day on a tie.
    (53, 3): """
        SELECT COALESCE(SUM(adjustment_cents), 0)
        FROM instrument_checks
        WHERE diagnosis_code <> 'V'
          AND check_day = (
              SELECT check_day
              FROM instrument_checks
              WHERE network_name = 'Marsh'
                AND exact_hold = 1
              GROUP BY check_day
              ORDER BY COUNT(*) DESC, check_day ASC
              LIMIT 1
          )
    """,
}


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the answer to question `index` of business `domain` on the rows of `visible`."""
    query = _QUERIES.get((domain, index))
    if query is None:
        raise ValueError(f"no numeric question for business {domain!r}, index {index!r}")
    with closing(sqlite3.connect(":memory:")) as connection:
        for (definition, insert), rows in zip(_TABLES[domain], visible, strict=True):
            connection.execute(definition)
            connection.executemany(insert, rows)
        (value,) = connection.execute(query).fetchone()
    return int(value)
