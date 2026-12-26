"""Audit the archived and optional compilers against all 76 calendar and signed populations."""

from __future__ import annotations

import json
from pathlib import Path

from trial import calendar_study as study
from trial.holdout_requests import verified
from trial.postgres_load import _check
from trial.transfer_replay import reconcile

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/calendar-transfer"
PIN = "85b50ad0fe4abcd44794c1dd788c6a0926be23502d66e62e768736c2ae2b8494"
ARCHIVE = "5fb88b5f70d62763544626b3c74000c29cfc2b439c208282bec959f29d18c075"


def replay() -> dict:
    _check(study.fingerprint() == PIN)
    return reconcile(
        verified("controls.jsonl", ARCHIVE, folder=ROOT),
        seeds=study.SEEDS,
        inputs=study.fixture,
        reference=study.targets,
        register=study.attempts(),
        runs=study.entries(),
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
