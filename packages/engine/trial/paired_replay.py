"""Verify the paired study offline. No model, server or database access."""

import json

from trial.end_to_end import require
from trial.paired_inputs import ROOT
from trial.paired_screen import evaluate
from trial.paired_study import reproduce
from trial.postgres_load import _sha

PINS = {
    "decisions.jsonl": "23dbce8138dbdc65eb0bab581ef5e1b82940e4db3eec4721e2fb33973be20570",
    "results.json": "70297fbc6c60c57128d5ed72c7bb50f6468151fed5bd0871c84820be13572e33",
    "stress.json": "5de18e0fcbc45063f921b78673062af8fb001849e83985843b65003365601601",
    "observations.jsonl": "663f1d41e55c4982f63b6421886803f6fa2aa102d4a77e1cf71439404486db73",
}
SPLIT = 185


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
