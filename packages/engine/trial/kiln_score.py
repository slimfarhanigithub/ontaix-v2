"""Audit without running model calls or executing any saved proposal."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from statistics import median

import sqlglot
from sqlglot import exp

from ontaix_engine.draft_sources import logical_tables
from ontaix_engine.models.catalog import TableRef
from trial import kiln_holdout as kiln
from trial import kiln_retry as retry
from trial.correction_score import cost
from trial.kiln_holdout import REF, SEEDS, allowed, inputs, install_sql, metadata_sql, verified
from trial.kiln_reference import coincidences, reference, terms
from trial.meter_score import DISTRIBUTED, VALIDATE, check_call, verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.trino_source import _CORRECTABLE

SETUP = "39d68aa2228147f33d07919d4b0a1c5c842b7ea9fae8dd8912a174dd3ef1672b"
OBSERVED = "394704773e7b39ce3b4a482d9f67cec295e8ec55b14f6e9b06d89f5b834ab075"
RETRIES = "cad40fc4b3d253917686e05b84dcfd832d4d7703002a911c7ed6497a323771ae"
CORRECTED = "3a579a7378a1f82719f1b097b1ece1a177aa8e7dd048c458f14b0023302fb1d4"


def _check_fixture(seed: int, ref: TableRef, stream: Iterator[dict], seen: set[str], initial: bool) -> str:
    body, ctas, select, view, fetch = install_sql(seed, ref)
    if initial:
        _statement(stream, seen, body, ctas)
    _statement(stream, seen, select, view)
    for sql in (metadata_sql(ref), fetch):
        _statement(stream, seen, sql, catalogs=(ref.source,))
    return _sha(_strict(sorted(inputs(seed, ref))))


def verify_setup(seen: set[str]) -> None:
    setup = iter(json.loads(line) for line in verified("setup.jsonl", SETUP).splitlines())
    for ref in (REF,):
        item = next(setup)
        _check(item["schema"] == ref.source)
        (event,) = item["audit"]
        verify_event(event, seen, f"CREATE SCHEMA {ref.source}.ops", "t001_setup")
    for seed in SEEDS:
        for ref in (REF,):
            item = next(setup)
            stream = iter(item["audit"])
            _check(item["seed"] == seed and item["table"] == ref.qualified)
            _check(item["source"] == _check_fixture(seed, ref, stream, seen, True))
            _check(next(stream, None) is None)
    _check(next(setup, None) is None and len(seen) == 37)


def verify_read(rec: dict, job: dict, reply: dict, seen: set[str], correction: bool) -> None:
    stream = iter(rec["audit"])

    def plan(sql: str) -> str | None:
        for prefix in (VALIDATE, DISTRIBUTED):
            item = next(stream)
            error = item["error"]
            _check(error is None or error in _CORRECTABLE | {"NOT_SUPPORTED"})
            verify_event(item, seen, prefix + sql, error=error)
            if error:
                return "planner"
        return None

    proposal = retry.proposal if correction else kiln.proposal
    draft = proposal(job, reply, plan)
    _check(_strict(draft) == _strict(rec["draft"]))
    if "sql" in draft:
        sql = draft["sql"]
        _check(allowed(sql) and job["id"].startswith("A"))
        tree = sqlglot.parse_one(sql, read="trino")
        logical = logical_tables(tree)
        sources = tuple(sorted(t.catalog for t in tree.find_all(exp.Table) if id(t) not in logical))
        verify_event(next(stream), seen, sql, catalogs=sources)
    else:
        _check(rec["rows"] is None)
    _check(next(stream, None) is None)


def series(file: str, pin: str) -> list[dict]:
    return [json.loads(line) for line in verified(file, pin).splitlines()]


def read_run(
    seen: set[str], answers: dict[str, list[int]], gaps: dict[str, str], *, correction: bool, templates: bool
) -> list[dict]:
    if correction:
        jobs = retry.schedule()
        events = series("retries.jsonl", RETRIES)
        stream = iter(series("corrected.jsonl", CORRECTED))
        body = retry.native_body
        rendered = retry.render()
    else:
        jobs = kiln.schedule()
        events = series("events.jsonl", retry.EVENTS)
        stream = iter(series("observed.jsonl", OBSERVED))
        body = kiln.native_body
        rendered = kiln.render() if templates else []
        hashes = [s["prompt_sha256"] for s in events[::2]]
        _check(len(hashes) == 144 and hashes[:72] == hashes[:71:-1] and len(set(hashes)) == 72)
    if templates or correction:
        for req, start in zip(rendered, events[::2], strict=True):
            _check(_sha(_strict(req)) == start["prompt_sha256"])
    for i, (job, start, end) in enumerate(zip(jobs, events[::2], events[1::2], strict=True)):
        check_call(start, end, job, i, body)
        if correction:
            _check(all(start[k] == job[k] for k in ("domain", "origin")))
    groups: list[list[dict]] = [[] for _ in jobs]
    for seed in SEEDS:
        rec = next(stream)
        audit = iter(rec["audit"])
        digest = _check_fixture(seed, REF, audit, seen, False)
        _check(
            rec["seed"] == seed and rec["checked"] == {REF.qualified: digest} and next(audit, None) is None
        )
        for i, job in enumerate(jobs):
            rec = next(stream)
            _check(rec["index"] == i and rec["seed"] == seed)
            verify_read(rec, job, events[2 * i + 1]["reply"], seen, correction)
            groups[i].append(rec)
    _check(next(stream, None) is None)
    scores = []
    for job, end, records in zip(jobs, events[1::2], groups, strict=True):
        draft = records[0]["draft"]
        _check(all(_strict(r["draft"]) == _strict(draft) for r in records))
        key = job["id"]
        result = [r["rows"] for r in records]
        label = verdict(key, draft, result, answers.get(key, []), terms=gaps)
        if label in ("correct", "wrong_number") and any(type(r[0][0]) is not int for r in result):
            label = "shape"
        reply = end["reply"]
        if key in gaps and reply.get("proposal", reply).get("sql"):
            _check(not any(r["audit"] for r in records))
            label = "false_acceptance"
        reads = [r["audit"][-1]["ns"] / 1e6 for r in records if "sql" in draft]
        scores.append(dict(job, verdict=label, read_ms=reads, metrics=end, draft=draft, results=result))
    return scores


def replay(*, templates: bool = False) -> tuple[list[dict], list[dict], int]:
    seen: set[str] = set()
    verify_setup(seen)
    answers, gaps = reference(), terms()
    first = read_run(seen, answers, gaps, correction=False, templates=templates)
    second = read_run(seen, answers, gaps, correction=True, templates=templates)
    _check(cost(first, "metrics") <= 3.50 and cost(second, "metrics") <= 1.35)
    return first, second, len(seen)


def paired(scores: list[dict]) -> dict[str, list[str]]:
    pairs: dict[tuple[str, str], dict[str, str]] = {}
    for s in scores:
        arm = s["arm"]
        if arm not in {"native", "ranked"}:
            continue
        slot = pairs.setdefault((s["id"], s["order"]), {})
        _check(arm not in slot)
        slot[arm] = s["verdict"]
    changes: dict[str, list[str]] = {
        k: [] for k in ("gain", "loss", "lost_refusal", "new_wrong", "new_refusal")
    }
    for (key, order), pair in pairs.items():
        a, b = pair["native"], pair["ranked"]
        if a == b:
            continue
        label = f"{key} {order}"
        if b == "correct":
            changes["gain"].append(label)
        if a == "correct":
            changes["loss"].append(label)
        if a == "correct_gap":
            changes["lost_refusal"].append(label)
        if b in ("shape", "wrong_number"):
            changes["new_wrong"].append(label)
        if b == "false_refusal":
            changes["new_refusal"].append(label)
    return changes


def qualify(scores: list[dict], *, correction: bool) -> bool:
    """Apply the registered criteria for another trial only."""
    delta = paired(scores)
    if delta["loss"] or delta["new_wrong"] or delta["lost_refusal"]:
        return False
    if correction:
        return len(delta["gain"]) >= 3 and not delta["new_refusal"]
    false = Counter(s["arm"] for s in scores if s["verdict"] == "false_acceptance")
    return false["ranked"] <= false["native"] and all(
        any(label[:3] <= "A06" and label.endswith(order) for label in delta["gain"])
        for order in ("forward", "reverse")
    )


def metrics(scores: list[dict], arm: str) -> dict:
    group = [s for s in scores if s["arm"] == arm]
    times = [s["metrics"]["ns"] / 1e6 for s in group]
    reads = [t for s in group for t in s["read_ms"]]
    return dict(
        counts=dict(Counter(s["verdict"] for s in group)),
        http_ms=[median(times), max(times)],
        select_ms=[median(reads), max(reads)] if reads else None,
        reads=len(reads),
        eur=cost(group, "metrics"),
    )


if __name__ == "__main__":
    first, second, events = replay(templates=True)
    print("Unique events", events, "coincidences", coincidences())
    for correction, sample in ((False, first), (True, second)):
        print("Correction", correction, paired(sample), "qualifies", qualify(sample, correction=correction))
        for arm in sorted({s["arm"] for s in sample}):
            print(arm, metrics(sample, arm))
