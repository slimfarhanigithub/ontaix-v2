"""Two local computations of the minimum contributors to each target share."""

from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from fractions import Fraction


def python(p: dict, rows: list) -> int:
    parts = defaultdict(Counter)
    for _, member, day, code, qty, cents, _, area, flag in rows:
        if p["codes"] and code not in p["codes"]:
            continue
        if p["flag"] != "any" and flag != (p["flag"] == "set"):
            continue
        stamp = date.fromisoformat(day)
        bucket = {
            "day": stamp,
            "week": stamp.isocalendar()[:2],
            "month": (stamp.year, stamp.month),
            "quarter": (stamp.year, (stamp.month - 1) // 3),
            "year": stamp.year,
            "all": None,
        }[p["period"]]
        group = {"all": None, "code": code, "area": area}[p["by"]]
        value = {"count": 1, "quantity": qty, "cents": cents}[p["measure"]]
        parts[group, bucket][member] += value
    answer = 0
    for balances in parts.values():
        values = [x for x in balances.values() if x > 0]
        remaining = Fraction(p["n"], p["d"]) * sum(values)
        for value in sorted(values, reverse=True):
            remaining -= value
            answer += 1
            if remaining <= 0:
                break
    return answer


def sqlite(p: dict, rows: list) -> int:
    period = {
        "day": "stamp",
        "week": "date(stamp, '-6 days','weekday 1')",
        "month": "substr(stamp,1,7)",
        "quarter": "substr(stamp,1,4)||((cast(substr(stamp,6,2) as integer)-1)/3)",
        "year": "substr(stamp,1,4)",
        "all": "'any'",
    }[p["period"]]
    dimension = {"all": "'any'", "area": "site", "code": "kind"}[p["by"]]
    metric = {"count": "count(*)", "quantity": "sum(quantity)", "cents": "sum(amount)"}[p["measure"]]
    clauses = [{"any": "1", "set": "flag", "clear": "not flag"}[p["flag"]]]
    if p["codes"]:
        clauses.append("kind IN (" + ",".join("?" for _ in p["codes"]) + ")")
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE events(seq,member,stamp,kind,quantity,amount,note,site,flag)")
        db.executemany("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)", rows)
        db.create_function("reached", 2, lambda x, y: x * p["d"] >= y * p["n"])
        query = f"""WITH weights AS (
          SELECT {period} AS bucket, {dimension} AS category,member,{metric} AS weight
          FROM events WHERE {" AND ".join(clauses)}
          GROUP BY 1,2,3 HAVING {metric}>0
        ), ranked AS (
          SELECT bucket,category,
            row_number() OVER (PARTITION BY bucket,category ORDER BY weight DESC,member DESC) AS place,
            sum(weight) OVER (PARTITION BY bucket,category ORDER BY weight DESC,member DESC) AS current_amt,
            sum(weight) OVER (PARTITION BY bucket,category) AS total_amt
          FROM weights
        ) SELECT coalesce(sum(needed),0) FROM (
            SELECT min(place) AS needed FROM ranked WHERE reached(current_amt,total_amt)
            GROUP BY bucket,category)"""
        return db.execute(query, p["codes"]).fetchone()[0]
