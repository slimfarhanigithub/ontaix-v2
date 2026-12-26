"""Independent in-memory and SQLite references for the synthetic event tasks."""

import sqlite3
from collections import defaultdict
from contextlib import closing
from datetime import date

Row = tuple[int, int, date, str, int, int, str | None, str, bool]


def is_flag(note: str | None, definition: str) -> bool:
    match definition:
        case "blank":
            return note is None or note.strip(" \t") == ""
        case "absent":
            return note is None
        case "marker":
            return note == "HOLD"
        case "line":
            return note is not None and "HOLD" in note.split("\n")
        case _:
            raise ValueError(f"Unknown flag definition {definition!r}")


def direct(rows: list[Row], truth: list[str]) -> int | None:
    op, measure, condition, area, other = truth
    population = [r for r in rows if area == "*" or r[7] == area]

    def matches(r: Row) -> bool:
        if condition == "*":
            return True
        if condition in ("F", "N"):
            return bool(r[8]) == (condition == "F")
        return r[3] == condition

    if op in ("share", "penetration"):
        if op == "share":
            numerator = sum(map(matches, population))
            denominator = len(population)
        else:
            numerator = len({r[1] for r in population if matches(r)})
            denominator = len({r[1] for r in population})
        if denominator == 0:
            return None
        whole, remainder = divmod(numerator * 10_000, denominator)
        return whole + int(remainder * 2 >= denominator)

    if op == "rows":
        selected = [r for r in population if matches(r)]
    elif op == "limit":
        selected = [r for r in population if matches(r) and r[4] >= 10 and r[5] < 5000]
    else:
        groups: dict[int, list[Row]] = defaultdict(list)
        for event in population:
            groups[event[1]].append(event)

        selected = []
        for events in groups.values():
            hits = [r for r in events if matches(r)]
            if op in ("first", "last", "first_match", "last_match"):
                candidates = hits if op.endswith("_match") else events
                if candidates:
                    choose = min if op.startswith("first") else max
                    winner = choose(candidates, key=lambda r: (r[2], r[0]))
                    if matches(winner):
                        selected.append(winner)
                continue
            if op in ("first_day", "last_day"):
                boundary = (min if op == "first_day" else max)(r[2] for r in events)
                selected.extend(r for r in hits if r[2] == boundary)
                continue

            match op:
                case "twice":
                    qualifies = len(hits) >= 2
                case "once":
                    qualifies = len(hits) == 1
                case "every":
                    qualifies = len(hits) == len(events)
                case "days":
                    qualifies = len({r[2] for r in hits}) >= 2
                case "both":
                    qualifies = bool(hits) and any(r[3] == other for r in events)
                case "same":
                    hit_days = {r[2] for r in hits}
                    qualifies = any(r[3] == other and r[2] in hit_days for r in events)
                case _:
                    raise ValueError(f"Unknown operation {op!r}")
            if qualifies:
                selected.extend(events)

    match measure:
        case "count":
            return len(selected)
        case "entities":
            return len({r[1] for r in selected})
        case "units":
            return sum(r[4] for r in selected)
        case "money":
            return sum(r[5] for r in selected)
        case _:
            raise ValueError(f"Unknown measure {measure!r}")


def sqlite_value(rows: list[Row], truth: list[str]) -> int | None:
    op, measure, condition, area, other = truth
    params = {"area": area, "condition": condition, "other": other}
    query = """
        WITH population AS (
            SELECT event_id, parent, event_day, state, units, cents,
                CASE :condition
                    WHEN '*' THEN 1
                    WHEN 'F' THEN flag
                    WHEN 'N' THEN NOT flag
                    ELSE state = :condition
                END AS hit
            FROM events
            WHERE :area = '*' OR area = :area
        )
    """
    if op in ("share", "penetration"):
        total = "COUNT(*)" if op == "share" else "COUNT(DISTINCT parent)"
        query += f"""
            , rates AS (
                SELECT {total} FILTER (WHERE hit) AS n, {total} AS d
                FROM population
            )
            SELECT (10000 * n + d / 2) / NULLIF(d,0) FROM rates
        """
    else:
        aggregate = {
            "count": "COUNT(*)",
            "entities": "COUNT(DISTINCT parent)",
            "units": "COALESCE(SUM(units), 0)",
            "money": "COALESCE(SUM(cents), 0)",
        }[measure]
        if op in ("rows", "limit"):
            query += f" SELECT {aggregate} FROM population WHERE hit"
            if op == "limit":
                query += " AND units >= 10 AND cents < 5000"
        elif op in ("first", "last", "first_match", "last_match", "first_day", "last_day"):
            direction = "DESC" if op in ("last", "last_day", "last_match") else "ASC"
            order = f"event_day {direction}"
            if op not in ("first_day", "last_day"):
                order += f", event_id {direction}"
            before = "WHERE hit" if op in ("first_match", "last_match") else ""
            query += f"""
                , ranked AS (
                    SELECT *, RANK() OVER (PARTITION BY parent ORDER BY {order}) AS pos
                    FROM population {before}
                )
                SELECT {aggregate} FROM ranked WHERE pos = 1 AND hit
            """
        else:
            grouping = "parent, event_day" if op == "same" else "parent"
            having = {
                "twice": "SUM(hit) >= 2",
                "once": "SUM(hit) = 1",
                "every": "MIN(hit) = 1",
                "days": "COUNT(DISTINCT event_day) FILTER (WHERE hit) >= 2",
                "both": "MAX(hit) AND MAX(state = :other)",
                "same": "MAX(hit) AND MAX(state = :other)",
            }[op]
            query += f"""
                SELECT {aggregate} FROM population
                WHERE parent IN (
                    SELECT parent FROM population GROUP BY {grouping} HAVING {having}
                )
            """

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("""
            CREATE TABLE events (
                event_id INTEGER PRIMARY KEY, parent INTEGER NOT NULL,
                event_day TEXT NOT NULL, state TEXT NOT NULL,
                units INTEGER NOT NULL, cents INTEGER NOT NULL,
                note TEXT, area TEXT NOT NULL, flag INTEGER NOT NULL
            )
        """)
        db.executemany(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ((r[0], r[1], r[2].isoformat(), *r[3:]) for r in rows),
        )
        db.execute("EXPLAIN QUERY PLAN " + query, params).fetchall()
        return db.execute(query, params).fetchone()[0]
