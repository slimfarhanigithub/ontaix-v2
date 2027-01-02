"""Reproduce the scores without private model replies or a live database."""

import json
from pathlib import Path

from trial.end_to_end import require
from trial.postgres_load import _sha
from trial.role_inputs import ROOT
from trial.role_screen import offered, screen
from trial.role_study import reproduce

# Additional files verified directly against the pre-inference commit 69d773d.
REGISTERED = {
    "role_study.py": "f67ca6c92f76312ffa6f2b228e8ca55e79fed3d0f297d4543bed5a515fd6327a",
    "meter_score.py": "b6b05c93923107c742bc5dad360112e2a28036164aeda0ab84a24096b28c14aa",
    "local_answers.py": "753892798555401d77ae2076555cb3492a002f16171f62d96d121f199e5f8ad8",
    "admission_run.py": "8e339295d94b55ef7d280078b003509f7c1fc34a54e34f1e45e170b826935c1f",
    "trino_source.py": "e603ff22df2aa80ddc8f0816dc6aa0e81245adf61577ca8cf7b1857b09ffa5e9",
    "trino/rules.json": "89be053b5140c464d9a51ac496b14278d73e9fcd7a39161b729936c02bf00c0b",
    "trino/resource-groups.json": "0edc3bf19c9a327c7b2c186dceb0cd60ed7fc34219558780437f43516acabfee",
    "trino/resource-groups.properties": "e5d6a2267c0008481f9ff25cf5991454a45a09a793517f02bf7654b5021e0f7f",
    "trino/access-control.properties": "1313712c61a1502afd2b33cec66609f1fde5b7cd02a5e47a07cda31f08d1ea91",
    "trino/event-listener.properties": "3c363aaed1b754588958b92c7bc394c17c592479a48fc996ab3ed07303eb3801",
}
PINS = {
    "decisions.jsonl": "ccaf5352165e2717f96605c52cba97023a67beb0e731036f91bd7192c6d9c049",
    "observations.jsonl": "bae609aa4aa13058135b3492028baad84055915ec42b061cf8dd6f5c2dbff1d9",
    "results.json": "8be69b15c8b56dac493af7274eeb9ea61f99b73c94e9bc2f753d7776aa9bc7a2",
    "stress.json": "5386fb7703ad3df8cfc31efc15d69ec60fb947c49ee0c238a4b2f761f8349635",
}
SPLIT = 257


def audit() -> tuple[dict, dict]:
    for name, pin in REGISTERED.items():
        path = Path(__file__).parent / name
        require(_sha(path.read_text(encoding="utf-8")) == pin)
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
    return result, extra


if __name__ == "__main__":
    primary, stress = audit()
    print({name: r["correct"] for name, r in primary["arms"].items()})
    print("Native alternatives to abstention", offered())
    print("Development screen", screen(primary, stress))
    print("Verified", primary["events"] + stress["events"], "audit events")
