"""Reproduce the scores without private model replies or a live database."""

import json

from trial.end_to_end import require
from trial.postgres_load import _sha
from trial.semantic_inputs import ROOT
from trial.semantic_study import reproduce

PINS = {
    "decisions.jsonl": "470ef9c28303e67c1196d212880423cdd88f2944a8f58ab9042c2967f1bd5330",
    "observations.jsonl": "38a1dc4b7747315b1e57038f7984db2ecd2449918a0fdae3e128552a376c7361",
    "results.json": "28120f0aadc5cba4943deab0bfd8851d01447316d217672e6b33e1102a529034",
    "stress.json": "4b24ab959a00e99469f635d9c8324161cac4f54d7c5f504e89b509a86e1feef0",
}
SPLIT = 225


def audit() -> tuple[dict, dict]:
    data = {}
    for file, pin in PINS.items():
        raw = (ROOT / file).read_text(encoding="utf-8")
        require(_sha(raw) == pin)
        data[file] = raw
    events = list(map(json.loads, data["observations.jsonl"].splitlines()))
    result, extra = reproduce(data["decisions.jsonl"], PINS["decisions.jsonl"], events, SPLIT)
    require(result == json.loads(data["results.json"]) and extra == json.loads(data["stress.json"]))
    return result, extra


if __name__ == "__main__":
    primary, stress = audit()
    print({name: r["correct"] for name, r in primary["arms"].items()})
    print("Verified", primary["events"] + stress["events"], "audit events")
