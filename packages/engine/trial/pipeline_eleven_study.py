"""Run or audit the seventh comparison using its own registered releases and witnesses."""

from __future__ import annotations

import json
from pathlib import Path

from trial import pipeline_eleven_bound
from trial import pipeline_seven_model as hosted
from trial.end_to_end import require
from trial.pipeline_eleven_inputs import ROOT, manifest, refusals, registered, targets
from trial.postgres_load import _sha

MANIFEST = "e1a217401de70ab88ad3f0de2a17ebd006e31fa0c91af9aedca44f68ce422dfb"

seven = pipeline_eleven_bound.module("pipeline_seven")
score = pipeline_eleven_bound.module("pipeline_seven_score")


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
