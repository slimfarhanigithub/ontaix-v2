"""Independent event selection, SQLite cross-checks and evidence replay for the meter study."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from statistics import median

from trial.meter_order import (
    ARMS,
    AUTHOR,
    QUESTIONS,
    RULES,
    SEEDS,
    Reading,
    rows,
    schedule,
    verified,
    view_sql,
)
from trial.meter_reader import proposal
from trial.meter_requests import native_body
from trial.postgres_load import _check, _sha, _strict
from trial.suggestion_catalog import compact


def rules() -> dict[str, list[str]]:
    q = json.loads(verified("questions.json", QUESTIONS))
    r = json.loads(verified("rules.json", RULES))
    joined = [[k, v, rule] for (k, v), (key, rule) in zip(q, r, strict=True) if k == key]
    _check(len(joined) == 20 and _sha(_strict(joined)) == AUTHOR)
    return dict(r)


def select(data: list[Reading], rule: list[str]) -> int:
    op, day, tie, outcome = rule
    if op.endswith("_all"):
        picked = data
    else:
        _check(op in ("count_after", "sum_after", "sum_before"))
        groups: dict[int, list[Reading]] = defaultdict(list)
        for row in data:
            if op != "sum_before" or row[3] == outcome:
                groups[row[1]].append(row)
        picked = []
        for group in groups.values():
            extreme = (max if day == "latest" else min)(r[2] for r in group)
            chosen = (max if tie == "highest" else min)(
                (r for r in group if r[2] == extreme), key=lambda r: r[0]
            )
            picked.append(chosen)
    return sum(1 if op.startswith("count") else r[4] for r in picked if not outcome or r[3] == outcome)


def sqlite_all(data: list[Reading]) -> dict[str, int]:
    # Separate transcription directly from the questions. This path does not use rules().
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE readings(id INTEGER PRIMARY KEY,meter INTEGER,day TEXT,state TEXT,cents INTEGER)"
        )
        db.executemany(
            "INSERT INTO readings VALUES(?,?,?,?,?)", [(i, m, d.isoformat(), s, c) for i, m, d, s, c in data]
        )
        queries = [
            ("COUNT(*)", "day DESC,id ASC", "", "Q"),
            ("SUM(cents)", "day ASC,id DESC", "", "R"),
            ("COUNT(*)", "day ASC,id ASC", "", "A"),
            ("SUM(cents)", "day DESC,id DESC", "", "Q"),
            ("COUNT(*)", "day ASC,id DESC", "", "Q"),
            ("SUM(cents)", "day DESC,id ASC", "", "A"),
            ("COUNT(*)", "day DESC,id DESC", "", "R"),
            ("SUM(cents)", "day ASC,id ASC", "", "R"),
            ("SUM(cents)", "day ASC,id ASC", "R", ""),
            ("SUM(cents)", "day DESC,id ASC", "A", ""),
            ("SUM(cents)", "day ASC,id DESC", "R", ""),
            ("SUM(cents)", "day DESC,id DESC", "Q", ""),
            ("COUNT(*)", "", "", ""),
            ("SUM(cents)", "", "", "R"),
            ("COUNT(*)", "", "", "A"),
            ("SUM(cents)", "", "", ""),
        ]
        result = {}
        for i, (op, order, before, after) in enumerate(queries, 1):
            source = "readings"
            if order:
                source = (
                    f"(SELECT *, ROW_NUMBER() OVER (PARTITION BY meter ORDER BY {order}) AS n "
                    "FROM readings WHERE (:before='' OR state=:before))"
                )
            query = f"SELECT COALESCE({op},0) FROM {source} WHERE (:after='' OR state=:after)"
            if order:
                query += " AND n=1"
            result[f"A{i:02}"] = db.execute(query, dict(before=before, after=after)).fetchone()[0]
        return result


def verdict(
    key: str,
    draft: dict,
    answers: list,
    expected: list[int],
    *,
    terms: dict[str, str] | None = None,
    populations: int = 3,
) -> str:
    _check(populations in (2, 3, 4) and len(answers) == populations and len(draft) == 1)
    if "sql" not in draft:
        _check(answers == [None] * populations)
    if key.startswith("U"):
        _check("sql" not in draft and not expected)
        if "gap" in draft:
            term = rules()[key][3] if terms is None else terms[key]
            return "correct_gap" if re.search(rf"\b{term}s?\b", " ".join(draft["gap"]), re.I) else "wrong_gap"
        return "false_acceptance" if draft["failed"] == "unsupported_sql" else "unavailable"
    if "failed" in draft:
        return draft["failed"]
    if "gap" in draft:
        return "false_refusal"
    _check(len(expected) == populations)
    for result in answers:
        if not (
            isinstance(result, list)
            and len(result) == 1
            and isinstance(result[0], list)
            and len(result[0]) == 1
        ):
            return "shape"
        v = result[0][0]
        if type(v) is not int and not (type(v) is float and math.isfinite(v) and v.is_integer()):
            return "shape"
    return "correct" if [r[0][0] for r in answers] == expected else "wrong_number"


EVENTS = "371d11a0b116240a3b8b7ba77e63b50e6eca8a09c8cd8ca98760e52c1dbcc128"
OBS = "c547a388ae1db4543c1155b46674f0de9f88a7fd51cebf18d855252a56f239ae"
VALIDATE = "EXPLAIN (TYPE VALIDATE) "
DISTRIBUTED = "EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON) "
METADATA = (
    'SELECT table_schema, table_name, column_name, data_type FROM "memory".information_schema.columns '
    "WHERE (table_schema = 'ops' AND table_name IN ('readings')) "
    "ORDER BY table_schema, table_name, ordinal_position"
)


def sensitivities() -> dict[str, list]:
    tied: dict[str, list] = {"date": [], "id": []}
    invert = {"highest": "lowest", "lowest": "highest", "earliest": "latest", "latest": "earliest"}
    for seed in SEEDS:
        data = rows(seed)
        oracle = sqlite_all(data)
        for key, rule in rules().items():
            if not rule[1]:
                continue
            for i, axis in enumerate(("date", "id"), 1):
                changed = rule.copy()
                changed[i] = invert[rule[i]]
                if select(data, changed) == oracle[key]:
                    tied[axis].append((seed, key))
    return tied


def observations() -> list[dict]:
    return [json.loads(line) for line in verified("observed.jsonl", OBS).splitlines()]


def verify_event(
    event: dict,
    seen: set[str],
    sql: str,
    user: str = "native",
    *,
    error: str | None = None,
    metadata: bool = False,
    catalogs: tuple[str, ...] = (),
) -> None:
    uid = event["id"]
    _check(uid not in seen and re.fullmatch("[a-f0-9]{64}", uid) is not None)
    seen.add(uid)
    _check(event["user"] == user and event["sql"] == _sha(sql))
    _check(event["client"] == "t001-native" and event["group"] == ["trial"])
    _check(not metadata or not catalogs)
    _check(event["inputs"] == (["memory"] if metadata else list(catalogs)))
    _check(event["state"] == ("FAILED" if error else "FINISHED") and event["error"] == error)
    _check(type(event["ns"]) is int and event["ns"] > 0)


def verify_install(obs: dict, seed: int, seen: set[str]) -> None:
    data = rows(seed)
    rows_iso = sorted([i, m, d.isoformat(), s, a] for i, m, d, s, a in data)
    _check(obs["seed"] == seed and obs["source"] == _sha(_strict(rows_iso)))
    check_setup(obs, seen, "readings", view_sql(seed))


def check_setup(obs: dict, seen: set[str], table: str, body: str) -> None:
    _check(table in {"readings", "stops", "scans"})
    events = iter(obs["audit"])
    fetch = f"SELECT * FROM memory.ops.{table}"
    for stmt in (
        VALIDATE + body,
        DISTRIBUTED + body,
        f"CREATE OR REPLACE VIEW memory.ops.{table} SECURITY INVOKER AS " + body,
    ):
        verify_event(next(events), seen, stmt, "t001_setup")
    metadata = METADATA.replace("'readings'", f"'{table}'")
    for stmt in (metadata, fetch):
        for prefix in (VALIDATE, DISTRIBUTED, ""):
            verify_event(next(events), seen, prefix + stmt, metadata=stmt == metadata and not prefix)
    _check(next(events, None) is None)


def check_call(start: dict, end: dict, job: dict, i: int, body=native_body) -> None:
    _check(start["index"] == end["index"] == i and start["action"] == "start" and end["action"] == "end")
    _check(all(start[k] == job[k] for k in ("arm", "id", "order")))
    _check(end["status"] == 200 and end["model"] == "gpt-6-sol-2026-09-22")
    _check(all(type(end[k]) is int for k in ("ns", "cached", "input", "output")))
    _check(end["ns"] > 0 and 0 <= end["cached"] <= end["input"] <= 5000 and 0 < end["output"] <= 1200)
    if job["arm"] in {"native", "ranked"}:
        _check(start["prompt_sha256"] == _sha(compact(body(job))))


def replay_read(rec: dict, job: dict, reply: dict, seen: set[str], interpret=proposal) -> None:
    events = iter(rec["audit"])

    def plan(sql: str) -> str | None:
        event = next(events)
        if event["error"]:
            verify_event(event, seen, VALIDATE + sql, error="TYPE_MISMATCH")
            return "planner"
        verify_event(event, seen, VALIDATE + sql)
        verify_event(next(events), seen, DISTRIBUTED + sql)
        return None

    draft = interpret(job, reply, plan)
    _check(_strict(draft) == _strict(rec["draft"]))
    if "sql" in draft:
        verify_event(next(events), seen, draft["sql"])
    else:
        _check(rec["rows"] is None)
    _check(next(events, None) is None)


def replay() -> list[dict]:
    calls = [json.loads(line) for line in verified("events.jsonl", EVENTS).splitlines()]
    obs = observations()
    _check(len(obs) == 363 and len(calls) == 240)
    prompts = [s["prompt_sha256"] for s in calls[::2]]
    _check(prompts[:60] == prompts[119:59:-1] and len(set(prompts)) == 60)
    seen: set[str] = set()
    oracle = []
    instructions = rules()
    for seed, source in zip(SEEDS, obs[::121], strict=True):
        verify_install(source, seed, seen)
        data = rows(seed)
        values = sqlite_all(data)
        _check(values == {key: select(data, instructions[key]) for key in values})
        oracle.append(values)
    result = []
    for i, (job, start, end) in enumerate(zip(schedule(), calls[::2], calls[1::2], strict=True)):
        check_call(start, end, job, i)
        records = obs[i + 1 :: 121]
        draft = records[0]["draft"]
        for seed, rec in zip(SEEDS, records, strict=True):
            _check(rec["seed"] == seed and rec["index"] == i and rec["draft"] == draft)
            replay_read(rec, job, end["reply"], seen)
        key = job["id"]
        expected = [v[key] for v in oracle if key in v]
        answers = [rec["rows"] for rec in records]
        label = verdict(key, draft, answers, expected)
        result.append(dict(**job, verdict=label, expected=expected, answers=answers, metrics=end))
    _check(len(seen) == 669)
    return result


if __name__ == "__main__":
    scores = replay()
    for arm in ARMS:
        sample = [s for s in scores if s["arm"] == arm]
        times = [s["metrics"]["ns"] / 1e6 for s in sample]
        print(arm, Counter(s["verdict"] for s in sample), median(times), max(times))
    print("Coincidences", sensitivities())
