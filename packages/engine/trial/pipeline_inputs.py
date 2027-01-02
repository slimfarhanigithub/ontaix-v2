"""Locked studies of multistage analytics on independent requests and populations."""

from __future__ import annotations

import json
import re
from pathlib import Path

from trial import op_inputs, pipeline_population, portable_fixtures
from trial.end_score import correct_gap
from trial.end_to_end import require
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/pipeline-five"


def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def refusals() -> dict:
    data: dict[str, list[str]] = load("gaps.json")
    require(type(data) is dict and set(data) == {str(d) for d in DOMAINS})
    for names in data.values():
        require(type(names) is list and names)
        require(all(type(s) is str and s.strip() == s and any(c.isalpha() for c in s) for s in names))
        require(len(set(names)) == len(names) and all(correct_gap([s], [s]) for s in names))
    return data


def history() -> set[str]:
    earlier = op_inputs.history()
    previous = op_inputs.ROOT
    questions = json.loads((previous / "questions.json").read_text(encoding="utf-8"))
    diagnostic = json.loads((previous / "diagnostic.json").read_text(encoding="utf-8"))
    earlier.update(c["question"] for c in questions)
    earlier.update(q for _, q in diagnostic["probes"])
    return earlier


def register(candidate: str):
    require(re.fullmatch(r"[a-f0-9]{7,40}", candidate))
    refusals()
    known = history()
    raw = (ROOT / "questions.json").read_text(encoding="utf-8")
    jobs = schedule(json.loads(raw), known)
    context = dict(
        candidate=candidate,
        questions=_sha(raw),
        history=_sha(compact(sorted(known))),
        jobs=_sha(compact(jobs)),
    )
    return jobs, context


def registered():
    pins = load("requests.json")
    jobs, context = register(pins["candidate"])
    require(set(pins) == set(context) | {"order"})
    require(all(pins[k] == v for k, v in context.items()))
    require(len(pins["order"]) == 90 and all(re.fullmatch("[a-f0-9]{64}", h) for h in pins["order"]))
    return jobs, {k: pins[k] for k in ("jobs", "order")}


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    from ontaix_engine.analytics.related import RelatedRelease
    from trial import pipeline_counterexamples
    from trial.related_data import validate_rows
    from trial.related_fixture import commands, install, project, scoped
    from trial.typed_reference import is_flag
    from trial.typed_requests import TYPES

    require(type(d) is int and d in DOMAINS and type(seed) is int)
    if seed != COUNTER:
        return pipeline_population.population(d, seed)
    parents, details = pipeline_counterexamples.population(d)
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= 80 and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 14300 + d
    if isinstance(source, RelatedRelease):
        require(0 < len(parents) <= 80 and len({row[0] for row in parents}) == len(parents))
        require(all(row[1] in {p[0] for p in parents} for row in details))
        require(any(row[3] not in source.permitted_zones for row in parents))
        visible = project(source, parents, details)
        validate_rows(source, *visible)
        return visible, commands(source, parents, details, index)
    require(not parents)
    view = sorted(row for row in details if row[7] in r.permitted_areas)
    parts = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), 2 * index)
    return (view,), [parts]


def values():
    from trial import pipeline_python, pipeline_sqlite

    observations = []
    points = []
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER):
            visible, commands = population(d, seed)
            observations.append(
                dict(domain=d, seed=seed, source=_sha(_strict(visible)), install=_sha(compact(commands)))
            )
            for i in range(4):
                first = pipeline_python.answer(d, i, visible)
                second = pipeline_sqlite.answer(d, i, visible)
                if type(first) is not int or type(second) is not int or first != second:
                    raise ValueError(f"Reference disagreement: {d} {seed} {i} {first} {second}")
                if seed == COUNTER and not first:
                    raise ValueError(f"Missing counterexample: {d} {i}")
                points.append(dict(domain=d, seed=seed, index=i, value=first))
    require(len(points) == 108 and len(observations) == 27)
    return dict(populations=observations, targets=points)


def targets():
    computed = values()
    require(compact(computed) == compact(json.loads((ROOT / "targets.json").read_text(encoding="utf-8"))))
    items = {(p["domain"], p["index"], p["seed"]): (p["value"], p["value"]) for p in computed["targets"]}
    return (
        {k: v for k, v in items.items() if k[2] != COUNTER},
        {k: v for k, v in items.items() if k[2] == COUNTER},
    )


def manifest():
    folder = Path(__file__).parent.resolve()
    # Existing historical registrations are dependencies, not new grading inputs.
    files = {BASE / key for key in op_inputs.manifest()["inputs"]}
    paths: list[str] = load("sources.json")
    require(type(paths) is list and paths == sorted(set(paths)) and paths)
    for name in paths:
        path = (BASE / name).resolve()
        require(path.is_relative_to(folder.parent) and path.suffix == ".py")
        files.add(path)
    files.update(op_inputs.ROOT / name for name in ("diagnostic.json", "inputs.json"))
    for name in (
        "op_plan_audit",
        "pipeline_five",
        "pipeline_population",
        "pipeline_inputs",
        "pipeline_python",
        "pipeline_sqlite",
        "pipeline_counterexamples",
        "pipeline_study",
        "pipeline_audit",
        "pipeline_replay",
    ):
        files.add(folder / (name + ".py"))
    for prefix in ("compose_", "stage_"):
        files.update(folder.glob(prefix + "*.py"))
    for name in (
        "sources.json",
        "registration.md",
        "protocol.md",
        "requests.json",
        "questions.json",
        "gaps.json",
        "targets.json",
        "runtime.json",
    ):
        files.add(ROOT / name)
    pins = {}
    for p in sorted(files):
        raw = p.read_text(encoding="utf-8")
        if p == folder / "pipeline_study.py":
            raw, n = re.subn('(?m)^MANIFEST = "[a-f0-9]{64}"$', 'MANIFEST = "' + "0" * 64 + '"', raw)
            require(n == 1)
        pins[p.relative_to(BASE).as_posix()] = _sha(raw)
    return dict(candidate=load("requests.json")["candidate"], inputs=pins)
