"""Exercise three installed transports with fixed replies and a common admission path.

No provider, database or credentials. Scripted replies test a protocol,
not whether a model chooses the correct interpretation of the question.
"""

from __future__ import annotations

import json
import subprocess
from collections import Counter
from dataclasses import dataclass

from ontaix_engine.analytics.group_ranking import compile_rank
from ontaix_engine.analytics.ranked_window import compile_window
from ontaix_engine.analytics.rate_draft import compile_rates
from ontaix_engine.provider_json import decode_response
from trial import integer_requests as study
from trial.candidate_adapter import Decision, assess
from trial.integer_budget import audit
from trial.integer_score import CALLS, manifest, records
from trial.integer_truth import fixture
from trial.label_controls import cases
from trial.label_replay import decisions
from trial.meter_requests import command, templates
from trial.postgres_load import _check, _sha
from trial.rank_controls import controls
from trial.rank_preflight import own, peer, validate
from trial.suggestion_catalog import compact
from trial.suggestion_protocol import ENGINE, peer_environment


@dataclass(frozen=True)
class Probe:
    name: str
    job: dict
    raw: str
    kind: str
    expected: str | None = None


def _text(arm: str, data: dict) -> str:
    if arm == "native" or "window" in data:
        return compact(data)
    if data["answerable"]:
        return data["sql"]
    (reason,) = data["missing"]
    return "REFUSE: " + reason


def _scripted(job: dict):
    d = job["domain"]
    arm = job["arm"]
    r = study.binding(d)
    source = study.release(d)

    def packet(plan: dict) -> dict:
        return dict(answerable=True, sql=None, window=plan, missing=[])

    def statement(sql):
        return _text(arm, dict(answerable=True, sql=sql, missing=[]))

    for name, p in controls(d).items():
        yield Probe("rank-" + name, job, compact(packet(p)), "sql", compile_rank(p, r))
    if d not in study.PAIRED:
        plan = dict(
            group="area",
            days=4,
            score="cents",
            score_codes=[],
            value="quantity",
            value_codes=["R"],
            best="min",
            tie="latest",
        )
        yield Probe("rolling", job, compact(packet(plan)), "sql", compile_window(plan, source))
    for c in cases(d, fixture(d, 0)[0]):
        _, final = decisions(d, c.sql)
        _check((final is None) == (c.expected is None))
        yield Probe("label-" + c.name, job, statement(c.sql), "sql" if final else "blocked", final)

    flag, amount = source.fields[8], source.fields[4]
    sql = (
        f"SELECT SUM(bp) FROM (SELECT ROUND(10000.0 * SUM(CASE WHEN {flag} THEN {amount} ELSE 0 END)"
        f" / NULLIF(SUM({amount}),0),0) AS bp FROM {source.table}) q"
    )
    fixed = compile_rates(sql, r)
    _check(fixed != sql)
    yield Probe("rate", job, statement(sql), "sql", fixed)
    gap = dict(answerable=False, sql=None, missing=["shipping fee"])
    yield Probe("refusal", job, _text(arm, gap), "gap")
    yield Probe("numeric", job, _text(arm, dict(gap, missing=["fee 400"])), "invalid")
    yield Probe("hidden-table", job, statement("SELECT COUNT(*) FROM memory.ops.hidden"), "blocked")

    example = packet(controls(d)[job["id"]])
    text = compact(example)
    for name, invalid in (
        ("conflict", compact(dict(example, sql="SELECT 0"))),
        ("gap-conflict", compact(dict(example, missing=["fee"]))),
        ("extra-field", compact(dict(example, amount=1))),
        ("postscript", text + "\nSQLResult: 1"),
        ("duplicate", text.replace('"window":', '"window":{},"window":')),
        ("truncated", text[:-1]),
    ):
        yield Probe(name, job, invalid, "invalid")
    bad = packet(dict(example["window"], score_codes=["X"]))
    yield Probe("bad-code", job, compact(bad), "blocked")


def _retained():
    """Reconstruct only retained proposals. Never guess a discarded reply."""
    manifest()
    jobs, _ = audit(list(records("calls.jsonl", CALLS)), peers=False)
    for job, event in jobs:
        if job["skip"] or "rejected" in event["reply"]:
            continue
        reply = event["reply"]
        if "proposal" in reply:
            raw = compact(reply["proposal"])
        elif "sql" in reply:
            raw = reply["sql"]
        else:
            (reason,) = reply["gap"]
            raw = "REFUSE: " + reason
        yield Probe("retained", job, raw, "sql" if "final_sql" in event else "gap", event.get("final_sql"))


