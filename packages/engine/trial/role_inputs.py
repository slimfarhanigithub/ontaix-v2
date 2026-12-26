"""Inputs and independent answers for the five-way wording comparison.

Only the original question, released schema and operation formats reach the model.
The reference tables are synthetic. Recompute the witnesses separately.
"""

from __future__ import annotations

import json
from pathlib import Path

from trial import field_calibration, semantic_inputs, semantic_study
from trial.bound_check import registered as development
from trial.end_to_end import require
from trial.grounded_inputs import registered as previous
from trial.portable_requests import schedule
from trial.portable_truth import BASE, inputs
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

ROOT = BASE / "docs/trials/T-001/role-five"
ORDER = "e5381948e8097dc2841ebe1e7eafba46ccceac9aae4a824d3a9149f824f40af3"


def registered():
    raw = (ROOT / "requests.json").read_text(encoding="utf-8")
    require(_sha(raw) == ORDER)
    pins = json.loads(raw)
    require(pins["candidate"] == "d7cbcbc" and len(pins["order"]) == 90)
    earlier, _, history, _ = inputs()
    history.update(r["question"] for r in earlier + development() + previous()[0])
    calibration = (ROOT.parent / "model-calibration/questions.json").read_text(encoding="utf-8")
    history.update(q["question"] for q in json.loads(calibration))
    history.update(j["question"] for j in semantic_inputs.registered()[0])
    history.update(j["question"] for j in field_calibration.registered()[0])

    require(_sha(compact(sorted(history))) == pins["history"])
    text = (ROOT / "questions.json").read_text(encoding="utf-8")
    require(_sha(text) == pins["questions"])
    jobs = schedule(json.loads(text), history)
    require(_sha(compact(jobs)) == pins["jobs"])
    return jobs, {k: pins[k] for k in ("jobs", "order")}


def manifest():
    semantic_study.locked()
    paths = {BASE / key for key in semantic_inputs.manifest()["inputs"]}
    for name in (
        "role_path",
        "role_five",
        "role_comparison",
        "role_interval",
        "role_rows",
        "role_binding",
        "role_inputs",
        "semantic_study",
        "field_path",
        "field_predicates",
        "field_groups",
        "field_calibration",
        "field_interval",
        "relation_path",
        "relation_rows",
        "relation_program",
        "relation_groups",
        "relation_terms",
        "relation_time",
    ):
        paths.add(Path(__file__).resolve().with_name(name + ".py"))
    for name in ("protocol.md", "questions.json", "requests.json"):
        paths.add(ROOT / name)
    paths.add(ROOT.parent / "relational-clauses/language-questions.json")
    return dict(
        candidate="d7cbcbc",
        inputs={p.relative_to(BASE).as_posix(): _sha(p.read_text(encoding="utf-8")) for p in sorted(paths)},
    )
