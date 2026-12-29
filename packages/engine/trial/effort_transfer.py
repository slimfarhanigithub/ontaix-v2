"""Known-question transfer on independently authored populations. No live model."""

from __future__ import annotations

import json
from functools import lru_cache

from trial import effort_score
from trial.effort_campus import campus
from trial.effort_data import DOMAINS, SEEDS, _chunks, fixture
from trial.effort_orchard import orchard
from trial.effort_policy import prepare, screen
from trial.effort_requests import ROOT as STUDY
from trial.effort_requests import linked, release
from trial.effort_stress import population
from trial.effort_truth import sqlite_answers
from trial.postgres_load import _check
from trial.program_replay import read, records, snapshot
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES
from trial.typed_stats import _timings

ROOT = STUDY.parent / "scoped-drafting"
READS = "728426b31c4bcaa1cf3f69383221696e570847faf6b4638104739529810ae85b"

# Developer-authored examples of computations for the two direct misses.
# Never use reference labels or the statements below during drafting.
ROLL = """WITH raw AS (
 SELECT plot_id,visit_day,crates,net_cents,visit_id,1 AS a,2 AS b,3 AS c FROM memory.ops.field_visits
), expanded AS (
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',GROUPING(a,b,c),visit_day) AS horizon
 FROM raw
 GROUP BY plot_id,visit_day,crates,net_cents,visit_id,CUBE(a,b,c)
 HAVING GROUPING(a,b,c)<7
), totals AS (
 SELECT horizon,plot_id,SUM(net_cents) AS net,SUM(crates) AS weight,COUNT_IF(visit_day=horizon) AS anchors
 FROM expanded GROUP BY horizon,plot_id
), eligible AS (
 SELECT horizon,COUNT_IF(net>0) AS n,SUM(IF(net>0,weight,0)) AS crates
 FROM totals GROUP BY horizon HAVING SUM(anchors)>0
), ranked AS (
 SELECT crates,ROW_NUMBER() OVER (ORDER BY n DESC,horizon ASC) AS seq FROM eligible
)
SELECT COALESCE(SUM(crates),0) FROM ranked WHERE seq=1"""
PAIRS = """WITH w AS (
 SELECT
 COUNT(*) OVER (PARTITION BY studio ORDER BY session_day
   RANGE BETWEEN INTERVAL '14' DAY PRECEDING AND CURRENT ROW)
 - COUNT(*) OVER (PARTITION BY studio,course_id ORDER BY session_day
   RANGE BETWEEN INTERVAL '14' DAY PRECEDING AND CURRENT ROW)
 AS eligible,
 COUNT(*) OVER (PARTITION BY studio,session_day)
 - COUNT(*) OVER (PARTITION BY studio,session_day,course_id) AS same_day
 FROM memory.ops.sessions
)
SELECT COALESCE(SUM(2*eligible-same_day),0) / 2 FROM w"""
EXAMPLES = {32: ("32-09", ROLL), 33: ("33-04", PAIRS)}


@lru_cache
def sample(d: int, k: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and k in range(8))
    if k >= 4:
        return fixture(d, SEEDS[k - 4])
    parents, details = population(d, k)
    r = release(d)
    _check(all(row[-1] is is_flag(row[6], r.definition) for row in details))
    index = d * 10 + 4 + k
    if d == 33:
        inputs = project(linked(), parents, details)
        parts = commands(linked(), parents, details, index)
        parts[-1] = _chunks(d, details, index * 2 + 1, parts[-1])
        return inputs, parts
    _check(not parents and len({row[0] for row in details}) == len(details))
    visible = sorted(row for row in details if row[7] in r.permitted_areas)
    group = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), index * 2)
    return (visible,), [_chunks(d, details, index * 2, group)]


@lru_cache
def references(d: int, k: int) -> tuple:
    inputs, _ = sample(d, k)
    a = orchard(*inputs) if d == 32 else campus(*inputs)
    b = sqlite_answers(d, inputs)
    _check(len(a) == len(b) == 11 and all(x == y and type(x) is type(y) for x, y in zip(a, b, strict=True)))
    return tuple(a)


@lru_cache
def previously_executed() -> list:
    _, scores, _ = effort_score.replay(peers=False)
    tasks = []
    for row in scores:
        if not row["observed"]:
            continue
        _check(row["supported"] and len(row["observed"]) == 4)
        draft = prepare(row, row["metrics"], False, lambda _: None)
        _check(set(draft) == {"sql"} and screen(draft["sql"], row["domain"]) is None)
        tasks.append((row["domain"], row["effort"] + "_" + row["arm"], row["id"], draft["sql"]))
    _check(len(tasks) == 78)
    return tasks


