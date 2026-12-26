"""Verify the old banks for a duplicate check. Never include them in a model request."""

import json

from trial import field_calibration, role_inputs, semantic_inputs
from trial.bound_check import registered as development
from trial.end_to_end import require
from trial.grounded_inputs import registered as previous
from trial.portable_truth import inputs
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def history() -> set[str]:
    earlier, _, known, _ = inputs()
    known.update(r["question"] for r in earlier + development() + previous()[0])
    path = role_inputs.ROOT.parent / "model-calibration/questions.json"
    known.update(q["question"] for q in json.loads(path.read_text(encoding="utf-8")))
    known.update(j["question"] for j in semantic_inputs.registered()[0])
    known.update(j["question"] for j in field_calibration.registered()[0])
    jobs, _ = role_inputs.registered()
    prior = json.loads((role_inputs.ROOT / "requests.json").read_text(encoding="utf-8"))
    require(_sha(compact(sorted(known))) == prior["history"])
    count = len(known)
    known.update(j["question"] for j in jobs)
    require(len(known) == count + 15)
    return known
