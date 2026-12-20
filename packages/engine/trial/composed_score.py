"""Offline audit of the compositional development run. No stored proposal is executed."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator

from trial import blind_score
from trial.blind_data import DOMAINS, SEEDS
from trial.blind_truth import answers
from trial.composed_reader import evaluate
from trial.composed_reference import authored
from trial.composed_requests import ROOT, render, schedule
from trial.meter_score import DISTRIBUTED, VALIDATE, verdict, verify_event
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_audit import check_calls, gap_result
from trial.typed_stats import metrics

SETUP = "19a3f827ea011ddc574ef42925990da89c61c1dbdfad56c7b9a81df30485439f"
CALLS = "1053cd4340a25c101a1e03ff6280e41f711381bcc8e8126a344148eaeeabe617"
READS = "b2348ec5b271db7bdebf2ae875afb6ca21e31708b93d7a4cd0c860a28230d80b"
HAND = "de00a83575afb15961dc718e8dea959c1adf9b440f7f6da7b3a3d0a30d2598db"


def records(name: str, pin: str) -> Iterator[dict]:
    src = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(src) == pin)
    return (json.loads(line) for line in src.splitlines())


def inspect(rec: dict, job: dict, reply: dict, missing: bool, seen: set[str]) -> dict:
    stream = iter(rec["audit"])

    def plan(sql):
        for prefix in (VALIDATE, DISTRIBUTED):
            event = next(stream)
            verify_event(event, seen, prefix + sql, error=event["error"])
            if event["error"]:
                return "planner"
        return None

    decision = evaluate(job, reply, missing, plan)
    _check(_sha(compact(decision)) == rec["draft"])
    if "sql" in decision:
        _check(not missing)
        event = next(stream)
        _check(event["inputs"] and set(event["inputs"]) == {"memory"})
        verify_event(event, seen, decision["sql"], catalogs=tuple(event["inputs"]))
    else:
        _check(rec["rows"] is None)
    if missing:
        _check(not rec["audit"])
    _check(next(stream, None) is None)
    return decision


def grade(job: dict, end: dict, drafts: list[dict], obs: list[dict]) -> dict:
    _check(len(obs) == len(drafts) == len(SEEDS) and all(t == drafts[0] for t in drafts))
    expected = answers(job)
    decision = drafts[0]
    if "unsupported" in decision:
        result = "unsupported_operation"
    elif isinstance(expected, str):
        result = (
            "false_acceptance"
            if "calculation" in end["reply"]
            else gap_result(end["reply"], decision, expected)
        )
    else:
        result = verdict(job["id"], decision, [r["rows"] for r in obs], expected)
    times = [r["audit"][-1]["ns"] / 1e6 for r in obs if "sql" in decision]
    return dict(job, verdict=result, metrics=end, read_ms=times, supported=isinstance(expected, list))


def observe(stream: Iterator[dict], jobs: list[dict], ends: list[dict], seen: set[str]) -> list[dict]:
    observations: list[list[dict]] = [[] for _ in jobs]
    decisions: list[list[dict]] = [[] for _ in jobs]
    for d in DOMAINS:
        for seed in SEEDS:
            blind_score.fixture(next(stream), d, seed, seen, False)
            for i, job in enumerate(jobs):
                if job["domain"] != d:
                    continue
                rec = next(stream)
                _check(rec["seed"] == seed and rec["index"] == i)
                draft = inspect(rec, job, ends[i]["reply"], isinstance(answers(job), str), seen)
                observations[i].append(rec)
                decisions[i].append(draft)
    _check(next(stream, None) is None)
    return [grade(job, ends[i], decisions[i], observations[i]) for i, job in enumerate(jobs)]


def replay(*, seen: set[str] | None = None) -> tuple[list[dict], list[dict], int]:
    if seen is None:
        seen = set()
    _check(not seen)
    jobs = schedule()
    ends = check_calls(list(records("calls.jsonl", CALLS)), jobs, render())
    source = records("setup.jsonl", SETUP)
    row = next(source)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    for d in DOMAINS:
        for seed in SEEDS:
            blind_score.fixture(next(source), d, seed, seen, True)
    _check(next(source, None) is None)
    labels = authored()
    hand = []
    for job in jobs:
        action = labels[job["id"]]
        reply = {"gap": [action["missing"]]} if "missing" in action else {"calculation": action}
        hand.append({"reply": reply})
    checks = observe(records("author-reads.jsonl", HAND), jobs, hand, seen)
    scores = observe(records("reads.jsonl", READS), jobs, ends, seen)
    return checks, scores, len(seen)


def report(checks: list[dict], scores: list[dict], events: int) -> dict:
    old, _ = blind_score.replay(peers=False)
    before = {s["id"] for s in old if s["arm"] == "guided" and s["verdict"] == "correct"}
    after = {s["id"] for s in scores if s["verdict"] == "correct"}
    shaped = [dict(s, arm="typed", family="unclassified", strict=None) for s in scores]
    result = metrics(shaped, "typed")
    for key in ("strict", "strict_correct", "families"):
        result.pop(key)
    _check(0 < result["eur"] <= 1)
    result["events"] = events
    result["gains"] = sorted(after - before)
    result["losses"] = sorted(before - after)
    result["outcomes"] = {s["id"]: s["verdict"] for s in scores}
    result["author_verdicts"] = dict(Counter(s["verdict"] for s in checks))
    result["author_reads"] = sum(len(s["read_ms"]) for s in checks)
    return result


if __name__ == "__main__":
    print(json.dumps(report(*replay()), sort_keys=True, allow_nan=False))
