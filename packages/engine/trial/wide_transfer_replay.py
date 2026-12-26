"""Replay both versions on all 108 scoped populations, including the original opportunities."""

from __future__ import annotations

import json
from pathlib import Path

from trial import wide_transfer_study as study
from trial.holdout_requests import verified
from trial.postgres_load import _check
from trial.transfer_replay import reconcile

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/wide-transfer"
PIN = "a662709fbd5dd390bc857103287501e3f189be6070259dfa384dbbe03a81e188"
ARCHIVE = "310100a946e6ae5fe6f0e2178d66177526152a1180b7ed1518cbbc4a9f3ebea7"


def replay() -> dict:
    _check(study.fingerprint() == PIN and (ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    return reconcile(
        verified("controls.jsonl", ARCHIVE, folder=ROOT),
        seeds=study.SEEDS,
        inputs=study.fixture,
        reference=study.targets,
        register=study.attempts(),
        runs=study.runs(),
    )


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
