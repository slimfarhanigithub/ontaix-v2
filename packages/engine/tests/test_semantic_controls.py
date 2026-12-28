"""Known-answer compiler checks. A forced approval earns no model or blind credit."""

import json

from trial import grounded_inputs as prior
from trial.framework_compare import payload
from trial.meter_score import verify_event
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha
from trial.semantic_path import decide
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect


def test_all_108_known_answers_through_validated_audited_plans():
    raw = (BASE / "docs/trials/T-001/semantic-five/controls.jsonl").read_text(encoding="utf-8")
    assert _sha(raw) == "1c4d8f1b6a91c3609eb370fa748017636416b4ff261b173c553a9d2eca798168"
    stream = map(json.loads, raw.splitlines())
    jobs, _ = prior.registered()
    data = {(j["domain"], j["index"]): j for j in jobs[:75:5]}
    primary, witness = prior.targets()
    seen = set()
    event = next(stream)
    assert event["schema"] == "memory" and len(event["audit"]) == 1
    verify_event(event["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    for d in DOMAINS:
        queries = []
        for i in range(5):
            q = data[d, i]["question"]
            result = decide(q, payload('{"accept":true}'), binding(d))
            if i == 4:
                assert result.attempted and result.sql is None
            else:
                assert result.sql
                queries.append(result.sql)
        for seed in (*SEEDS, COUNTER):
            snapshot(next(stream), d, seed, seen, True, fixture=prior.population)
            for i, sql in enumerate(queries):
                item = next(stream)
                assert (item["domain"], item["seed"], item["position"]) == (d, seed, i)
                assert item["job"] == _sha(compact(data[d, i]))
                target = (witness if seed == COUNTER else primary)[d, i, seed]
                assert target[0] == target[1]
                assert inspect(item, sql, seen, target[0])["verdict"] == "correct"
    assert next(stream, None) is None and len(seen) == 757