def _replies(
    probes: list[Probe],
    first: dict,
    *,
    concise: bool = False,
    entity_ranks: bool = False,
    weekly: bool = False,
):
    from trial import concise_requests

    def render(job):
        if concise or entity_ranks or weekly:
            return concise_requests.peer(job, entity_ranks=entity_ranks, weekly=weekly)
        return peer(job)

    blocks = []
    for p in probes:
        if p.job["arm"] != "native":
            blocks.extend([compact(render(p.job)), compact(dict(text=p.raw))])
    run = subprocess.run(
        command(),
        cwd=ENGINE,
        env=peer_environment(),
        encoding="utf-8",
        timeout=120,
        check=True,
        input="\n".join(blocks) + "\n",
        capture_output=True,
    )
    stream = iter(decode_response(line) for line in run.stdout.splitlines())
    for p in probes:
        j = p.job
        parsed = None
        if j["arm"] != "native":
            _check(next(stream) == dict(request=first[j["arm"], j["id"]]))
            parsed = next(stream)
        payload = dict(choices=[dict(message=dict(role="assistant", content=p.raw), finish_reason="stop")])
        yield assess(j, payload, parsed, concise=concise, entity_ranks=entity_ranks, weekly=weekly)
    _check(next(stream, None) is None)


def _outcome(p: Probe, result: Decision) -> str:
    if result.kind != p.kind or result.attempted != (p.kind != "gap"):
        raise ValueError((p.job["arm"], p.job["id"], p.name, p.kind, result.kind, result.attempted))
    if p.kind == "sql":
        _check(bool(result.sql) and bool(p.expected))
        if p.name == "retained":
            if p.expected is None:
                raise ValueError("Missing retained baseline")
            _check(result.sql == compile_rates(p.expected, study.binding(p.job["domain"])))
            return "unchanged" if result.sql == p.expected else "changed"
        _check(result.sql == p.expected)
    else:
        _check(result.sql is None)
        if p.kind == "gap" and p.name != "retained":
            _check(result.missing == ("shipping fee",))
    return result.kind


def probe() -> dict:
    jobs = study.schedule()
    bodies = templates(jobs, "SELECT count(*) FROM memory.ops.synthetic", own, peer, validate)
    first = {(j["arm"], j["id"]): b for j, b in zip(jobs, bodies, strict=True) if not j["repeat"]}
    _check(all(first[j["arm"], j["id"]] == b for j, b in zip(jobs, bodies, strict=True)))
    probes = [p for j in jobs if j["id"].endswith("-03") and not j["repeat"] for p in _scripted(j)]
    saved = list(_retained())
    _check(len(saved) == 96)
    scripted = {arm: Counter() for arm in study.ARMS}
    retained = {arm: Counter() for arm in study.ARMS}
    decisions_by_case = {}
    trace = []
    joined = probes + saved
    for p, result in zip(joined, _replies(joined, first), strict=True):
        j = p.job
        arm = j["arm"]
        label = _outcome(p, result)
        if p.name == "retained":
            retained[arm][label] += 1
        else:
            scripted[arm][label] += 1
            by_arm = decisions_by_case.setdefault((j["domain"], p.name), {})
            _check(arm not in by_arm)
            by_arm[arm] = (result.sql, result.missing, label)
        trace.append((j["id"], arm, j["repeat"], p.name, result.digest, label, _sha(result.sql or "")))
    for group in decisions_by_case.values():
        _check(set(group) == set(study.ARMS) and len(set(group.values())) == 1)
    return dict(
        templates=len(bodies),
        template_sha256=_sha(compact(bodies)),
        max_bytes=max(len(compact(b).encode()) for b in bodies),
        matched=len(decisions_by_case),
        scripted=scripted,
        retained=retained,
        messages=len(trace),
        trace_sha256=_sha(compact(trace)),
    )


if __name__ == "__main__":
    from trial.candidate_replay import ROOT

    measured = probe()
    _check(measured == json.loads((ROOT / "preflight.json").read_text(encoding="utf-8"))["preflight"])
    print(json.dumps(measured, indent=2, sort_keys=True))
