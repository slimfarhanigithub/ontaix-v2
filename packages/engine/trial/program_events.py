"""Known miss controls and transfer checks. No selection of new answers by numeric outcome."""

from __future__ import annotations

import json
from datetime import date, timedelta
from functools import lru_cache
from random import Random

from ontaix_engine.analytics.event_program import compile_program
from ontaix_engine.analytics.program_planner import review
from trial import coverage_controls, coverage_extra
from trial.coverage_controls import EXTRA, SEEDS
from trial.postgres_load import _check, _sha
from trial.related_fixture import commands, install, project, scoped
from trial.shape_data import DOMAINS, _chunks
from trial.shape_policy import screen
from trial.shape_requests import ROOT as STUDY
from trial.shape_requests import linked, release, schedule
from trial.shape_score import CALLS, records, rounds
from trial.shape_truth import archive, repair, sqlite_answers
from trial.suggestion_catalog import compact
from trial.typed_literal import materialize
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

ROOT = STUDY.parent / "event-programs"
PIN = "8c2bb3df2155ec16d4c98d93f36bd010fa6d8e44acad2868c4ed86815d729517"
NEW = (18181, 19219, 20323)
ALL = SEEDS + EXTRA + NEW


@lru_cache
def plans() -> dict:
    raw = (ROOT / "controls.json").read_text(encoding="utf-8")
    _check(_sha(raw) == PIN)
    authored = {}
    for suite in (coverage_controls, coverage_extra):
        controls = suite.controls()
        for d, keys in suite.KEYS.items():
            for key in keys:
                authored[f"{d}-{key:02}"] = controls[key]
    authored.update(json.loads(raw))
    _check(len(authored) == 28)
    _, batch, _ = rounds(list(records("calls.jsonl", CALLS)), peers=False)
    saved = (STUDY / "results.json").read_text(encoding="utf-8")
    _check(_sha(saved) == "835e75a9c1576d7346519bb8693104c164eca31d950c7aa7fd513f839d5c6aba")
    outcomes = json.loads(saved)["final"]["composed"]["outcomes"]
    carried = {
        j["id"]: end["reply"]["calculation"]
        for j, end in batch
        if j["arm"] == "composed" and outcomes[j["id"]] == "correct"
    }
    _check(len(carried) == 36 and not carried.keys() & authored.keys())
    _check(set(authored) == {k for k, v in outcomes.items() if v not in ("correct", "correct_gap")})
    return {
        **{k: ("authored", p) for k, p in authored.items()},
        **{k: ("carried", p) for k, p in carried.items()},
    }


@lru_cache
def statements(d: int) -> list:
    r = linked() if d == 31 else release(d)
    tasks = []
    for j in schedule()[::4]:
        if j["domain"] != d or j["id"] not in plans():
            continue
        category, plan = plans()[j["id"]]
        answer, hint = review(j["question"], r, compact(plan))
        if answer != {"calculation": plan} or hint:
            raise ValueError(f"Uncovered {j['id']} {hint}")
        sql = materialize(compile_program(plan, r))
        _check(screen(sql, d) is None)
        tasks.append((j["id"], category, sql))
    _check(len(tasks) == 32)
    return tasks


@lru_cache
def sample(d: int, seed: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and seed in ALL)
    if seed not in NEW:
        return coverage_controls.sample(d, seed)
    k = NEW.index(seed)
    n = (11, 53, 119)[k]
    r = release(d)
    rng = Random(d * 301 + seed)
    raw, parents = [], []
    ids = rng.sample(range(1, 10000000), n * 20)
    for i in range(n):
        entity = i * 17 - 4
        opened = date(2024, 2, 27) + timedelta(days=(i % 11 if i % 2 else rng.randrange(18)))
        if d == 31:
            region = "Coast" if i % 9 == 8 else linked().permitted_zones[i % 3]
            parents.append((entity, opened.isoformat(), rng.randint(0, 8300), region))
            if i % 10 == 0:
                continue
        count = rng.randint(1, (4, 9, 16)[k])
        for t in range(count):
            offset = rng.choice((-2, -1, 0, 0, 1, 2, 7, 8, 17))
            code = r.states[(i + t) % 3][1]
            area = rng.choice((*r.permitted_areas, "Tin" if d == 31 else "Onyx"))
            value = rng.choice((0, 0, 7, 13, 35, 35, 46))
            charge = rng.choice((-1200, 1200, 0, 900, -900, 77, rng.randrange(-2000, 1500)))
            note = rng.choice((None, "", " ", "ok", "HOLD", "x\nHOLD", "HOLD ", "\t"))
            if i in (1, 2, 3, 4) and t < 2:
                offset = t
                area = r.permitted_areas[(i + t) % 2]
                note = None if t == 0 else "HOLD"
                charge = 700 * (1 - 2 * t)
            day = (opened + timedelta(days=offset)).isoformat()
            raw.append((ids.pop(), entity, day, code, value, charge, note, area, is_flag(note, r.definition)))
    rng.shuffle(raw)
    index = 1200 + d * 10 + k
    if d == 31:
        rng.shuffle(parents)
        parts = commands(linked(), parents, raw, index)
        parts[-1] = _chunks(d, raw, index * 2 + 1, parts[-1])
        return project(linked(), parents, raw), parts
    visible = sorted(row for row in raw if row[7] in r.permitted_areas)
    parts = install(r.table, r.fields, TYPES, raw, scoped(r.fields[7], r.permitted_areas), index * 2)
    return (visible,), [_chunks(d, raw, index * 2, parts)]


@lru_cache
def references(d: int, seed: int) -> tuple:
    inputs, _ = sample(d, seed)
    a = archive(*inputs) if d == 30 else repair(*inputs)
    b = sqlite_answers(d, inputs)
    _check(len(a) == len(b) == 40 and all(type(x) is type(y) and x == y for x, y in zip(a, b, strict=True)))
    return tuple(b)


def queries(d: int, seed: int) -> list:
    return [task for task in statements(d) if seed in NEW or task[1] == "authored"]
