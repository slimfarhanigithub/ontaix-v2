"""Check the exact mean option using fixed inputs and all three installed handlers."""

from __future__ import annotations

import json
from functools import partial
from pathlib import Path
from unittest.mock import patch

from ontaix_engine.analytics.exact_means import compare_exact_means
from trial import candidate_preflight as scenarios
from trial import integer_requests as study
from trial.entity_preflight import _requests
from trial.holdout_requests import binding
from trial.mean_study import controls, plans, query
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.transfer_study import attempts
from trial.week_preflight import preflight as previous

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/exact-mean-comparisons"


def examples(job: dict):
    d = job["domain"]
    for name, p in controls().items():
        sql = query(d, p)
        raw = scenarios._text(job["arm"], dict(answerable=True, sql=sql, missing=[]))
        yield scenarios.Probe(name, job, raw, "sql", plans(d)[name][0])


def preflight() -> dict:
    with patch.object(scenarios, "assess", partial(scenarios.assess, means=True)):
        result = previous()
        _check(
            result
            == json.loads((ROOT.parent / "active-weeks" / "preflight.json").read_text(encoding="utf-8"))
        )
        jobs = study.schedule()
        first, _ = _requests(jobs, weekly=True)
        added = [p for j in jobs if j["id"].endswith("-03") and not j["repeat"] for p in examples(j)]
        common = {}
        trace = []
        for p, response in zip(added, scenarios._replies(added, first, weekly=True), strict=True):
            label = scenarios._outcome(p, response)
            arm = p.job["arm"]
            group = common.setdefault((p.job["domain"], p.name), {})
            _check(arm not in group)
            group[arm] = (label, response.sql, response.missing)
            trace.append((p.job["id"], arm, p.name, response.digest, label, _sha(response.sql or "")))
        _check(len(added) == 27 and len(common) == 9)
        _check(all(set(t) == set(study.ARMS) and len(set(t.values())) == 1 for t in common.values()))
    retained = [a for a in attempts() if a.proposed]
    changed = [
        a.key
        for a in retained
        if a.proposed and compare_exact_means(a.proposed, binding(a.domain)) != a.proposed
    ]
    _check(len(retained) == 137 and changed == ["36-14-langchain-first"])
    return dict(
        baseline=result, added=len(added), matched=len(common), digest=_sha(compact(trace)), earlier=changed
    )


if __name__ == "__main__":
    report = preflight()
    _check(report == json.loads((ROOT / "preflight.json").read_text(encoding="utf-8")))
    print(json.dumps(report, sort_keys=True, allow_nan=False))
