"""Inputs and independent answers for the frozen grounded five-way experiment.

Only the original question, released schema and operation formats reach the model.
The reference tables are synthetic. Recompute the witnesses separately.
"""

from __future__ import annotations

import json
from pathlib import Path

from trial import portable_fixtures
from trial.bound_check import registered as development
from trial.end_to_end import require
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.portable_truth import BASE, COUNTER, inputs
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/grounded-five"
ORDER = "4d01cac5ab602b9f518709a3d592cbe0d7370819e3ecd1f1762178665ba6f9f3"


def registered():
    raw = (ROOT / "requests.json").read_text(encoding="utf-8")
    require(_sha(raw) == ORDER)
    pins = json.loads(raw)
    require(pins["candidate"] == "f31c235" and len(pins["order"]) == 90)
    earlier, _, history, _ = inputs()
    history.update(r["question"] for r in earlier + development())
    require(_sha(compact(sorted(history))) == pins["history"])
    text = (ROOT / "questions.json").read_text(encoding="utf-8")
    require(_sha(text) == pins["questions"])
    jobs = schedule(json.loads(text), history)
    require(_sha(compact(jobs)) == pins["jobs"])
    return jobs, {k: pins[k] for k in ("jobs", "order")}


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    from ontaix_engine.analytics.related import RelatedRelease
    from trial import grounded_counterexamples
    from trial.related_data import validate_rows
    from trial.related_fixture import commands, install, project, scoped
    from trial.typed_reference import is_flag
    from trial.typed_requests import TYPES

    require(type(d) is int and d in DOMAINS and type(seed) is int)
    if seed != COUNTER:
        return portable_fixtures.population(d, seed)
    parents, details = grounded_counterexamples.population(d)
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= 80 and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 2900 + d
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
    from trial import grounded_python, grounded_sqlite

    observations = []
    points = []
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER):
            visible, commands = population(d, seed)
            observations.append(
                dict(domain=d, seed=seed, source=_sha(_strict(visible)), install=_sha(compact(commands)))
            )
            for i in range(4):
                first = grounded_python.answer(d, i, visible)
                second = grounded_sqlite.answer(d, i, visible)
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
    previous = json.loads((ROOT.parent / "portable-five/inputs.json").read_text(encoding="utf-8"))
    paths = {BASE / key for key in previous["inputs"] if key.startswith("packages/engine/")}
    for name in (
        "grounded_five",
        "grounded_inputs",
        "grounded_filters",
        "grounded_python",
        "grounded_sqlite",
        "grounded_counterexamples",
        "bound_path",
        "bound_check",
        "portable_capture",
        "portable_score",
        "portable_study",
        "portable_truth",
        "portable_replay",
    ):
        paths.add(Path(__file__).resolve().with_name(name + ".py"))
    for name in ("protocol.md", "requests.json", "questions.json", "gaps.json", "targets.json"):
        paths.add(ROOT / name)
    return dict(
        candidate="f31c235",
        inputs={p.relative_to(BASE).as_posix(): _sha(p.read_text(encoding="utf-8")) for p in sorted(paths)},
    )
