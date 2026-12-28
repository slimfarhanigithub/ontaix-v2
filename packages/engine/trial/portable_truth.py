"""Study inputs after the portable candidate freeze. No handler has access to target functions."""

import json
from pathlib import Path

from trial.end_to_end import require
from trial.integer_requests import opportunities
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

BASE = Path(__file__).resolve().parents[3]
ROOT = BASE / "docs/trials/T-001/portable-five"
COUNTER = 8
ORDER_SHA = "597a2146ac322934e24d30e5647e7e6bc36c11c9257d3ad811c23565bb1e6dd0"


def inputs():
    raw = (ROOT / "requests.json").read_text(encoding="utf-8")
    require(_sha(raw) == ORDER_SHA)
    pins = json.loads(raw)
    require(pins["candidate"] == "21d96a2" and len(pins["order"]) == 90)
    history = {r["question"] for r in opportunities()}
    for name in ("local-frameworks", "combined-five", "end-to-end-five", "group-five"):
        old = json.loads((ROOT.parent / name / "questions.json").read_text(encoding="utf-8"))
        history.update(r["question"] for r in old)
    require(_sha(compact(sorted(history))) == pins["history"])
    bank = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    gaps = json.loads((ROOT / "gaps.json").read_text(encoding="utf-8"))
    require(_sha(compact(schedule(bank, history))) == pins["jobs"])
    require(set(gaps) == set(map(str, DOMAINS)))
    return bank, gaps, history, pins


def population(d: int, seed: int) -> tuple[tuple[list[tuple], ...], list[list[tuple[str, str]]]]:
    from ontaix_engine.analytics.related import RelatedRelease
    from trial import portable_counterexamples, portable_fixtures
    from trial.related_data import validate_rows
    from trial.related_fixture import commands, install, project, scoped
    from trial.typed_reference import is_flag
    from trial.typed_requests import TYPES

    require(type(d) is int and d in DOMAINS and type(seed) is int)
    if seed != COUNTER:
        return portable_fixtures.population(d, seed)
    parents, details = portable_counterexamples.population(d)
    source = portable_fixtures.binding(d)
    r = source.detail if isinstance(source, RelatedRelease) else source
    require(0 < len(details) <= 80 and len({row[0] for row in details}) == len(details))
    require(
        all(row[3] in dict(r.states).values() and row[8] is is_flag(row[6], r.definition) for row in details)
    )
    require(any(row[7] not in r.permitted_areas for row in details))
    index = 2700 + d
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


def targets(counter: bool = False):
    from trial import portable_truth_python, portable_truth_sqlite

    values = {}
    for d in DOMAINS:
        for seed in (COUNTER,) if counter else SEEDS:
            visible, _ = population(d, seed)
            for i in range(4):
                first = portable_truth_python.answer(d, i, visible)
                second = portable_truth_sqlite.answer(d, i, visible)
                require(type(first) is type(second) is int and first == second)
                values[d, i, seed] = (first, second)
    return values
