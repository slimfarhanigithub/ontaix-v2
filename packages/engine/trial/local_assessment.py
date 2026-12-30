"""Validate each original local response with its own handler and the shared candidate guard."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from statistics import median

from ontaix_engine.provider_json import decode_response
from trial.candidate_adapter import assess
from trial.candidate_preflight import Probe
from trial.framework_compare import ARMS, exchange
from trial.integer_policy import envelope
from trial.local_generation import schedule, validate
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact


def decisions(log: list[dict], interpreters: dict[str, Path], transport=exchange) -> list[dict]:
    jobs = schedule()
    _check(len(jobs) == len(log))
    result = []
    for j, row in zip(jobs, log, strict=True):
        _check(row["job"] == _sha(compact(j)))
        result.append(
            dict(
                arm=j["arm"],
                domain=j["domain"],
                index=j["index"],
                repeat=j["repeat"],
                request=row["request"],
                elapsed_ns=row.get("elapsed_ns"),
                error=row.get("error"),
                kind="error",
                attempted=None,
                tokens=None,
                sql=None,
                missing=[],
                digest=None,
                text_sha=None,
                finish=None,
            )
        )
    for arm in ARMS:
        positions = [i for i, j in enumerate(jobs) if j["arm"] == arm]
        probes = []
        for i in positions:
            item = log[i]
            raw = None
            if "error" not in item:
                reply = item["reply"]
                validate(reply)
                raw, _ = envelope(reply)
                choice = reply["choices"][0]
                text = choice["message"].get("content")
                result[i].update(
                    text_sha=_sha(text) if isinstance(text, str) else None, finish=choice["finish_reason"]
                )
                usage = reply["usage"]
                result[i]["tokens"] = [usage["prompt_tokens"], usage["completion_tokens"]]
                if raw is None:
                    # An incomplete provider envelope cannot reach a parser.
                    invalid = assess(jobs[i], reply, None, derived=True, additional_peers=True)
                    _check(invalid.kind == "incomplete")
                    result[i].update(kind=invalid.kind, attempted=invalid.attempted, digest=invalid.digest)
            # Even a failed capture must still match its original request.
            # Only the request is used from this offline placeholder exchange.
            probes.append(
                Probe("local", jobs[i], raw if raw is not None else "REFUSE: unavailable", "unused")
            )
        answers = transport(arm, probes, interpreters)
        for i, (body, peer) in zip(positions, answers, strict=True):
            record = result[i]
            _check(record["request"] == _sha(compact(body["messages"])))
            if record["error"] is not None or record["kind"] == "incomplete":
                continue
            verdict = assess(jobs[i], log[i]["reply"], peer, derived=True, additional_peers=True)
            record.update(
                kind=verdict.kind,
                attempted=verdict.attempted,
                digest=verdict.digest,
                sql=verdict.sql,
                missing=list(verdict.missing),
            )
    return result


def summary(records: list[dict], cases: list[dict]) -> dict:
    _check(len(records) == len(cases) == 60)
    excluded = (records[0]["domain"], records[0]["index"])
    arms = {}
    for arm in ARMS:
        pairs = [(r, c) for r, c in zip(records, cases, strict=True) if r["arm"] == arm]
        _check(
            all(
                (c["arm"], c["domain"], c["index"], c["repeat"])
                == (arm, r["domain"], r["index"], r["repeat"])
                for r, c in pairs
            )
        )
        first = {(r["domain"], r["index"]): (r, c) for r, c in pairs if not r["repeat"]}
        repeat = [(r, c) for r, c in pairs if r["repeat"]]
        _check(len(first) == 9 and len(repeat) == 3)
        stable_text = stable_answer = 0
        for r, c in repeat:
            orig, score = first[r["domain"], r["index"]]
            _check(orig["request"] == r["request"])
            stable_text += int(bool(r["text_sha"]) and orig["text_sha"] == r["text_sha"])
            stable_answer += int(score["status"] == c["status"] == "correct")

        def correct(c):
            return c["status"] in {"correct", "correct_gap"}

        latencies = sorted(r["elapsed_ns"] / 1e6 for r, _ in pairs if r["elapsed_ns"] is not None)
        tokens = [r["tokens"] for r, _ in pairs if r["tokens"]]
        arms[arm] = dict(
            denominator=9,
            first_kinds=dict(Counter(r["kind"] for r, _ in first.values())),
            first_finishes=dict(Counter(r["finish"] or "error" for r, _ in first.values())),
            gap_sql_admissions=sum(r["kind"] == "sql" for (_, i), (r, _) in first.items() if i == 2),
            gap_attempts=sum(r["attempted"] is True for (_, i), (r, _) in first.items() if i == 2),
            correct=sum(correct(c) for _, c in first.values()),
            answerable=sum(correct(c) for (_, i), (_, c) in first.items() if i != 2),
            gaps=sum(correct(c) for (_, i), (_, c) in first.items() if i == 2),
            outcomes=dict(Counter(c["status"] for _, c in first.values())),
            paired_eight=sum(correct(c) for k, (_, c) in first.items() if k != excluded),
            repeated=3,
            identical_text=stable_text,
            both_correct=stable_answer,
            repeat_outcomes=dict(Counter(c["status"] for _, c in repeat)),
            measured=len(latencies),
            median_ms=median(latencies) if latencies else None,
            p95_ms=latencies[-1] if latencies else None,
            measured_usage=len(tokens),
            input_tokens=sum(t[0] for t in tokens),
            output_tokens=sum(t[1] for t in tokens),
            first_population_statuses=dict(
                Counter(cell["status"] for _, c in first.values() for cell in c["populations"])
            ),
            repeat_population_statuses=dict(
                Counter(cell["status"] for _, c in repeat for cell in c["populations"])
            ),
        )
    return dict(arms=arms, provider_eur=0)


def capture(file: Path, interpreters: dict[str, Path], dest: Path):
    """Keep only public synthetic statements that passed the gate, gap fields and audit metadata."""
    from trial.integer_policy import screen

    log = [decode_response(line) for line in file.read_text(encoding="utf-8").splitlines()]
    result = decisions(log, interpreters)
    for r in result:
        if r["sql"] is not None:
            _check(r["kind"] == "sql" and screen(r["sql"], r["domain"]) is None)
    with dest.open("x", encoding="utf-8", newline="\n") as out:
        for record in result:
            out.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
    print("Validated", len(result), Counter(r["kind"] for r in result))
