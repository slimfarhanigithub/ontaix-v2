"""Independent per-locker selection and SQLite references for the two synthetic releases."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from statistics import median

from trial.locker_trial import (
    ARMS,
    AUTHOR,
    EXTRA,
    QUESTIONS,
    RULES,
    SEEDS,
    Scan,
    native_body,
    proposal,
    rows,
    schedule,
    verified,
    view_sql,
)
from trial.meter_score import check_call, check_setup, replay_read, verdict
from trial.postgres_load import _check, _sha, _strict

ORDERED = tuple(f"A{i:02}" for i in range(1, 7))
CALENDAR = ("A07", "A08")
FACILITY = ("A09", "A10", "A11", "A12")


def verify_packet() -> None:
    verified("diagnostic.md", "779082b18c87855c27eb63bf9554a794aaec1bc6f779fa546b8312c2652aeacc")
    question_set = json.loads(verified("questions.json", QUESTIONS))
    rules = json.loads(verified("rules.json", RULES))
    packet = [
        question_set["glossary"],
        [[k, q, r] for (k, q), (key, r) in zip(question_set["items"], rules, strict=True) if k == key],
    ]
    _check(len(_strict(packet)) == 2406 and _sha(_strict(packet)) == AUTHOR)


def select(data: list[Scan]) -> dict[str, int]:
    groups: dict[int, list[Scan]] = defaultdict(list)
    for scan in data:
        groups[scan[1]].append(scan)
    counts = dict.fromkeys(ORDERED + CALENDAR + FACILITY, 0)
    for group in groups.values():
        ordered = sorted(group, key=lambda s: (s[2], s[0]))
        first = ordered[0][2]
        last = ordered[-1][2]
        counts["A01"] += ordered[0][4]
        counts["A02"] += next(s[4] for s in ordered if s[2] == last)
        counts["A03"] += int(next(s[3] for s in reversed(ordered) if s[2] == first) == "F")
        counts["A04"] += int(ordered[-1][3] == "W")
        counts["A05"] += next((s[4] for s in ordered if s[3] == "W"), 0)
        counts["A06"] += next((s[4] for s in reversed(ordered) if s[3] == "K"), 0)
        counts["A07"] += int(first != last)
        counts["A08"] += int(len({s[2] for s in group}) > 1)
    counts["A09"] = counts["A10"] = sum(s[3] == "F" and s[5] == "Elm" for s in data)
    counts["A11"] = counts["A12"] = sum(s[4] for s in data if s[3] == "K" and s[5] == "Oak")
    return counts


def sqlite_all(data: list[Scan]) -> dict[str, int]:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE t(id INTEGER PRIMARY KEY, locker INTEGER, day TEXT, s TEXT, n INTEGER, site TEXT)"
        )
        db.executemany(
            "INSERT INTO t VALUES(?,?,?,?,?,?)", [(i, t, d.isoformat(), s, n, p) for i, t, d, s, n, p in data]
        )
        db.execute("""
            CREATE VIEW ranks AS SELECT *,
            row_number() OVER (PARTITION BY locker ORDER BY day,id) AS first_low,
            row_number() OVER (PARTITION BY locker ORDER BY day DESC,id) AS last_low,
            row_number() OVER (PARTITION BY locker ORDER BY day,id DESC) AS first_high,
            row_number() OVER (PARTITION BY locker ORDER BY day DESC,id DESC) AS last_high,
            row_number() OVER (PARTITION BY locker,s ORDER BY day,id) AS first_in_state,
            row_number() OVER (PARTITION BY locker,s ORDER BY day DESC,id DESC) AS last_in_state FROM t
        """)
        queries = (
            "SELECT sum(n) FROM ranks WHERE first_low=1",
            "SELECT sum(n) FROM ranks WHERE last_low=1",
            "SELECT count(*) FROM ranks WHERE first_high=1 AND s='F'",
            "SELECT count(*) FROM ranks WHERE last_high=1 AND s='W'",
            "SELECT sum(n) FROM ranks WHERE first_in_state=1 AND s='W'",
            "SELECT sum(n) FROM ranks WHERE last_in_state=1 AND s='K'",
            "SELECT count(*) FROM (SELECT locker FROM t GROUP BY locker HAVING min(day)<>max(day))",
            "SELECT count(*) FROM (SELECT locker FROM t GROUP BY locker HAVING count(DISTINCT day)>1)",
            "SELECT count(*) FROM t WHERE s='F' AND site='Elm'",
            "SELECT sum(s='F') FROM t WHERE site='Elm'",
            "SELECT sum(n) FROM t WHERE s='K' AND site='Oak'",
            "SELECT sum(CASE site WHEN 'Oak' THEN n ELSE 0 END) FROM t WHERE s='K'",
        )
        return {f"A{i:02}": db.execute(stmt).fetchone()[0] or 0 for i, stmt in enumerate(queries, 1)}


def sensitivity() -> dict[str, list]:
    matches: dict[str, list] = {"date": [], "id": []}
    for seed in SEEDS:
        data = rows(seed)
        ref = select(data)
        for axis in matches:
            changed: list[Scan] = []
            for i, t, d, s, n, p in data:
                if axis == "date":
                    d = date(2026, 12, 31) - (d - date(2026, 1, 1))
                else:
                    i = 1000000 - i
                changed.append((i, t, d, s, n, p))
            opposite = select(changed)
            _check(opposite == sqlite_all(changed))
            for key in ORDERED:
                if ref[key] == opposite[key]:
                    matches[axis].append((seed, key))
    return matches


EVENTS = "4fd726164d34b0ebe2657d130e2e5db398737d97fea13bf6fed0f29ecf5c241f"
OBSERVED = "5134c0f794612d8265c4e1c34e8bbaeff2aae6085afe0410fa1bb7ba583f4c30"
TERMS = {"U01": "technician", "U02": "(?:duration|second)"}


def events() -> list[dict]:
    return [json.loads(line) for line in verified("events.jsonl", EVENTS).splitlines()]


def observations() -> list[dict]:
    return [json.loads(line) for line in verified("observed.jsonl", OBSERVED).splitlines()]


def grade(key: str, draft: dict, answers: list, expected: list[int]) -> tuple[str, str | None]:
    _check(len(answers) == 5)
    if "sql" not in draft:
        _check(answers == [None] * 5)
    _check(len(expected) == (0 if key.startswith("U") else 5))
    label = verdict(key, draft, answers[:3], expected[:3], terms=TERMS)
    extra = None
    if "sql" in draft:
        extra = verdict(key, draft, answers[3:], expected[3:], populations=2)
    return label, extra


def replay() -> list[dict]:
    verify_packet()
    calls = events()
    obs = observations()
    _check(len(obs) == 1125 and len(calls) == 448)
    prompts = [s["prompt_sha256"] for s in calls[::2]]
    _check(prompts[:112] == prompts[223:111:-1] and len(set(prompts)) == 112)
    seen: set[str] = set()
    oracle = []
    seeds = SEEDS + EXTRA
    for seed, source in zip(seeds, obs[::225], strict=True):
        data = rows(seed)
        source_rows = sorted([i, t, d.isoformat(), s, a, p] for i, t, d, s, a, p in data)
        _check(source["seed"] == seed and source["source"] == _sha(_strict(source_rows)))
        check_setup(source, seen, "scans", view_sql(seed))
        values = sqlite_all(data)
        _check(values == select(data))
        oracle.append(values)
    result = []
    for i, (job, start, end) in enumerate(zip(schedule(), calls[::2], calls[1::2], strict=True)):
        check_call(start, end, job, i, native_body)
        _check(job["defined"] is start["defined"])
        records = obs[i + 1 :: 225]
        draft = records[0]["draft"]
        for seed, rec in zip(seeds, records, strict=True):
            _check(rec["seed"] == seed and rec["index"] == i and rec["draft"] == draft)
            replay_read(rec, job, end["reply"], seen, proposal)
        key = job["id"]
        expected = [v[key] for v in oracle if key in v]
        answers = [rec["rows"] for rec in records]
        label, extra = grade(key, draft, answers, expected)
        result.append(
            dict(**job, verdict=label, diagnostic=extra, expected=expected, answers=answers, metrics=end)
        )
    _check(len(seen) == 2625)
    return result


def compare(scores: list[dict], left: tuple[str, bool], right: tuple[str, bool]) -> dict[str, list[str]]:
    ok = {
        (s["order"], s["id"], (s["arm"], s["defined"])): s["verdict"] in {"correct", "correct_gap"}
        for s in scores
    }
    changes = {"gained": [], "lost": []}
    for (order, key, arm), value in ok.items():
        if arm == left and value != ok[order, key, right]:
            changes["lost" if value else "gained"].append(order + " " + key)
    return changes


if __name__ == "__main__":
    scores = replay()
    print("Coincidences", sensitivity())
    for arm in ARMS:
        for defined in (False, True):
            sample = [s for s in scores if s["arm"] == arm and s["defined"] == defined]
            times = [s["metrics"]["ns"] / 1e6 for s in sample]
            print(arm, defined, Counter(s["verdict"] for s in sample), median(times), max(times))
            if arm != "native":
                print(compare(scores, ("native", defined), (arm, defined)))
        print("Glossary", compare(scores, (arm, False), (arm, True)))
