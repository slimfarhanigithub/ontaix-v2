"""Run or audit the second multistage comparison using its own registered releases and witnesses."""

from __future__ import annotations

import json
from pathlib import Path

from trial import pipeline_six as six
from trial import portable_score as score
from trial.end_to_end import require
from trial.pipeline_six_inputs import ROOT, manifest, refusals, registered, targets
from trial.portable_fixtures import DOMAINS
from trial.portable_replay import order
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha

MANIFEST = "0000000000000000000000000000000000000000000000000000000000000000"


def locked():
    raw = (ROOT / "inputs.json").read_text(encoding="utf-8")
    require(_sha(raw) == MANIFEST and json.loads(raw) == manifest())
    return registered()


def generate(cpu: Path, out: Path, interpreters: dict[str, Path]):
    jobs, pins = locked()
    six.generate(cpu, out, jobs, pins, interpreters)


def confirmed(jobs, rows):
    six.confirm_all(jobs, rows)


def collect(out: Path, interpreters: dict[str, Path]):
    jobs, pins = locked()
    rows = six.collect(out, jobs, pins, interpreters)
    confirmed(jobs, rows)
    return rows


def locked_inputs(raw, digest):
    jobs, pins = locked()
    rows = score.locked(jobs, pins["order"], raw, digest)
    confirmed(jobs, rows)
    gaps = refusals()
    return jobs, rows, gaps, *targets()


def additional(jobs, rows, extra, execute):
    """Challenge each admitted original calculation once, never a repeated or missing-fact question."""
    confirmed(jobs, rows)
    require(set(extra) == {(d, i, COUNTER) for d in DOMAINS for i in range(4)})
    require(all(type(a) is type(b) is int and a == b != 0 for a, b in extra.values()))
    cells = []
    for d, seed, i, row in order(rows, True):
        cell = dict(
            domain=d,
            index=row["index"],
            arm=row["arm"],
            position=i,
            seed=seed,
            expected=extra[d, row["index"], seed][0],
            observed=None,
            elapsed_ns=None,
            error=None,
        )
        score._observe(cell, d, row["sql"], execute)
        cells.append(cell)
    return cells
