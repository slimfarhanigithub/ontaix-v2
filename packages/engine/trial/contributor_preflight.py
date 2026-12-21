"""Offline request size and response-handler checks with the optional share instruction."""

from __future__ import annotations

import subprocess

from ontaix_engine.analytics.contributors import INSTRUCTIONS, draft_contributor_report
from ontaix_engine.analytics.group_ranking import rank_guidance
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.provider_json import decode_response
from trial import integer_requests as study
from trial.contributor_study import controls, plans
from trial.integer_policy import _parsed
from trial.meter_reader import Replay
from trial.meter_requests import command, templates
from trial.postgres_load import _check, _sha
from trial.rank_preflight import Capture, Guard, validate
from trial.rank_preflight import peer as previous
from trial.suggestion_catalog import compact
from trial.suggestion_protocol import ENGINE, peer_environment


def own(job):
    d = job["domain"]
    model = Capture()
    result = draft_contributor_report(job["question"], study.binding(d), model, study.Scoped(d))
    _check(isinstance(result, DraftRefused) and result.failed and result.attempts == 1)
    if not model.body:
        raise ValueError("Missing request")
    return model.body


def peer(job):
    item = previous(job)
    guide = rank_guidance(study.binding(job["domain"]))
    item["question"] = item["question"].replace(guide, guide + "\n" + INSTRUCTIONS)
    return item


def probe():
    jobs = study.schedule()
    bodies = templates(jobs, "SELECT count(*) FROM memory.ops.synthetic", own, peer, validate)
    first = {(j["arm"], j["id"]): b for j, b in zip(jobs, bodies, strict=True) if not j["repeat"]}
    packets = []
    selected = []
    for j, b in zip(jobs, bodies, strict=True):
        _check(first[j["arm"], j["id"]] == b and compact(b).count("contributors") == 1)
        if j["repeat"] or not j["id"].endswith("-03"):
            continue
        d = j["domain"]
        for name, p in controls(d).items():
            for valid in (True, False):
                raw = compact(
                    dict(answerable=True, sql=None, missing=[], window=p if valid else dict(p, d=0))
                )
                if j["arm"] != "native":
                    packets.extend((compact(peer(j)), compact(dict(text=raw))))
                selected.append((j, b, name, raw, valid))
    run = subprocess.run(
        command(),
        cwd=ENGINE,
        env=peer_environment(),
        encoding="utf-8",
        timeout=120,
        check=True,
        input="\n".join(packets) + "\n",
        capture_output=True,
    )
    stream = iter(decode_response(line) for line in run.stdout.splitlines())
    for j, b, name, raw, valid in selected:
        parsed = None
        if j["arm"] != "native":
            _check(next(stream) == dict(request=b))
            parsed = next(stream)
        packet = _parsed(j, parsed, raw)["proposal"]
        d = j["domain"]
        model = Replay(first["native", j["id"]], packet)
        guard = Guard(d)
        result = draft_contributor_report(j["question"], study.binding(d), model, guard)
        _check(model.used and result.attempts == 1)
        if valid:
            _check(
                isinstance(result, DraftedQuery)
                and result.sql == plans(d)[name]
                and guard.plans == [result.sql]
            )
        else:
            _check(isinstance(result, DraftRefused) and result.failed and not guard.plans)
    _check(next(stream, None) is None and len(selected) == 108)
    return dict(
        templates=len(bodies),
        template_sha256=_sha(compact(bodies)),
        max_bytes=max(len(compact(body).encode()) for body in bodies),
        checks=len(selected),
    )


if __name__ == "__main__":
    print(probe())
