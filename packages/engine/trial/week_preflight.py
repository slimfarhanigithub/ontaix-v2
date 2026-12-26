"""Cross-check all request templates and the calendar controls on installed transports."""

from __future__ import annotations

import json
from pathlib import Path

from trial import candidate_preflight as scenarios
from trial import integer_requests as study
from trial.entity_preflight import PREVIOUS, _requests, probe
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.week_study import controls, plans

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/active-weeks"


def examples(job: dict):
    d = job["domain"]
    for name, p in controls().items():
        for valid in (True, False):
            raw = compact(
                dict(answerable=True, sql=None, missing=[], window=p if valid else dict(p, side="all"))
            )
            yield scenarios.Probe(
                f"{name}-{valid}",
                job,
                raw,
                "sql" if valid else "blocked",
                plans(d)[name][0] if valid else None,
            )


def preflight() -> dict:
    result = probe(weekly=True)
    prior = json.loads((PREVIOUS.parent / "entity-ranking" / "preflight.json").read_text(encoding="utf-8"))
    _check(result["trace_sha256"] == prior["trace_sha256"])
    jobs = study.schedule()
    first, sizes = _requests(jobs, weekly=True)
    _check(sizes == result["current_bank"])
    added = [p for j in jobs if j["id"].endswith("-03") and not j["repeat"] for p in examples(j)]
    common = {}
    trace = []
    responses = scenarios._replies(added, first, entity_ranks=True, weekly=True)
    for p, response in zip(added, responses, strict=True):
        label = scenarios._outcome(p, response)
        arm = p.job["arm"]
        group = common.setdefault((p.job["domain"], p.name), {})
        _check(arm not in group)
        group[arm] = (label, response.sql, response.missing)
        trace.append((p.job["id"], arm, p.name, response.digest, label, _sha(response.sql or "")))
    _check(len(added) == 108 and len(common) == 36)
    _check(all(set(t) == set(study.ARMS) and len(set(t.values())) == 1 for t in common.values()))
    return dict(baseline=result, added=len(added), matched=len(common), digest=_sha(compact(trace)))


if __name__ == "__main__":
    report = preflight()
    _check(report == json.loads((ROOT / "preflight.json").read_text(encoding="utf-8")))
    print(json.dumps(report, sort_keys=True, allow_nan=False))
