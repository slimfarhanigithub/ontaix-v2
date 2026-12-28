"""Run or audit the hosted comparison using its own registered releases and witnesses."""

from __future__ import annotations

import json
from pathlib import Path

from trial import pipeline_seven as seven
from trial import pipeline_seven_model as hosted
from trial import pipeline_seven_score as score
from trial.end_to_end import require
from trial.pipeline_seven_inputs import ROOT, manifest, refusals, registered, targets
from trial.postgres_load import _sha

MANIFEST = "0000000000000000000000000000000000000000000000000000000000000000"


def locked():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == MANIFEST and json.loads(raw) == manifest())
    return registered()


def generate(out: Path, interpreters: dict[str, Path], send: hosted.Send, ledger: hosted.Ledger) -> int:
    jobs, pins = locked()
    with seven.Peers(interpreters) as peers:
        return seven.generate(out, jobs, pins, peers, send, ledger)


def collect(out: Path, interpreters: dict[str, Path]) -> list[dict]:
    jobs, pins = locked()
    with seven.Peers(interpreters) as peers:
        return seven.collect(out, jobs, pins, peers)


def locked_inputs(raw: str, digest: str):
    jobs, pins = locked()
    rows = score.locked(jobs, pins["order"], raw, digest)
    seven.confirm_all(jobs, rows)
    return jobs, rows, refusals(), *targets()
