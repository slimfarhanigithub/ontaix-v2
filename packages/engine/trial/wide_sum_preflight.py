"""Run 252 fixed SQL messages through the installed handlers. No model or read access."""

from collections import Counter
from functools import partial
from unittest.mock import patch

from trial import candidate_preflight as scenarios
from trial import integer_requests as study
from trial.entity_preflight import _requests
from trial.integer_transfer import attempts
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.wide_sum_study import plans, versions


def preflight():
    first, _ = _requests(study.schedule(), weekly=True)
    jobs = {(j["id"], j["arm"]): j for j in study.schedule() if not j["repeat"]}
    probes = []
    for a in attempts():
        if a.key not in plans(a.domain):
            continue
        if a.proposed is None:
            raise ValueError("A changed statement must have an original proposal")
        for arm in study.ARMS:
            job = jobs[(a.key[:5], arm)]
            for suffix in ("", ";", ";;"):
                raw = scenarios._text(arm, dict(answerable=True, sql=a.proposed + suffix, missing=[]))
                probes.append(scenarios.Probe(a.key + suffix, job, raw, "sql", versions()[a.key]))
    tests = Counter()
    trace = []
    with patch.object(scenarios, "assess", partial(scenarios.assess, wide_sums=True)):
        for p, r in zip(probes, scenarios._replies(probes, first, weekly=True), strict=True):
            state = p.name.endswith(";;")
            good = (
                (r.kind in ("blocked", "invalid") and not r.sql and r.attempted)
                if state
                else (r.kind == "sql" and r.sql == p.expected)
            )
            tests[(p.job["arm"], state, good)] += 1
            _check(good)
            trace.append((p.name, p.job["arm"], r.digest, r.kind, _sha(r.sql or "")))
    _check(
        len(probes) == 252
        and all(
            tests[arm, invalid, True] == (28 if invalid else 56)
            for arm in study.ARMS
            for invalid in (False, True)
        )
    )
    digest = _sha(compact(trace))
    _check(digest == "55a780bd68ef6c3334bcd1da1b2e9b80760f7eae3d85167e7ce7d35729745fdf")
    return digest


if __name__ == "__main__":
    print(preflight())
