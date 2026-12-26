"""Exercise compiled plans on three closed banks. There is no model feedback or fresh score."""

from __future__ import annotations

import json

from trial import grounded_inputs, portable_truth, semantic_inputs
from trial.end_to_end import require
from trial.framework_compare import payload
from trial.meter_score import verify_event
from trial.portable_fixtures import DOMAINS, binding
from trial.postgres_load import _sha
from trial.relation_path import decide
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect


def fixture(d: int, slot: int):
    """Two studies shared primary rows. Each has a separate stress population."""
    require(type(slot) is int and 0 <= slot <= 18)
    if slot < 9:
        return portable_truth.population(d, slot)
    if slot == 9:
        return grounded_inputs.population(d, 8)
    return semantic_inputs.population(d, slot - 10)


def schedule():
    baseline, _, _, _ = portable_truth.inputs()
    grounded, _ = grounded_inputs.registered()
    semantic, _ = semantic_inputs.registered()
    banks = [baseline, grounded[:75:5], semantic[:75:5]]
    answers = [
        portable_truth.targets() | portable_truth.targets(True),
        *(a | b for a, b in (grounded_inputs.targets(), semantic_inputs.targets())),
    ]
    accepted = {}
    for bank, items in enumerate(banks):
        for row in items:
            d, i = row["domain"], row["index"]
            selection = decide(row["question"], payload('{"accept":true}'), binding(d))
            require(selection.attempted)
            if i == 4:
                require(selection.sql is None)
                continue
            if selection.sql:
                accepted[bank, d, i] = dict(job=_sha(compact(row)), sql=selection.sql, index=i)
    expected = {(b, d, i) for b in range(3) for d in DOMAINS for i in range(4) if i < 3 or b == 1}
    require(set(accepted) == expected)
    result = []
    for d in DOMAINS:
        for slot in range(19):
            if slot < 8:
                require(fixture(d, slot) == grounded_inputs.population(d, slot))
                sources = [(0, slot), (1, slot)]
            elif slot < 10:
                sources = [(slot - 8, 8)]
            else:
                sources = [(2, slot - 10)]
            for bank, seed in sources:
                for i in range(4):
                    if (bank, d, i) not in accepted:
                        continue
                    a, b = answers[bank][d, i, seed]
                    require(type(a) is type(b) is int and a == b)
                    case = dict(accepted[bank, d, i], expected=a, bank=bank)
                    result.append((d, slot, bank * 4 + i, case))
    require(len(result) == 270)
    return result


def verify(raw: str, pin: str) -> dict:
    require(_sha(raw) == pin)
    stream = map(json.loads, raw.splitlines())

    def take():
        row = next(stream, None)
        if type(row) is not dict:
            raise ValueError("Missing or malformed event")
        require(type(row.get("audit")) is list)
        require(all(type(event) is dict for event in row["audit"]))
        return row

    setup = take()
    require(setup["schema"] == "memory" and len(setup["audit"]) == 1)
    seen = set()
    verify_event(setup["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    active = set()
    results = {}
    for d, slot, pos, case in schedule():
        if (d, slot) not in active:
            snapshot(take(), d, slot, seen, True, fixture=fixture)
            active.add((d, slot))
        row = take()
        require((row["domain"], row["seed"], row["position"], row["job"]) == (d, slot, pos, case["job"]))
        outcome = inspect(row, case["sql"], seen, case["expected"])["verdict"]
        results[outcome] = results.get(outcome, 0) + 1
    end = object()
    require(next(stream, end) is end)
    return dict(events=len(seen), populations=len(active), outcomes=results)
