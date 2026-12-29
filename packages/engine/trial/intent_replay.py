"""Verify intent transfer offline. No model, server or database access."""

import json

from trial.end_to_end import require
from trial.intent_inputs import ROOT
from trial.intent_study import reproduce
from trial.paired_screen import evaluate
from trial.postgres_load import _sha

PINS = {
    "decisions.jsonl": "a0a8a8358621cac8e811747da360f30a3deb34a8521bacaeeab16c9ad3b88578",
    "results.json": "dd6cc05cf7b7fbeef240d41eea8c7c8146e480d22bf962eacf2e7fbc29415568",
    "stress.json": "8bc7d5725042bb696281ca8a68b9bcbd34f73d9fc8a9d2a74b8c0df120f954ef",
    "observations.jsonl": "89245eaa69b312de5270fb623bce9c348fb368e5293714468002c11a1db43dc3",
}
SPLIT = 153


def audit() -> tuple[dict, dict]:
    data = {}
    for file, pin in PINS.items():
        raw = (ROOT / file).read_text(encoding="utf-8")
        require(_sha(raw) == pin)
        data[file] = raw
    for line in data["decisions.jsonl"].splitlines():
        row = json.loads(line)
        if row["kind"] not in ("incomplete", "error"):
            require(row["text_sha"] == row["digest"])
    events = list(map(json.loads, data["observations.jsonl"].splitlines()))
    result, extra = reproduce(data["decisions.jsonl"], PINS["decisions.jsonl"], events, SPLIT)
    require(result == json.loads(data["results.json"]) and extra == json.loads(data["stress.json"]))
    summary = evaluate(result, extra)
    require(all(v["correct"] == result["arms"][arm]["correct"] for arm, v in summary["arms"].items()))
    return result, extra


if __name__ == "__main__":
    primary, stress = audit()
    verdict = evaluate(primary, stress)
    print(
        "Primary, including witness",
        {k: (v["correct"], v["including_witness"]) for k, v in verdict["arms"].items()},
    )
    print("Qualifies for replication", verdict["qualifies"])
    print("Verified", primary["events"] + stress["events"], "audit events")