def queries(d: int, k: int) -> list:
    example, sql = EXAMPLES[d]
    _check(screen(sql, d) is None)
    jobs = [("control", example, sql)]
    if k < 4:
        jobs.extend((path, key, q) for domain, path, key, q in previously_executed() if domain == d)
    return jobs


PRIOR = "08d8c94f179b44a932ce6e3242979aa40f9aa549b1d9f2f9bbf793998dcd5cae"
_UNION = """WITH raw AS (
 SELECT plot_id,visit_day,crates,net_cents FROM memory.ops.field_visits
), expanded AS (
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',0,visit_day) AS horizon FROM raw
 UNION ALL
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',1,visit_day) AS horizon FROM raw
 UNION ALL
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',2,visit_day) AS horizon FROM raw
 UNION ALL
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',3,visit_day) AS horizon FROM raw
 UNION ALL
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',4,visit_day) AS horizon FROM raw
 UNION ALL
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',5,visit_day) AS horizon FROM raw
 UNION ALL
 SELECT plot_id,visit_day,crates,net_cents,date_add('day',6,visit_day) AS horizon FROM raw
), totals AS (
 SELECT horizon,plot_id,SUM(net_cents) AS net,SUM(crates) AS weight,COUNT_IF(visit_day=horizon) AS anchors
 FROM expanded GROUP BY horizon,plot_id
), eligible AS (
 SELECT horizon,COUNT_IF(net>0) AS n,SUM(IF(net>0,weight,0)) AS crates
 FROM totals GROUP BY horizon HAVING SUM(anchors)>0
), ranked AS (
 SELECT crates,ROW_NUMBER() OVER (ORDER BY n DESC,horizon ASC) AS seq FROM eligible
)
SELECT COALESCE(SUM(crates),0) FROM ranked WHERE seq=1"""


def interrupted(seen: set[str], results: dict) -> dict:
    # The first coordinator stopped when the dense calendar example lost
    # its matching event. Preserve every complete observation separately.
    n = len(seen)
    stream = records("interrupted.jsonl", PRIOR, seen, root=ROOT)
    timings = []
    for k in range(4):
        row = next(stream)
        _check(row["key"] == k)
        snapshot(row, 32, *sample(32, k), seen)
        if k == 3:
            break
        for path, key, sql in queries(32, k):
            row = next(stream)
            _check((row["domain"], row["key"], row["path"], row["id"]) == (32, k, path, key))
            timings.append(read(row, _UNION if path == "control" else sql, seen))
            _check(row["rows"] == results[path][key]["observed"][k])
    stop = next(stream)
    _check(
        stop["interrupted"] is True
        and stop["key"] == 3
        and stop["domain"] == 32
        and stop["path"] == "control"
        and stop["id"] == "32-09"
    )
    from trial.meter_score import DISTRIBUTED, VALIDATE, verify_event

    for event, prefix in zip(stop["audit"], (VALIDATE, DISTRIBUTED), strict=True):
        verify_event(event, seen, prefix + _UNION)
    _check(next(stream, None) is None and len(timings) == 111)
    return dict(events=len(seen) - n, ms=_timings(timings))


def report() -> dict:
    seen: set[str] = set()
    stream = records("reads.jsonl", READS, seen, root=ROOT)
    timings = []
    results: dict[str, dict] = {}
    sizes = {}
    for d in DOMAINS:
        for k in range(8):
            inputs, steps = sample(d, k)
            row = next(stream)
            _check(row["key"] == k)
            snapshot(row, d, inputs, steps, seen)
            sizes[f"{d}-{k}"] = list(map(len, inputs))
            truth = references(d, k)
            for path, key, sql in queries(d, k):
                row = next(stream)
                _check((row["domain"], row["key"], row["path"], row["id"]) == (d, k, path, key))
                timings.append(read(row, sql, seen))
                expected = truth[int(key.split("-")[1])]
                _check(type(expected) is int)
                match = results.setdefault(path, {}).setdefault(
                    key, dict(expected=[], observed=[], errors=[])
                )
                match["expected"].append(expected)
                match["observed"].append(row["rows"])
                if row["rows"] != [[expected]] or type(row["rows"][0][0]) not in (int, float):
                    match["errors"].append(k)
    _check(next(stream, None) is None and len(timings) == 328)
    passed = {path: sum(not v["errors"] for v in group.values()) for path, group in results.items()}
    return dict(
        events=len(seen),
        ms=_timings(timings),
        sizes=sizes,
        results=results,
        exact=passed,
        partial=interrupted(seen, results),
    )


if __name__ == "__main__":
    print(json.dumps(report(), allow_nan=False, sort_keys=True))
