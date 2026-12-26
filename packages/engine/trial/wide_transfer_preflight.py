"""Cross-check all earlier scripted and retained decisions on the installed frameworks."""

import json
from collections import Counter
from unittest.mock import patch

from ontaix_engine.analytics.wide_sums import widen_sums
from trial import candidate_preflight as scenarios
from trial.exact_spread_preflight import ROOT as PREVIOUS
from trial.exact_spread_preflight import preflight as baseline
from trial.integer_requests import binding
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact


def preflight():
    original = scenarios.assess
    trace = []
    sizes = Counter()
    changed = Counter()

    def compare(job, payload, peer, **kwargs):
        prior = original(job, payload, peer, **kwargs)
        current = original(job, payload, peer, **kwargs, wide_sums=True)
        _check(
            (prior.kind, prior.attempted, prior.digest, prior.missing, prior.proposed)
            == (current.kind, current.attempted, current.digest, current.missing, current.proposed)
        )
        arm = job["arm"]
        sizes[arm] += 1
        if prior.sql != current.sql:
            _check(prior.kind == "sql" and bool(prior.proposed))
            packet = json.loads(prior.proposed or "{}")
            raw = packet.get("sql")
            _check(bool(raw) and widen_sums(raw, binding(job["domain"])) == current.sql)
            changed[arm] += 1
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
    _check(previous == json.loads((PREVIOUS / "preflight.json").read_text(encoding="utf-8")))
    _check(len(trace) == 900)
    return dict(checked=sizes, changed=changed, trace=_sha(compact(trace)))


if __name__ == "__main__":
    measured = preflight()
    _check(
        measured
        == json.loads((PREVIOUS.parent / "wide-transfer" / "preflight.json").read_text(encoding="utf-8"))
    )
    print(json.dumps(measured, sort_keys=True))
