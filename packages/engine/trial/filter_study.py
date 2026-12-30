"""Audit both archived unsupported plans plus independent framed-aggregate controls."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from contextlib import closing
from functools import lru_cache

from ontaix_engine.analytics.filtered_windows import draft_filtered_report
from ontaix_engine.models.draft import DraftedQuery
from trial.concise_requests import own
from trial.filter_inputs import SEEDS, fixture
from trial.holdout_policy import screen
from trial.holdout_requests import Scoped, opportunities, release
from trial.holdout_truth import REFS
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_reference import exact_answers
from trial.transfer_study import attempts

POSITIONS = {34: 0, 36: 10}


def probes(d: int) -> dict[str, str]:
    r = release(d)
    eid, entity, day, code, units, _, note, _, flag = r.fields
    marker = "I" if d == 34 else "A"
    f = f"FILTER (WHERE {flag} OR {code} = '{marker}')"
    order = f"PARTITION BY {entity} ORDER BY {day}, {eid}"
    last = f"PARTITION BY {entity} ORDER BY {day} DESC, {eid} DESC"
    frame = f"OVER ({order} ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)"
    result = {}
    for key, expr in {
        "lo": f"MIN({units})",
        "hi": f"MAX({units})",
        "total": f"SUM({units})",
        "nonnull": f"COUNT({note})",
        "selected": "COUNT(*)",
        "average": f"AVG({units})",
    }.items():
        value = (
            "CASE WHEN v IS NULL THEN -1 WHEN v > 0 THEN 1 ELSE 0 END"
            if key == "average"
            else "COALESCE(v,-1)"
        )
        result[key] = f"""SELECT COALESCE(SUM({value}), 0)
FROM (SELECT {expr} {f} {frame} AS v,
ROW_NUMBER() OVER ({last}) AS pos FROM {r.table}) AS grouped_rows WHERE pos = 1"""
    return result


@lru_cache
def targets(d: int, seed: int) -> dict[str, int]:
    data, _ = fixture(d, seed)
    rows = data[0]
    index = POSITIONS[d]
    expected = REFS[d](*data)[index]
    _check(type(expected) is int and exact_answers(d, data)[index] == expected)
    result = {name: 0 for name in probes(d)}
    groups = defaultdict(list)
    for row in rows:
        groups[row[1]].append(row)
    for members in groups.values():
        frame = sorted(members, key=lambda p: (p[2], p[0]))[-3:]
        keep = [x for x in frame if x[8] or x[3] == ("I" if d == 34 else "A")]
        values = [x[4] for x in keep]
        result["lo"] += min(values, default=-1)
        result["hi"] += max(values, default=-1)
        result["total"] += sum(values) if values else -1
        result["nonnull"] += sum(x[6] is not None for x in keep)
        result["selected"] += len(keep)
        result["average"] += int(sum(values) > 0) if values else -1
    # SQLite accepts the original FILTER syntax, unlike the trial Trino build.
    # This runs against the original statements before any candidate rewrite.
    r = release(d)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(f"CREATE TABLE events ({','.join(r.fields)})")
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?)", rows)
        db.execute("PRAGMA query_only=ON")
        for key, sql in probes(d).items():
            [(value,)] = db.execute(sql.replace(r.table, "events")).fetchall()
            _check(type(value) is int and value == result[key])
    return dict(result, original=expected)


def draft(job: dict, sql: str) -> str:
    plans = []
    d = job["domain"]
    _check(screen(sql, d) is None)

    class Plans(Scoped):
        def plan(self, sql):
            plans.append(sql)

    model = Replay(own(job, entity_ranks=True), dict(answerable=True, sql=sql, missing=[]))
    reply = draft_filtered_report(job["question"], release(d), model, Plans(d))
    _check(model.used and reply.attempts == 1)
    if not isinstance(reply, DraftedQuery):
        raise ValueError("No proposal")
    _check(not reply.executed_by_engine and plans == [reply.sql] and screen(reply.sql, d) is None)
    return reply.sql


@lru_cache
def controls(d: int) -> dict[str, tuple[str, str]]:
    index = POSITIONS[d]
    job = next(
        j
        for j in opportunities()
        if j["arm"] == "native" and j["id"] == f"{d}-{index:02}" and not j["repeat"]
    )
    plans = {}
    for a in attempts():
        if a.domain != d or a.position != index:
            continue
        _check(not a.repeat)
        if not a.proposed:
            _check(d == 36 and a.arm == "llamaindex" and a.status == "blocked")
            continue
        _check(a.revised == a.proposed)
        sql = draft(job, a.proposed)
        if sql != a.proposed:
            _check(d == 34 and a.arm == "langchain")
            plans[a.arm + "-before"] = (a.proposed, "original")
        plans[a.arm] = (sql, "original")
    for name, query in probes(d).items():
        item = dict(job, question="Compute the framed aggregate over the last three events per entity.")
        fixed = draft(item, query)
        _check(fixed != query)
        plans[name] = (fixed, name)
    return plans


def fingerprint() -> str:
    cases = [(d, list(controls(d).items()), list(probes(d).items())) for d in SEEDS]
    data = [(d, s, fixture(d, s), targets(d, s)) for d, seeds in SEEDS.items() for s in seeds]
    return _sha(compact((cases, data)))
