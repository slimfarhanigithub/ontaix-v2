"""Check the exact spread option using fixed inputs and all three installed handlers."""

from __future__ import annotations

import json
from functools import partial
from pathlib import Path
from unittest.mock import patch

from ontaix_engine.analytics.exact_spreads import exact_rate_spread
from trial import candidate_preflight as scenarios
from trial import integer_requests as study
from trial.contributor_study import bank
from trial.entity_preflight import _requests
from trial.exact_spread_study import examples as statements
from trial.holdout_requests import binding
from trial.postgres_load import _check, _sha
from trial.product_preflight import preflight as previous
from trial.suggestion_catalog import compact
from trial.transfer_study import attempts

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/exact-rate-spreads"


def examples(job: dict):
    d = job["domain"]
    for name, (sql, _) in statements(d).items():
        fixed = exact_rate_spread(sql, bank(d).binding(d))
        _check(fixed != sql)
        raw = scenarios._text(job["arm"], dict(answerable=True, sql=sql, missing=[]))
        yield scenarios.Probe(name, job, raw, "sql", fixed)


def preflight() -> dict:
    with patch.object(scenarios, "assess", partial(scenarios.assess, spreads=True)):
        result = previous()
        _check(
            result
            == json.loads((ROOT.parent / "integer-products" / "preflight.json").read_text(encoding="utf-8"))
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
        _check(len(added) == 54 and len(common) == 18)
        _check(all(set(t) == set(study.ARMS) and len(set(t.values())) == 1 for t in common.values()))
    retained = [a for a in attempts() if a.proposed]
    changed = [
        a.key
        for a in retained
        if a.proposed and exact_rate_spread(a.proposed, binding(a.domain)) != a.proposed
    ]
    _check(
        len(retained) == 137
        and sorted(changed) == ["36-19-langchain-first", "36-19-llamaindex-first", "36-19-native-first"]
    )
    return dict(
        baseline=result, added=len(added), matched=len(common), digest=_sha(compact(trace)), earlier=changed
    )


if __name__ == "__main__":
    report = preflight()
    _check(report == json.loads((ROOT / "preflight.json").read_text(encoding="utf-8")))
    print(json.dumps(report, sort_keys=True, allow_nan=False))
