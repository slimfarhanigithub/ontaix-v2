"""SQLite reference for calendar windows over pre-authorized event rows."""

import sqlite3
from contextlib import closing
from datetime import date


def _choice(name, value, choices):
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"Unknown {name} policy {value!r}")
    return choices[value]


def _codes(plan, field):
    codes = plan.get(field)
    if not isinstance(codes, list) or any(
        not isinstance(code, str) or len(code) != 1 or not "A" <= code <= "Z" for code in codes
    ):
        raise ValueError(f"{field} must be a list of uppercase status codes")
    return set(codes)


def expected(plan: dict, rows: list[tuple], *, eligible: str = "observed") -> int:
    """Sum the independently measured value of one winning window per group."""
    days = plan.get("days")
    if type(days) is not int or not 1 <= days <= 366:
        raise ValueError("days must be an integer from 1 to 366")
    group = _choice("group", plan.get("group"), {"area": 7, "entity": 1})
    metrics = {"quantity": 4, "count": None, "cents": 5}
    score = _choice("score", plan.get("score"), metrics)
    value = _choice("value", plan.get("value"), metrics)
    score_codes = _codes(plan, "score_codes")
    value_codes = _codes(plan, "value_codes")
    order = _choice("best", plan.get("best"), {"min": "ASC", "max": "DESC"})
    tie = _choice("tie", plan.get("tie"), {"earliest": "ASC", "latest": "DESC"})
    condition = _choice(
        "eligible",
        eligible,
        {
            "observed": "1",
            "events": "total_score IS NOT NULL",
            "positive": "total_score > 0",
        },
    )

    def measures():
        for row in rows:
            scored = not score_codes or row[3] in score_codes
            valued = not value_codes or row[3] in value_codes
            yield (
                str(row[group]),
                date.fromisoformat(row[2]).toordinal(),
                (1 if score is None else row[score]) if scored else None,
                (1 if value is None else row[value]) if valued else 0,
            )

    # NULL preserves the distinction between no matching events and a score
    # of zero through both sums. Only the ranking treats them as equal.
    sql = f"""
        WITH daily AS (
            SELECT bucket, day, SUM(score) AS points, SUM(amount) AS amount
            FROM events
            GROUP BY bucket, day
        ), windows AS (
            SELECT bucket, day, SUM(points) OVER span AS total_score,
                   SUM(amount) OVER span AS total_value
            FROM daily
            WINDOW span AS (
                PARTITION BY bucket ORDER BY day
                RANGE BETWEEN ? PRECEDING AND CURRENT ROW
            )
        ), ranked AS (
            SELECT total_value, ROW_NUMBER() OVER (
                PARTITION BY bucket
                ORDER BY COALESCE(total_score, 0) {order}, day {tie}
            ) AS position
            FROM windows WHERE {condition}
        )
        SELECT COALESCE(SUM(total_value), 0) FROM ranked WHERE position = 1
    """
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE events(bucket TEXT, day INTEGER, score INTEGER, amount INTEGER)")
        db.executemany("INSERT INTO events VALUES (?, ?, ?, ?)", measures())
        return db.execute(sql, (days - 1,)).fetchone()[0]
