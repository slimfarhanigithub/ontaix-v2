"""Independent counts by direct dominance and a filtered SQLite ranking."""

from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict
from contextlib import closing


def python(p: dict, rows: list) -> int:
    def flag(which, actual):
        return which == "any" or (which == "set") == actual

    def metric(name, row):
        return {"quantity": row[4], "cents": row[5], "count": 1}[name]

    scores = defaultdict(Counter)
    activity = defaultdict(set)
    for row in rows:
        key = row[1]
        category = row[7 if p["by"] == "area" else 3]
        if (not p["codes"] or row[3] in p["codes"]) and flag(p["flag"], row[8]):
            scores[category][key] += metric(p["score"], row)
        if p["elsewhere"] != "none" and flag(p["elsewhere"], row[8]):
            activity[key].add(category)

    selected = defaultdict(set)
    for category, amounts in scores.items():
        for key, score in amounts.items():
            higher = [v for v in amounts.values() if (v > score if p["best"] == "max" else v < score)]
            ahead = len(higher)
            if p["tie"] == "dense":
                ahead = len(set(higher))
            elif p["tie"] == "id":
                ahead += sum(v == score and i < key for i, v in amounts.items())
            if ahead < p["k"]:
                selected[key].add(category)

    winners = set()
    for key, groups in selected.items():
        qualify = {"one": len(groups) == 1, "multiple": len(groups) > 1, "any": bool(groups)}
        if qualify[p["places"]] and (p["elsewhere"] == "none" or activity[key] - groups):
            winners.add(key)
    if p["value"] == "entities":
        return len(winners)
    return sum(metric(p["value"], row) for row in rows if row[1] in winners)


def sqlite(p: dict, rows: list) -> int:
    dimension = {"area": "site", "code": "kind"}[p["by"]]
    measure = {"quantity": "sum(units)", "cents": "sum(cents)", "count": "count(*)"}
    ranking = {"competition": "rank", "dense": "dense_rank", "id": "row_number"}[p["tie"]]
    order = "DESC" if p["best"] == "max" else "ASC"
    if p["tie"] == "id":
        order += ",member"
    flags = {"set": "marked", "clear": "not marked", "any": "1"}
    conditions = [flags[p["flag"]]]
    if p["codes"]:
        conditions.append("kind IN (" + ",".join("?" for _ in p["codes"]) + ")")
    count = {"any": ">0", "one": "=1", "multiple": ">1"}[p["places"]]
    extra = ""
    if p["elsewhere"] != "none":
        extra = f""" AND member IN (
        SELECT member FROM events WHERE {flags[p["elsewhere"]]}
        AND (member,{dimension}) NOT IN (SELECT member,category FROM wins))"""
    answer = measure.get(p["value"], "count(distinct member)")
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE events(seq,member,stamp,kind,units,cents,note,site,marked)")
        db.executemany("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)", rows)
        sql = f"""WITH totals AS (
          SELECT member,{dimension} AS category,{measure[p["score"]]} AS score FROM events
          WHERE {" AND ".join(conditions)} GROUP BY 1,2
        ), rated AS (
          SELECT member,category,{ranking}() OVER (PARTITION BY category ORDER BY score {order}) AS pos
          FROM totals
        ), wins AS (
          SELECT member,category FROM rated WHERE pos<=?
        ) SELECT coalesce({answer},0) FROM events
          WHERE member IN (SELECT member FROM wins GROUP BY member HAVING count(*){count}){extra}"""
        return db.execute(sql, [*p["codes"], p["k"]]).fetchone()[0]
