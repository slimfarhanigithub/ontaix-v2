"""Independent references for the sealed stop questions and local-only evidence replay."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from statistics import median

from trial.meter_score import check_call, check_setup, replay_read, verdict
from trial.postgres_load import _check, _sha, _strict
from trial.station_order import (
    ARMS,
    AUTHOR,
    QUESTIONS,
    RULES,
    SEEDS,
    Stop,
    native_body,
    proposal,
    rows,
    schedule,
    verified,
    view_sql,
)


def verify_rules() -> None:
    questions = json.loads(verified("questions.json", QUESTIONS))
    rules = json.loads(verified("rules.json", RULES))
    packet = [[k, q, r] for (k, q), (key, r) in zip(questions, rules, strict=True) if k == key]
    _check(len(packet) == 12 and _sha(_strict(packet)) == AUTHOR)


def python_answers(data: list[Stop]) -> dict[str, int]:
    groups: dict[int, list[Stop]] = defaultdict(list)
    for r in data:
        groups[r[1]].append(r)
    first = min(r[2] for r in data)
    ans = dict.fromkeys([f"A{i:02}" for i in range(1, 11)], 0)
    ans["A04"] = sum(r[2] == first for r in data)
    ans["A07"] = sum(r[4] for r in data if r[5] == "West" and r[3] == "C")
    for group in groups.values():
        day = min(r[2] for r in group)
        last = max(r[2] for r in group)
        early = sorted(r for r in group if r[2] == day)
        late = sorted(r for r in group if r[2] == last)
        ans["A01"] += int(late[-1][3] == "C")
        ans["A02"] += int(any(r[5] == "East" and r[3] == "L" for r in group))
        if early[0][3] == "L":
            ans["A03"] += early[0][4]
        delayed = [r for r in group if r[3] == "L"]
        if delayed:
            latest = max(r[2] for r in delayed)
            ans["A05"] += min(r for r in delayed if r[2] == latest)[4]
        ans["A06"] += int(early[-1][3] == "T")
        if late[0][3] == "T":
            ans["A08"] += late[0][4]
        ans["A09"] += int(day < last)
        cancelled = [r for r in group if r[3] == "C"]
        if cancelled:
            earliest = min(r[2] for r in cancelled)
            ans["A10"] += max(r for r in cancelled if r[2] == earliest)[4]
    return ans


def sqlite_answers(data: list[Stop]) -> dict[str, int]:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE t(id INTEGER PRIMARY KEY, train INTEGER, day TEXT, s TEXT, n INTEGER, depot TEXT)"
        )
        db.executemany(
            "INSERT INTO t VALUES(?,?,?,?,?,?)", [(i, t, d.isoformat(), s, n, p) for i, t, d, s, n, p in data]
        )
        db.execute("""
            CREATE VIEW ranks AS SELECT *,
            row_number() OVER (PARTITION BY train ORDER BY day DESC,id DESC) AS last_high,
            row_number() OVER (PARTITION BY train ORDER BY day,id) AS first_low,
            row_number() OVER (PARTITION BY train,s ORDER BY day DESC,id) AS last_in_state,
            row_number() OVER (PARTITION BY train ORDER BY day,id DESC) AS first_high,
            row_number() OVER (PARTITION BY train ORDER BY day DESC,id) AS last_low,
            row_number() OVER (PARTITION BY train,s ORDER BY day,id DESC) AS first_in_state FROM t
        """)
        queries = (
            "SELECT count(*) FROM ranks WHERE last_high=1 AND s='C'",
            "SELECT count(DISTINCT train) FROM t WHERE s='L' AND depot='East'",
            "SELECT sum(n) FROM ranks WHERE first_low=1 AND s='L'",
            "SELECT count(*) FROM t WHERE day=(SELECT min(day) FROM t)",
            "SELECT sum(n) FROM ranks WHERE last_in_state=1 AND s='L'",
            "SELECT count(*) FROM ranks WHERE first_high=1 AND s='T'",
            "SELECT sum(n) FROM t WHERE s='C' AND depot='West'",
            "SELECT sum(n) FROM ranks WHERE last_low=1 AND s='T'",
            "SELECT count(*) FROM (SELECT train FROM t GROUP BY train HAVING count(DISTINCT day)>1)",
            "SELECT sum(n) FROM ranks WHERE first_in_state=1 AND s='C'",
        )
        return {f"A{i:02}": db.execute(stmt).fetchone()[0] or 0 for i, stmt in enumerate(queries, 1)}


EVENTS = "9c202b967282070f6e04c4fe1312a9d144dd4a94daef96284f61ae857f4cc6d3"
OBS = "c983b34a87a103e80d7567b42b0a36f744949bb0978a870920fd35325287af9d"
TERMS = {"U01": "(?:delay|minute)", "U02": "driver"}
AFTER = ("A01", "A03", "A06", "A08")
BEFORE = ("A05", "A10")
CONTROLS = ("A02", "A04", "A07", "A09")


def events() -> list[dict]:
    return [json.loads(line) for line in verified("events.jsonl", EVENTS).splitlines()]


def observations() -> list[dict]:
    return [json.loads(line) for line in verified("observed.jsonl", OBS).splitlines()]


def replay() -> list[dict]:
    verify_rules()
    calls = events()
    obs = observations()
    _check(len(obs) == 291 and len(calls) == 192)
    prompts = [s["prompt_sha256"] for s in calls[::2]]
    _check(prompts[:48] == prompts[95:47:-1] and len(set(prompts)) == 48)
    seen: set[str] = set()
    oracle = []
    for seed, source in zip(SEEDS, obs[::97], strict=True):
        data = rows(seed)
        source_rows = sorted([i, t, d.isoformat(), s, a, p] for i, t, d, s, a, p in data)
        _check(source["seed"] == seed and source["source"] == _sha(_strict(source_rows)))
        check_setup(source, seen, "stops", view_sql(seed))
        values = sqlite_answers(data)
        _check(values == python_answers(data))
        oracle.append(values)
    result = []
    for i, (job, start, end) in enumerate(zip(schedule(), calls[::2], calls[1::2], strict=True)):
        check_call(start, end, job, i, native_body)
        records = obs[i + 1 :: 97]
        draft = records[0]["draft"]
        for seed, rec in zip(SEEDS, records, strict=True):
            _check(rec["seed"] == seed and rec["index"] == i and rec["draft"] == draft)
            replay_read(rec, job, end["reply"], seen, proposal)
        key = job["id"]
        expected = [v[key] for v in oracle if key in v]
        answers = [rec["rows"] for rec in records]
        label = verdict(key, draft, answers, expected, terms=TERMS)
        result.append(dict(**job, verdict=label, expected=expected, answers=answers, metrics=end))
    _check(len(seen) == 477)
    return result


def compare(scores: list[dict], left: str, right: str) -> dict[str, list[str]]:
    ok = {(s["order"], s["id"], s["arm"]): s["verdict"] in {"correct", "correct_gap"} for s in scores}
    changes = {"gained": [], "lost": []}
    for (order, key, arm), value in ok.items():
        if arm == left and value != ok[order, key, right]:
            changes["lost" if value else "gained"].append(order + " " + key)
    return changes


def sensitivity() -> dict[str, list]:
    """Reverse only one order by relabeling keys. Retain every coincidence."""
    matches: dict[str, list] = {"date": [], "id": []}
    for seed in SEEDS:
        data = rows(seed)
        ref = python_answers(data)
        for axis in matches:
            changed: list[Stop] = []
            for i, t, d, s, n, p in data:
                if axis == "date":
                    d = date(2026, 12, 31) - (d - date(2026, 1, 1))
                else:
                    i = 1000000 - i
                changed.append((i, t, d, s, n, p))
            opposite = python_answers(changed)
            _check(opposite == sqlite_answers(changed))
            for key in BEFORE + AFTER:
                if ref[key] == opposite[key]:
                    matches[axis].append((seed, key))
    return matches


if __name__ == "__main__":
    print("Coincidences", sensitivity())
    scores = replay()
    for arm in ARMS:
        sample = [s for s in scores if s["arm"] == arm]
        times = [s["metrics"]["ns"] / 1e6 for s in sample]
        print(arm, Counter(s["verdict"] for s in sample), median(times), max(times))
        if arm != "native":
            print(compare(scores, "native", arm))
