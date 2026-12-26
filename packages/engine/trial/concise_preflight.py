"""Equal-input comparison of the full and concise optional guidance, offline only."""

from __future__ import annotations

import json
from collections import Counter

from ontaix_engine.analytics.concise_draft import guidance
from ontaix_engine.analytics.contributors import INSTRUCTIONS
from ontaix_engine.analytics.group_ranking import rank_guidance
from trial import concise_requests, contributor_preflight
from trial import holdout_requests as older
from trial import integer_requests as study
from trial.candidate_preflight import Probe, _outcome, _replies, _retained, _scripted
from trial.candidate_replay import ROOT as PREVIOUS
from trial.contributor_study import controls, plans
from trial.meter_requests import templates
from trial.postgres_load import _check, _sha
from trial.rank_preflight import validate
from trial.suggestion_catalog import compact


def _extra(job: dict):
    d = job["domain"]
    for name, p in controls(d).items():
        for valid in (True, False):
            raw = compact(dict(answerable=True, sql=None, missing=[], window=p if valid else dict(p, d=0)))
            yield Probe(
                f"share-{name}-{valid}",
                job,
                raw,
                "sql" if valid else "blocked",
                plans(d)[name] if valid else None,
            )


def _size(body: dict) -> int:
    return len(compact(body).encode())


def older_sizes() -> dict:
    # The earlier bank has different declarations and a different frozen
    # grammar. Exercise message construction only, leaving grades untouched.
    older.freeze()
    jobs = older.schedule()
    messages = templates(
        jobs,
        "SELECT count(*) FROM memory.ops.synthetic",
        concise_requests.own,
        concise_requests.peer,
        concise_requests.validate,
    )
    first = {}
    for j, b in zip(jobs, messages, strict=True):
        _check(first.setdefault((j["arm"], j["id"]), b) == b)
    return dict(
        templates=len(messages), max_bytes=max(map(_size, messages)), template_sha256=_sha(compact(messages))
    )


def probe() -> dict:
    jobs = study.schedule()
    sample = "SELECT count(*) FROM memory.ops.synthetic"
    full = templates(jobs, sample, contributor_preflight.own, contributor_preflight.peer, validate)
    short = templates(jobs, sample, concise_requests.own, concise_requests.peer, concise_requests.validate)
    _check(_sha(compact(full)) == "58131d0478c6909fedd89c7ad90ced6ff0853577938ba907f1928ac0d977c19a")
    first = {}
    sizes = {arm: Counter() for arm in study.ARMS}
    for j, a, b in zip(jobs, full, short, strict=True):
        r = study.binding(j["domain"])
        earlier = compact(rank_guidance(r) + "\n" + INSTRUCTIONS)[1:-1]
        updated = compact(guidance(r))[1:-1]
        _check(compact(a).count(earlier) == 1 and compact(a).replace(earlier, updated) == compact(b))
        _check(_size(b) < _size(a))
        arm = j["arm"]
        _check(first.setdefault((arm, j["id"]), b) == b)
        sizes[arm].update(requests=1, before=_size(a), after=_size(b))
    examples = [j for j in jobs if j["id"].endswith("-03") and not j["repeat"]]
    standard = [p for j in examples for p in _scripted(j)] + list(_retained())
    share = [p for j in examples for p in _extra(j)]
    _check(len(standard) == 414 and len(share) == 108)
    trace = []
    joined = standard + share
    common = {}
    totals = {arm: Counter() for arm in study.ARMS}
    for p, result in zip(joined, _replies(joined, first, concise=True), strict=True):
        j = p.job
        arm = j["arm"]
        label = _outcome(p, result)
        if p.name != "retained":
            group = common.setdefault((j["domain"], p.name), {})
            _check(arm not in group)
            group[arm] = (result.sql, result.missing, label)
        totals[arm][label] += 1
        trace.append((j["id"], arm, j["repeat"], p.name, result.digest, label, _sha(result.sql or "")))
    _check(all(set(t) == set(study.ARMS) and len(set(t.values())) == 1 for t in common.values()))
    previous = json.loads((PREVIOUS / "preflight.json").read_text(encoding="utf-8"))["preflight"]
    _check(_sha(compact(trace[: len(standard)])) == previous["trace_sha256"])
    return dict(
        older_bank=older_sizes(),
        templates=len(short),
        template_sha256=_sha(compact(short)),
        sizes=sizes,
        max_before=max(map(_size, full)),
        max_after=max(map(_size, short)),
        matched=len(common),
        messages=len(trace),
        outcomes=totals,
        trace_sha256=_sha(compact(trace)),
    )


if __name__ == "__main__":
    measured = probe()
    saved = PREVIOUS.parent / "concise-guidance" / "results.json"
    _check(measured == json.loads(saved.read_text(encoding="utf-8")))
    print(json.dumps(measured, sort_keys=True, allow_nan=False))
