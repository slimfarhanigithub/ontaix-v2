"""Verify the frozen source manifest, the two references and all observed audit evidence offline."""

import json

from trial.end_to_end import require
from trial.paired_screen import evaluate
from trial.pipeline_seven_audit import reproduce
from trial.pipeline_seven_inputs import ROOT, load, population
from trial.pipeline_seven_study import locked_inputs
from trial.postgres_load import _sha


def audit():
    pins = load("pins.json")
    require(pins["candidate"] == load("requests.json")["candidate"])
    files = {"decisions.jsonl", "observations.jsonl", "results.json", "stress.json"}
    require(pins["files"].keys() == files)
    data = {}
    for name in sorted(files):
        raw = (ROOT / name).read_text(encoding="utf-8")
        require(_sha(raw) == pins["files"][name])
        data[name] = raw
    events = list(map(json.loads, data["observations.jsonl"].splitlines()))
    inputs = locked_inputs(data["decisions.jsonl"], pins["files"]["decisions.jsonl"])
    result, extra = reproduce(inputs, events, pins["split"], population)
    require(result == json.loads(data["results.json"]) and extra == json.loads(data["stress.json"]))
    summary = evaluate(result, extra)
    require(all(v["correct"] == result["arms"][arm]["correct"] for arm, v in summary["arms"].items()))
    return result, extra


if __name__ == "__main__":
    primary, stress = audit()
    verdict = evaluate(primary, stress)
    print(
        "Scores with witnesses",
        {k: (v["correct"], v["including_witness"]) for k, v in verdict["arms"].items()},
    )
    print("Criteria", verdict["criteria"], "Qualifies", verdict["qualifies"])
    print("Verified", primary["events"] + stress["events"], "audit events")
