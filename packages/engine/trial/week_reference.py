"""Two independent references for daily averages. Neither calls the compiler."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from contextlib import closing
from datetime import date
from fractions import Fraction
from operator import eq, ge, gt, le, lt, ne

from trial.postgres_load import _check


def python(rows: list, plan: dict) -> int:
    def measure(row, name):
        return {"quantity": row[4], "cents": row[5], "count": 1}[name]

    groups = defaultdict(list)
    for row in rows:
        day = date.fromisoformat(row[2])
        y, w, d = day.isocalendar()
        key = row[7] if plan["by"] == "area" else row[1]
        groups[key, y, w].append((day, d >= 6, row))
    compare = {"lt": lt, "le": le, "gt": gt, "ge": ge, "eq": eq, "ne": ne}[plan["op"]]
    result = 0
    for group in groups.values():
        daily = (defaultdict(int), defaultdict(int))
        for day, weekend, row in group:
            daily[int(weekend)][day] += measure(row, plan["score"])
        if not all(daily):
            continue
        weekday_mean, weekend_mean = [Fraction(sum(t.values()), len(t)) for t in daily]
        if compare(weekend_mean, weekday_mean):
            result += sum(
                measure(row, plan["value"])
                for _, weekend, row in group
                if plan["side"] == "both" or weekend == (plan["side"] == "weekend")
            )
    return result


def sqlite(rows: list, plan: dict) -> int:
    def matches(a, b, c, d):
        # SQLite promotes overflowing integer products to floating
        # point. Only this multiplication and comparison use unbounded ints.
        _check(all(type(v) is int for v in (a, b, c, d)) and min(b, d) > 0)
        diff = a * d - c * b
        return int(
            {
                "lt": diff < 0,
                "le": diff <= 0,
                "gt": diff > 0,
                "ge": diff >= 0,
                "eq": diff == 0,
                "ne": diff != 0,
            }[plan["op"]]
        )

    fields = {"quantity": "units", "cents": "net", "count": "1"}
    key = {"area": "site", "entity": "member"}[plan["by"]]
    score = fields[plan["score"]]
    value = fields[plan["value"]]
    report = {"weekend": "e.val", "weekday": "w.val", "both": "e.val+w.val"}[plan["side"]]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE events (id,member,day,code,units,net,note,site,flag)")
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)", rows)
        db.create_function("matches", 4, matches, deterministic=True)
        db.execute("PRAGMA query_only=ON")
        [(answer,)] = db.execute(f"""WITH parts AS (
            SELECT {key} AS k, date(day,'weekday 0') AS sunday,
                   strftime('%w',day) IN ('0','6') AS weekend,
                   COUNT(DISTINCT day) AS n, SUM({score}) AS total, SUM({value}) AS val
            FROM events GROUP BY k,sunday,weekend
        )
        SELECT COALESCE(SUM({report}),0)
        FROM parts AS w JOIN parts AS e USING(k,sunday)
        WHERE w.weekend=0 AND e.weekend=1 AND matches(e.total,e.n,w.total,w.n)""").fetchall()
    _check(type(answer) is int)
    return answer
