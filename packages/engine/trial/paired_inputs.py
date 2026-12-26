"""Question identities, authorized paired populations and independent numerical references."""

from __future__ import annotations

import json
import re
from pathlib import Path

from trial import paired_population, portable_fixtures, role_inputs, role_replay
from trial.end_to_end import require
from trial.paired_history import history
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/paired-five"
CANDIDATE = "b69aae7"
ORDER = "d3d00e64df4ce20430f92fd20bb0d81d9f92da422fa87adbcb599bd228136dd8"


def registered():
    raw = (ROOT / "requests.json").read_text(encoding="utf-8")
    require(_sha(raw) == ORDER)
    pins = json.loads(raw)
    require(pins["candidate"] == CANDIDATE and len(pins["order"]) == 90)
    known = history()
    require(_sha(compact(sorted(known))) == pins["history"])
    text = (ROOT / "questions.json").read_text(encoding="utf-8")
    require(_sha(text) == pins["questions"])
    jobs = schedule(json.loads(text), known)
    require(_sha(compact(jobs)) == pins["jobs"])
    return jobs, {k: pins[k] for k in ("jobs", "order")}


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    from ontaix_engine.analytics.related import RelatedRelease
    from trial import paired_counterexamples
    from trial.related_data import validate_rows
    from trial.related_fixture import commands, install, project, scoped
    from trial.typed_reference import is_flag
    from trial.typed_requests import TYPES

    require(type(d) is int and d in DOMAINS and type(seed) is int)
    if seed != COUNTER:
        return paired_population.population(d, seed)
    parents, details = paired_counterexamples.population(d)
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= 80 and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 4200 + d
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
    from trial import paired_python, paired_sqlite

    observations = []
    points = []
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER):
            visible, commands = population(d, seed)
            observations.append(
                dict(domain=d, seed=seed, source=_sha(_strict(visible)), install=_sha(compact(commands)))
            )
            for i in range(4):
                first = paired_python.answer(d, i, visible)
                second = paired_sqlite.answer(d, i, visible)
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
    files = {BASE / key for key in role_inputs.manifest()["inputs"]}
    extra = ROOT.parent / "subject-calibration/requests.json"
    files.add(extra)
    require(
        _sha(extra.read_text(encoding="utf-8"))
        == "8963be82f8b2be1f48494fc1f156b832af1960cf291f48c78c0027d94dfdc2c0"
    )
    known = json.loads(extra.read_text(encoding="utf-8"))["sources"]
    for name, pin in {**role_replay.REGISTERED, **known}.items():
        p = folder / name
        require(_sha(p.read_text(encoding="utf-8")) == pin)
        files.add(p)
    for name in (
        "role_replay",
        "paired_inputs",
        "paired_history",
        "paired_five",
        "paired_python",
        "paired_sqlite",
        "paired_counterexamples",
        "paired_population",
        "paired_screen",
        "paired_study",
    ):
        files.add(folder / (name + ".py"))
    for name in ("protocol.md", "requests.json", "questions.json", "gaps.json", "targets.json"):
        files.add(ROOT / name)
    pins = {}
    for p in sorted(files):
        raw = p.read_text(encoding="utf-8")
        if p == folder / "paired_study.py":
            # The checker stores the final digest. Normalize only this self-reference.
            raw, n = re.subn('(?m)^MANIFEST = "[a-f0-9]{64}"$', 'MANIFEST = "' + "0" * 64 + '"', raw)
            require(n == 1)
        pins[p.relative_to(BASE).as_posix()] = _sha(raw)
    return dict(candidate=CANDIDATE, inputs=pins)
