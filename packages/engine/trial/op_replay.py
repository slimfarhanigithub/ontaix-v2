"""Verify operation transfer offline. No model, server or database access."""

import json

from trial.end_to_end import require
from trial.op_inputs import ROOT
from trial.op_plan_audit import reproduce
from trial.paired_screen import evaluate
from trial.postgres_load import _sha

PINS = {
    "decisions.jsonl": "447b7170375d6b6d8b9bb1ca85e48a1582ccafda105bab77344c3e707789a976",
    "results.json": "a02da780eb28af908139099612c55a93b59a9da2dcd70e59562b1e3c70b6001a",
    "stress.json": "f0aff603aa90148774bb0386cad7b8bdf243413c0fd28b27583cf8cfc901a386",
    "observations.jsonl": "528d74ede12036764523f3305c90cf359746b173ff9c2dfdf1ee6016651bab7f",
}
SPLIT = 281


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
