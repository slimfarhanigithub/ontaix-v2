"""Exercise the same entity-rank controls through all installed handlers, offline."""

from __future__ import annotations

import json
from collections import Counter
from functools import partial

from trial import concise_requests
from trial import holdout_requests as older
from trial import integer_requests as study
from trial.candidate_preflight import Probe, _outcome, _replies, _retained, _scripted
from trial.candidate_replay import ROOT as PREVIOUS
from trial.concise_preflight import _extra, _size
from trial.entity_study import controls, plans
from trial.meter_requests import templates
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact


def _entity(job: dict):
    d = job["domain"]
    for name, p in controls(d).items():
        for valid in (True, False):
            raw = compact(dict(answerable=True, sql=None, missing=[], window=p if valid else dict(p, k=0)))
            yield Probe(
                f"entities-{name}-{valid}",
                job,
                raw,
                "sql" if valid else "blocked",
                plans(d)[name] if valid else None,
            )


def _requests(jobs: list[dict], *, weekly: bool = False) -> tuple[dict, dict]:
    messages = templates(
        jobs,
        "SELECT count(*) FROM memory.ops.synthetic",
        partial(concise_requests.own, entity_ranks=True, weekly=weekly),
        partial(concise_requests.peer, entity_ranks=True, weekly=weekly),
        partial(concise_requests.validate, entity_ranks=True, weekly=weekly),
    )
    first = {}
    for j, b in zip(jobs, messages, strict=True):
        _check(first.setdefault((j["arm"], j["id"]), b) == b)
    return first, dict(
        templates=len(messages), max_bytes=max(map(_size, messages)), template_sha256=_sha(compact(messages))
    )


def probe(*, weekly: bool = False) -> dict:
    older.freeze()
    _, past = _requests(older.schedule(), weekly=weekly)
    jobs = study.schedule()
    first, sizes = _requests(jobs, weekly=weekly)
    examples = [j for j in jobs if j["id"].endswith("-03") and not j["repeat"]]
    standard = [p for j in examples for p in _scripted(j)] + list(_retained())
    standard.extend(p for j in examples for p in _extra(j))
    added = [p for j in examples for p in _entity(j)]
    _check(len(standard) == 522 and len(added) == 162)
    checks = standard + added
    trace = []
    common = {}
    totals = {arm: Counter() for arm in study.ARMS}
    for p, result in zip(
        checks, _replies(checks, first, concise=True, entity_ranks=True, weekly=weekly), strict=True
    ):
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
    previous = json.loads((PREVIOUS.parent / "concise-guidance" / "results.json").read_text(encoding="utf-8"))
    _check(_sha(compact(trace[: len(standard)])) == previous["trace_sha256"])
    return dict(
        older_bank=past,
        current_bank=sizes,
        matched=len(common),
        messages=len(trace),
        outcomes=totals,
        trace_sha256=_sha(compact(trace)),
    )


if __name__ == "__main__":
    measured = probe()
    saved = PREVIOUS.parent / "entity-ranking" / "preflight.json"
    _check(measured == json.loads(saved.read_text(encoding="utf-8")))
    print(json.dumps(measured, sort_keys=True, allow_nan=False))
