"""Known development cases, two independent reference implementations and authorized fixtures."""

from __future__ import annotations

import json

from trial import paired_inputs, portable_fixtures
from trial.end_to_end import require
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha, _strict
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/clause-calibration"


def numerical(job: dict) -> bool:
    return job["index"] < (4 if job["variant"] == 0 else 5)


def absent(job: dict) -> bool:
    return job["index"] == (4 if job["variant"] == 0 else 5)


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    from ontaix_engine.analytics.related import RelatedRelease
    from trial import clause_witness
    from trial.related_data import validate_rows
    from trial.related_fixture import commands, install, project, scoped
    from trial.typed_reference import is_flag
    from trial.typed_requests import TYPES

    require(type(d) is int and d in DOMAINS and type(seed) is int)
    if seed != 9:
        return paired_inputs.population(d, seed)
    parents, details = clause_witness.population(d)
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= 80 and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 4300 + d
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
    from trial import clause_python, clause_sqlite

    observed = []
    expected = []
    for d in DOMAINS:
        for seed in (*SEEDS, 9):
            visible, commands = population(d, seed)
            observed.append(
                dict(domain=d, seed=seed, source=_sha(_strict(visible)), install=_sha(compact(commands)))
            )
            for i in range(5):
                a = clause_python.answer(d, i, visible)
                b = clause_sqlite.answer(d, i, visible)
                if type(a) is not int or type(b) is not int or a != b or (seed == 9 and not a):
                    raise ValueError(f"Bad contrast reference pair for {d} {i} {seed} {a} {b}")
                expected.append(dict(domain=d, seed=seed, index=i, value=a))
    return dict(populations=observed, targets=expected)


def targets():
    first, second = paired_inputs.targets()
    prior = {(*k, 0): pair[0] for k, pair in (first | second).items()}
    recalculated = values()
    require(recalculated == json.loads((ROOT / "targets.json").read_text(encoding="utf-8")))
    added = {(p["domain"], p["index"], p["seed"], 1): p["value"] for p in recalculated["targets"]}
    require(len(prior) == 108 and len(added) == 135)
    return prior | added


def schedule(rows):
    expected = targets()
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER, 9):
            for i, row in enumerate(rows):
                if row["domain"] != d or row["kind"] != "sql" or not numerical(row):
                    continue
                if seed >= COUNTER and seed != COUNTER + row["variant"]:
                    continue
                yield d, seed, i, dict(row, expected=expected[d, row["index"], seed, row["variant"]])
