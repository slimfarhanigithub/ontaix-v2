"""Exercise the installed peer handlers on synthetic envelopes. No SQL or provider calls."""

from __future__ import annotations

import json
import subprocess

from trial import integer_requests as study
from trial.integer_policy import capture, checked, prepare
from trial.meter_requests import command
from trial.postgres_load import _check
from trial.suggestion_catalog import compact
from trial.suggestion_protocol import ENGINE, peer_environment


def probe() -> int:
    jobs = study.schedule()
    window = compact(
        dict(
            answerable=True,
            sql=None,
            missing=[],
            window=dict(
                group="entity",
                days=7,
                score="count",
                score_codes=[],
                value="cents",
                value_codes=["G"],
                best="min",
                tie="earliest",
            ),
        )
    )
    sql = "SELECT COUNT(*) FROM memory.ops.kiln_steps"
    tests = [
        (sql, "sql", True),
        ("SQLQuery: " + sql, "sql", True),
        (window, "sql", True),
        ("REFUSE: electricity", "gap", False),
        ("SQLQuery: REFUSE: Museum", "gap", False),
        ("REFUSE: Museum\nSQLQuery: " + sql, "failed", True),
        ("REFUSE: Museum\n" + window, "failed", True),
        (sql + "\nSQLResult: 1", "failed", True),
        (";", "failed", False),
        ("REFUSE: electricity for the selected kiln", "failed", False),
        (window[:-2], "failed", True),
    ]
    blocks = []
    pairs = []
    for arm in study.ARMS[1:]:
        job = next(j for j in jobs if j["domain"] == 38 and j["arm"] == arm)
        for text, kind, attempted in tests:
            blocks.extend([compact(study.peer(job)), compact(dict(text=text))])
            pairs.append((job, text, kind, attempted))
    run = subprocess.run(
        command(),
        cwd=ENGINE,
        env=peer_environment(),
        encoding="utf-8",
        timeout=90,
        check=True,
        input="\n".join(blocks) + "\n",
        capture_output=True,
    )
    stream = iter(json.loads(line) for line in run.stdout.splitlines())
    for i, (job, text, kind, attempted) in enumerate(pairs):
        study.validate(job, next(stream)["request"])
        end = capture(job, next(stream), text)
        checked(job, end)
        result = prepare(job, end, False, lambda _: None)
        if end["attempted"] != attempted or kind not in result:
            raise ValueError(f"Peer case {i} did not match the transport contract")
    _check(next(stream, None) is None)
    return len(pairs)


if __name__ == "__main__":
    print(probe(), "offline handler checks passed")
