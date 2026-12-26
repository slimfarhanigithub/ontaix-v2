"""Audit the bounded supplement separately from the original high-range transfers."""

import json
from pathlib import Path

from trial.holdout_requests import verified
from trial.integer_requests import DOMAINS
from trial.integer_supplement import SEEDS, fingerprint, populations, targets
from trial.integer_transfer_replay import reconcile
from trial.postgres_load import _check

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/integer-supplement"
PIN = "faa01e5ad81f02d554125c951f34368eb79f6b93cb0b77ef5a484f37ee71d76d"
ARCHIVE = "039c33e281f00b71d19684158a01e2f1bf9fe01ea6eecfa6440a77bb86b02e12"


def replay() -> dict:
    _check(fingerprint() == PIN)
    _check((ROOT / "protocol.md").read_text(encoding="utf-8").count(PIN) == 1)
    groups = {"supplement": {d: SEEDS for d in DOMAINS}}
    return reconcile(verified("controls.jsonl", ARCHIVE, folder=ROOT), populations(), targets, groups)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, allow_nan=False))
