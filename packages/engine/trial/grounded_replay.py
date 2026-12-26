"""Reproduce the scores without private model replies or a live database."""

import json

from trial.end_to_end import require
from trial.grounded_inputs import ROOT
from trial.grounded_study import reproduce
from trial.postgres_load import _sha

PINS = {
    "decisions.jsonl": "7317be27021e259024edf5bdf5f4bf38d09dd6291d6331a6da1e22a3688b7ad3",
    "observations.jsonl": "f94300a931ffc47e9fa1f48614ee608f1aca460e3a293957180ca93f3b43a264",
    "results.json": "e8da84fed34d74c014f027a0e27f40df371a1d54fd45aa03f05408f75e3e2fa8",
    "stress.json": "f258aa1ce21a194078d70a92aa2ddb01aa09860be6da8e45c2b32f83bbf2b5e7",
}
SPLIT = 289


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
