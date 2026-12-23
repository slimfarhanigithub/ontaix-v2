"""Independent SQLite answers over the already scoped pipeline tables."""

import sqlite3
from contextlib import closing

_DETAILS = {
    51: """
        CREATE TABLE events (
            treatment_id INTEGER PRIMARY KEY, batch_id INTEGER, treatment_day TEXT,
            process_code TEXT, fabric_metres INTEGER, dye_cost_cents INTEGER,
            colour_note TEXT, dye_house TEXT, hold_instruction INTEGER
        )
    """,
    52: """
        CREATE TABLE events (
            operation_id INTEGER PRIMARY KEY, work_order_id INTEGER, operation_day TEXT,
            outcome_code TEXT, labour_minutes INTEGER, charge_cents INTEGER,
            technician_note TEXT, workshop TEXT, undocumented INTEGER
        )
    """,
    53: """
        CREATE TABLE events (
            check_id INTEGER PRIMARY KEY, station_id INTEGER, check_day TEXT,
            diagnosis_code TEXT, reading_count INTEGER, adjustment_cents INTEGER,
            observer_note TEXT, network_name TEXT, exact_hold INTEGER
        )
    """,
}

_QUERIES = {
    (51, 0): """
        SELECT COALESCE(SUM(fabric_metres / 25), 0)
        FROM events
        WHERE process_code = 'X' AND fabric_metres > 0
    """,
    (51, 1): """
        WITH activity AS (
            SELECT batch_id, dye_house, COUNT(DISTINCT treatment_day) AS days
            FROM events
            GROUP BY batch_id, dye_house
        )
        SELECT COUNT(*)
        FROM activity AS lichen
        WHERE dye_house = 'Lichen' AND NOT EXISTS (
            SELECT 1 FROM activity AS rival
            WHERE rival.batch_id = lichen.batch_id AND rival.dye_house <> 'Lichen'
              AND rival.days >= lichen.days
        )
    """,
    (51, 2): """
        SELECT COUNT(DISTINCT rinse.batch_id)
        FROM events AS rinse
        JOIN events AS tint USING (batch_id, dye_house)
        WHERE rinse.process_code = 'R' AND tint.process_code = 'T'
          AND rinse.treatment_day = DATE(tint.treatment_day, '+1 day')
    """,
    (51, 3): """
        WITH holds AS (
            SELECT batch_id, MIN(treatment_day) AS hold_day
            FROM events WHERE hold_instruction
            GROUP BY batch_id
        ), fixes AS (
            SELECT fabric_metres, RANK() OVER (PARTITION BY batch_id ORDER BY treatment_day) AS day_rank
            FROM events JOIN holds USING (batch_id)
            WHERE process_code = 'X' AND treatment_day > hold_day
        )
        SELECT COALESCE(SUM(fabric_metres), 0) FROM fixes WHERE day_rank = 1
    """,
    (52, 0): """
        SELECT COUNT(*) FROM events
        WHERE (charge_cents < 0) <> (labour_minutes < 0)
    """,
    (52, 1): """
        WITH regions(service_region) AS (
            VALUES ('Iron Valley'), ('Basin'), ('Orchard'), ('Heath')
        ), idle AS (
            SELECT COUNT(o.work_order_id) AS n
            FROM regions AS r
            LEFT JOIN orders AS o
              ON o.service_region = r.service_region
             AND NOT EXISTS (SELECT 1 FROM events AS e WHERE e.work_order_id = o.work_order_id)
            GROUP BY r.service_region
        )
        SELECT MAX(n) - MIN(n) FROM idle
    """,
    (52, 2): """
        WITH completions AS (
            SELECT work_order_id, request_day, MIN(operation_day) AS first_day
            FROM orders JOIN events USING (work_order_id)
            WHERE outcome_code = 'C' AND operation_day >= request_day
            GROUP BY work_order_id, request_day
        )
        SELECT COUNT(*) FROM completions WHERE first_day >= DATE(request_day, '+7 days')
    """,
    (52, 3): """
        WITH starts AS (
            SELECT work_order_id, workshop,
                   RANK() OVER (
                       PARTITION BY work_order_id ORDER BY COUNT(DISTINCT operation_day) DESC
                   ) AS place
            FROM events WHERE outcome_code = 'A'
            GROUP BY work_order_id, workshop
        ), leaders AS (
            SELECT work_order_id, MIN(workshop) AS leader
            FROM starts WHERE place = 1
            GROUP BY work_order_id HAVING COUNT(*) = 1
        )
        SELECT COUNT(*) FROM leaders AS l
        WHERE EXISTS (
            SELECT 1 FROM events AS e
            WHERE e.work_order_id = l.work_order_id AND e.outcome_code = 'C' AND e.workshop <> l.leader
        )
    """,
    (53, 0): """
        SELECT COALESCE(SUM(adjustment_cents - 500), 0) FROM events
        WHERE observer_note = 'HOLD' AND adjustment_cents > 500
    """,
    (53, 1): """
        WITH stations AS (SELECT DISTINCT station_id FROM events)
        SELECT COUNT(*) FROM stations AS a JOIN stations AS b ON a.station_id < b.station_id
        WHERE NOT EXISTS (
            SELECT diagnosis_code FROM events WHERE station_id = a.station_id
            EXCEPT
            SELECT diagnosis_code FROM events WHERE station_id = b.station_id
        ) AND NOT EXISTS (
            SELECT diagnosis_code FROM events WHERE station_id = b.station_id
            EXCEPT
            SELECT diagnosis_code FROM events WHERE station_id = a.station_id
        )
    """,
    (53, 2): """
        SELECT COUNT(DISTINCT today.check_day)
        FROM events AS today JOIN events AS prior USING (station_id)
        WHERE today.diagnosis_code = 'W' AND prior.diagnosis_code = 'W'
          AND today.check_day = DATE(prior.check_day, '+1 day')
    """,
    (53, 3): """
        WITH standings AS (
            SELECT COUNT(*) FILTER (WHERE diagnosis_code = 'D') AS drifts,
                   RANK() OVER (PARTITION BY network_name ORDER BY SUM(adjustment_cents) DESC) AS place
            FROM events GROUP BY network_name, station_id
        )
        SELECT COALESCE(SUM(drifts), 0) FROM standings WHERE place = 1
    """,
}


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate one answerable question using only the supplied visible rows."""
    if type(d) is not int or type(i) is not int or (d, i) not in _QUERIES:
        raise ValueError("Unknown pipeline question")
    with closing(sqlite3.connect(":memory:")) as db:
        if d == 52:
            orders, events = visible
            db.execute("""
                CREATE TABLE orders (
                    work_order_id INTEGER PRIMARY KEY, request_day TEXT,
                    authorised_cents INTEGER, service_region TEXT
                )
            """)
            db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", orders)
        else:
            (events,) = visible
        db.execute(_DETAILS[d])
        db.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", events)
        return db.execute(_QUERIES[d, i]).fetchone()[0]
