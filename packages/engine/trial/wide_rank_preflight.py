"""Verify the wider rank path on the same recorded and scripted framework traffic."""

import json
from collections import Counter
from unittest.mock import patch

from ontaix_engine.analytics.wide_ranking import compile_wide_rank
from trial import candidate_preflight as scenarios
from trial.integer_requests import binding
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.wide_transfer_preflight import PREVIOUS
from trial.wide_transfer_preflight import preflight as baseline


def preflight():
    original = scenarios.assess
    trace = []
    sizes = Counter()
    changed = Counter()

    def compare(job, payload, peer, **kwargs):
        prior = original(job, payload, peer, **kwargs)
        if not kwargs.get("wide_sums"):
            return prior
        current = original(job, payload, peer, **kwargs, wide_ranks=True)
        _check(
            (prior.kind, prior.attempted, prior.digest, prior.missing, prior.proposed)
            == (current.kind, current.attempted, current.digest, current.missing, current.proposed)
        )
        arm = job["arm"]
        sizes[arm] += 1
        plan = json.loads(prior.proposed or "{}").get("window") or {}
        if plan.get("kind") == "area_rate":
            _check(
                prior.kind == "sql"
                and current.sql != prior.sql
                and current.sql == compile_wide_rank(plan, binding(job["domain"]))
            )
            changed[arm] += 1
        else:
            _check(current == prior)
        trace.append(
            (
                arm,
                job["id"],
                job["repeat"],
                prior.digest,
                current.kind,
                current.attempted,
                _sha(prior.sql or ""),
                _sha(current.sql or ""),
            )
        )
        return prior

    with patch.object(scenarios, "assess", compare):
        previous = baseline()
    _check(
        previous
        == json.loads((PREVIOUS.parent / "wide-transfer" / "preflight.json").read_text(encoding="utf-8"))
    )
    _check(len(trace) == 900 and all(changed[a] > 0 and n == 300 for a, n in sizes.items()))
    return dict(checked=sizes, changed=changed, trace=_sha(compact(trace)))


if __name__ == "__main__":
    result = preflight()
    _check(
        result
        == json.loads((PREVIOUS.parent / "wide-rankings" / "preflight.json").read_text(encoding="utf-8"))
    )
    print(json.dumps(result, sort_keys=True))
