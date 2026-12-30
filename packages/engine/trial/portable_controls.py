"""Known regressions and calculation controls. The operations here are authored, never scored."""

import json
from collections import defaultdict
from pathlib import Path

from trial import group_five_inputs as prior
from trial import integer_requests as older
from trial import portable_fixtures as fresh
from trial.end_to_end import require
from trial.framework_compare import payload
from trial.meter_score import verify_event
from trial.portable_admission import screen
from trial.portable_path import decide
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001"
DOMAINS = (38, 39, 40, *fresh.DOMAINS)


def binding(d):
    return fresh.binding(d) if d in fresh.DOMAINS else older.binding(d)


def population(d, seed):
    return fresh.population(d, seed) if d in fresh.DOMAINS else prior.population(d, seed)


def _plans(d):
    if d == 38:
        return {
            0: dict(
                rows=dict(report="units", status=["F", "G"], area=["Indigo"], flag=True, cents=["lt", 0])
            ),
            1: dict(
                program=dict(
                    steps=[
                        ["filter", ["eq", "status", ["state", "G"]]],
                        ["group", ["entity", "day"], {"v0": ["distinct", "area"]}],
                        ["filter", ["ge", "v0", 2]],
                    ],
                    result=["distinct", "entity"],
                )
            ),
        }
    if d == 40:
        return {
            1: dict(
                compare=dict(
                    grain="entity_day",
                    left=dict(status="H"),
                    relation="both",
                    right=dict(status="S"),
                    report="entities",
                )
            ),
            2: dict(
                compare=dict(
                    grain="area_day",
                    left=dict(metric="cents"),
                    relation="lt",
                    right=0,
                    require=dict(status="H", sign="positive"),
                    report="groups",
                )
            ),
        }
    if d == 39:
        return {
            0: dict(rows=dict(report="parent")),
            1: dict(
                program=dict(steps=[["group", ["entity"], {"v0": ["sum", "units"]}]], result=["sum", "v0"])
            ),
            2: dict(rows=dict(report="cents")),
        }
    return {
        0: dict(rows=dict(report="units", flag=True)),
        1: dict(
            compare=dict(
                grain="area_day",
                left=dict(metric="cents"),
                relation="lt",
                right=0,
                require=dict(sign="positive"),
                report="groups",
            )
        ),
        2: dict(rows=dict(report="cents", pick="first_day")),
    }


def _control(rows):
    details = rows[-1]
    totals: dict = defaultdict(list)
    first = {}
    for _, entity, day, _, _, cents, _, area, _ in details:
        totals[area, day].append(cents)
        first[entity] = min(first.get(entity, day), day)
    return {
        0: sum(r[4] for r in details if r[8]),
        1: sum(sum(group) < 0 < max(group) for group in totals.values()),
        2: sum(r[5] for r in details if r[2] == first[r[1]]),
    }


def matrix():
    bank = json.loads((ROOT / "group-five/questions.json").read_text(encoding="utf-8"))
    questions = {(q["domain"], q["index"]): q["question"] for q in bank}
    targets = prior.targets() | prior.targets(True)
    for d in DOMAINS:
        sqls = {}
        release = binding(d)
        for i, plan in _plans(d).items():
            question = questions[d, i] if d in (38, 40) else "Compute the requested scalar."
            choice = decide(question, payload(compact(plan)), release)
            require(choice.kind == "sql" and choice.sql and screen(choice.sql, release) is None)
            sqls[i] = choice.sql
        seeds = fresh.SEEDS if d in fresh.DOMAINS else ((11,) if d == 39 else range(14))
        for seed in seeds:
            rows, _ = population(d, seed)
            if d in fresh.DOMAINS:
                checks = _control(rows)
            elif d == 39:
                require(len(rows) == 2)
                parents, details = list(rows)
                checks = {
                    0: sum(r[2] for r in parents),
                    1: sum(r[4] for r in details),
                    2: sum(r[5] for r in details),
                }
            else:
                checks = {i: targets[d, i, seed][0] for i in sqls}
            for i, sql in sqls.items():
                yield d, seed, i, sql, checks[i]


def replay(events):
    stream = iter(events)
    first = next(stream)
    seen = set()
    require(first["schema"] == "memory" and len(first["audit"]) == 1)
    verify_event(first["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    active = set()
    cells = []
    for d, seed, i, sql, expected in matrix():
        if (d, seed) not in active:
            snapshot(next(stream), d, seed, seen, True, fixture=population)
            active.add((d, seed))
        item = next(stream)
        require(item["domain"] == d and item["seed"] == seed)
        result = inspect(item, sql, seen, expected)
        cells.append(
            dict(
                domain=d,
                seed=seed,
                index=i,
                expected=expected,
                observed=item["rows"],
                verdict=result["verdict"],
            )
        )
    require(len(cells) == 131 and len(active) == 53 and next(stream, None) is None)
    return dict(cells=cells, events=len(seen))


def audit() -> dict:
    raw = (ROOT / "portable-five/controls.jsonl").read_text(encoding="utf-8")
    require(_sha(raw) == "7fe76aa4399786ef091d6a7bfd3a00535d84d5dd46966b93bc4ef6ebc50cd20f")
    return replay(map(json.loads, raw.splitlines()))
