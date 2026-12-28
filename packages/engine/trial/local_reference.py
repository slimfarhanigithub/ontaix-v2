"""Two independent integer calculations on already authorized synthetic rows."""

import sqlite3
from collections import defaultdict
from contextlib import closing

GAPS = {
    38: ("temperature", "temperatures"),
    39: ("weight", "weights", "cargo mass"),
    40: ("distance", "distances", "mileage"),
}


def targets(d: int, index: int, rows: tuple) -> int:
    events = rows[-1]
    match (d, index):
        case (38, 0):
            return sum(step[5] for step in events if step[8])
        case (38, 1):
            lots = defaultdict(list)
            for step in events:
                lots[step[1]].append(step[4])
            return sum(max(counts) for counts in lots.values() if len(counts) >= 2)
        case (39, 0):
            return sum(entry[4] for entry in events if entry[3] == "A")
        case (39, 1):
            qualifying = {entry[1] for entry in events if entry[5] < 0}
            return sum(retainer for key, _, retainer, _ in rows[0] if key in qualifying)
        case (40, 0):
            return len({session[1] for session in events})
        case (40, 1):
            tested = {session[1] for session in events if session[3] == "T"}
            return sum(session[4] for session in events if session[3] == "H" and session[1] in tested)
        case _:
            raise ValueError("No numerical target for this question")


_SQL = {
    (38, 0): "SELECT COALESCE(SUM(amount), 0) FROM events WHERE flag = 1",
    (38, 1): """
        SELECT COALESCE(SUM(peak), 0) FROM (
            SELECT MAX(units) AS peak FROM events GROUP BY entity HAVING COUNT(*) >= 2
        )
    """,
    (39, 0): "SELECT COALESCE(SUM(units), 0) FROM events WHERE action = 'A'",
    (39, 1): """
        SELECT COALESCE(SUM(retainer), 0) FROM consignments AS c
        WHERE EXISTS (SELECT 1 FROM events AS e WHERE e.entity = c.id AND e.amount < 0)
    """,
    (40, 0): "SELECT COUNT(DISTINCT entity) FROM events",
    (40, 1): """
        SELECT COALESCE(SUM(minutes), 0) FROM (
            SELECT SUM(CASE WHEN action = 'H' THEN units ELSE 0 END) AS minutes
            FROM events GROUP BY entity HAVING COUNT(CASE WHEN action = 'T' THEN 1 END) > 0
        )
    """,
}


def sqlite_target(d: int, index: int, rows: tuple) -> int:
    if (d, index) not in _SQL:
        raise ValueError("No numerical target for this question")
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE events (id INTEGER PRIMARY KEY, entity INTEGER, day TEXT, action TEXT, "
            "units INTEGER, amount INTEGER, note TEXT, site TEXT, flag INTEGER)"
        )
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)", rows[-1])
        if d == 39:
            db.execute(
                "CREATE TABLE consignments (id INTEGER PRIMARY KEY, day TEXT, retainer INTEGER, area TEXT)"
            )
            db.executemany("INSERT INTO consignments VALUES (?,?,?,?)", rows[0])
        return db.execute(_SQL[d, index]).fetchone()[0]
