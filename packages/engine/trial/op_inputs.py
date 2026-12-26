"""Question identities, authorized operation populations and independent numerical references."""

from __future__ import annotations

import json
import re
from pathlib import Path

from trial import frame_calibration, frame_replay, intent_inputs, op_population, portable_fixtures
from trial.end_to_end import require
from trial.intent_inputs import history as earlier_history
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/operation-five"
CANDIDATE = "7aec9bc"
ORDER = "64dd19e9db1b0b0e38b68b2222761d4a13e471b1ac9f8ae50e1cf3d425c59fca"


def history() -> set[str]:
    earlier = earlier_history()
    count = len(earlier)
    cases, _, _ = frame_calibration.registered()
    earlier.update(c["question"] for c in cases)
    require(len(earlier) == count + 30)
    return earlier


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
    from trial import op_counterexamples
    from trial.related_data import validate_rows
    from trial.related_fixture import commands, install, project, scoped
    from trial.typed_reference import is_flag
    from trial.typed_requests import TYPES

    require(type(d) is int and d in DOMAINS and type(seed) is int)
    if seed != COUNTER:
        return op_population.population(d, seed)
    parents, details = op_counterexamples.population(d)
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= 80 and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 4900 + d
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
    from trial import op_python, op_sqlite

    observations = []
    points = []
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER):
            visible, commands = population(d, seed)
            observations.append(
                dict(domain=d, seed=seed, source=_sha(_strict(visible)), install=_sha(compact(commands)))
            )
            for i in range(4):
                first = op_python.answer(d, i, visible)
                second = op_sqlite.answer(d, i, visible)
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
    files = {BASE / key for key in intent_inputs.manifest()["inputs"]}
    extra = frame_replay.ROOT / "requests.json"
    files.add(extra)
    verified = frame_replay.read(extra, frame_replay.INPUTS)
    require(json.loads(verified) == frame_calibration.registered()[2])
    for name, pin in json.loads(verified)["sources"].items():
        p = (folder if name.endswith(".py") else extra.parent) / name
        require(_sha(p.read_text(encoding="utf-8")) == pin)
        files.add(p)
    for name in (
        "frame_replay",
        "op_five",
        "op_population",
        "op_inputs",
        "op_python",
        "op_sqlite",
        "op_counterexamples",
        "op_study",
        "intent_inputs",
        "intent_study",
        "paired_screen",
    ):
        files.add(folder / (name + ".py"))
    for name in ("protocol.md", "requests.json", "questions.json", "gaps.json", "targets.json"):
        files.add(ROOT / name)
    pins = {}
    for p in sorted(files):
        raw = p.read_text(encoding="utf-8")
        if p == folder / "op_study.py":
            # The checker stores the final digest. Normalize only this self-reference.
            raw, n = re.subn('(?m)^MANIFEST = "[a-f0-9]{64}"$', 'MANIFEST = "' + "0" * 64 + '"', raw)
            require(n == 1)
        pins[p.relative_to(BASE).as_posix()] = _sha(raw)
    return dict(candidate=CANDIDATE, inputs=pins)
