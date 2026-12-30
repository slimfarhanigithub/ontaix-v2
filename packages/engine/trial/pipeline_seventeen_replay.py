"""Verify the frozen source manifest, the two references and all observed audit evidence offline."""

import json
from collections.abc import Callable
from pathlib import Path

from trial import pipeline_seventeen_bound
from trial.end_to_end import require
from trial.pipeline_seventeen_inputs import ROOT, population
from trial.pipeline_seventeen_score import evaluate
from trial.pipeline_seventeen_study import locked_inputs
from trial.postgres_load import _sha

_AUDIT = pipeline_seventeen_bound.module("pipeline_seven_audit")


def audit(root: Path = ROOT, inputs: Callable = locked_inputs, populations: Callable = population):
    """Both results of an archive, rebuilt from its saved events. `inputs` gives the locked
    inputs for the text and the digest of the decisions, `populations` the rows of a business
    and a seed; the defaults are those of the registered study."""
    pins = json.loads((root / "pins.json").read_text(encoding="utf-8"))
    require(
        pins["candidate"] == json.loads((root / "requests.json").read_text(encoding="utf-8"))["candidate"]
    )
    files = {"decisions.jsonl", "observations.jsonl", "results.json", "stress.json"}
    require(pins["files"].keys() == files)
    data = {}
    for name in sorted(files):
        raw = (root / name).read_text(encoding="utf-8")
        require(_sha(raw) == pins["files"][name])
        data[name] = raw
    events = list(map(json.loads, data["observations.jsonl"].splitlines()))
    locked = inputs(data["decisions.jsonl"], pins["files"]["decisions.jsonl"])
    result, extra = _AUDIT.reproduce(locked, events, pins["split"], populations)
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
    print("Questions with a wrong figure", verdict["wrong_questions"])
    print("Criteria", verdict["criteria"], "Qualifies", verdict["qualifies"])
    print("Reported, decides nothing", verdict["reported"])
    print("Verified", primary["events"] + stress["events"], "audit events")
