"""Audit both reasoning settings, including failures, revisions and paired differences."""

from __future__ import annotations

import json
from collections.abc import Iterator

from ontaix_engine.analytics.event_program import pair_value
from trial import shape_score as shared
from trial.effort_data import DOMAINS, SEEDS, fixture
from trial.effort_policy import prepare
from trial.effort_requests import ARMS, EFFORT, spec, verified
from trial.effort_rounds import PRIOR, rounds
from trial.effort_truth import answers
from trial.guided_score import paired
from trial.postgres_load import _check

SETUP = "6bfad80c416bce5999bba61d244d9ced156ec201fb3788215f3d1869e3e2572f"
CALLS = "d4b8739216f3ee817846708de315dcbc01ff9de2a26cc7902d4bbdf417c9da13"
READS = "e9e2ed5448ec8c23768896bf5922dcda8998d5e58b52fd31eba1a1e82701fbbe"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


def grade(job: dict, end: dict, drafts: list[dict], observations: list[dict]) -> dict:
    result = shared.grade(job, end, drafts, observations, answers=answers, spec=spec, single=DOMAINS[0])
    operation = end["reply"].get("calculation", {}).get("result", [])
    if "sql" in drafts[0] and operation[:1] == ["shared_days"]:
        for row in result["observed"]:
            if row == [[None]]:
                result["verdict"] = "pair_limit"
            else:
                pair_value(row)
        if any(
            row != [[None]] and row != [[v]]
            for row, v in zip(result["observed"], result["expected"], strict=True)
        ):
            result["verdict"] = "wrong_number"
    return result


def replay(*, peers: bool = True) -> tuple[list, list, dict]:
    initial, final, meters = rounds(list(records("calls.jsonl", CALLS)), peers=peers)
    return shared.replay_trial(
        initial,
        final,
        meters,
        records("setup.jsonl", SETUP),
        records("reads.jsonl", READS),
        DOMAINS,
        SEEDS,
        fixture,
        prepare,
        answers,
        grade,
    )


def summary(rows: list[dict], base: list[dict] | None = None) -> dict:
    result = shared.summary(rows, base, domains=DOMAINS, seeds=SEEDS, per_domain=8, absent=4, excluded=2)
    for arm, item in result.items():
        group = [r for r in rows if r["arm"] == arm]
        old = {r["id"]: r["metrics"] for r in base or [] if r["arm"] == arm}
        calls = [r["metrics"] for r in group] + [old[r["id"]] for r in group if "parent" in r]
        item["reasoning_tokens"] = (
            sum(c["reasoning"] for c in calls) if all(c["reasoning"] is not None for c in calls) else None
        )
        item["empty_responses"] = sum(c["no_content"] for c in calls)
        item["partial"] = {
            r["id"]: raw for r in group if (raw := r["observed"]) and r["verdict"] == "pair_limit"
        }
        item["abstained"] = item["supported"] - item["executed"] + len(item["partial"])
        item["accepted_on_either"] = [
            r["id"]
            for r in group
            if not r["supported"]
            and (r["metrics"]["attempted"] or ("parent" in r and old[r["id"]]["attempted"]))
        ]
    return result


def prefer_low(first: dict, final: dict) -> bool:
    baseline, low = EFFORT
    gain = final[low]["composed"]["correct"] - final[baseline]["composed"]["correct"]
    if gain < 2:
        return False
    for stage in (first, final):
        a, b = (stage[e]["composed"] for e in EFFORT)
        if len(b["misses"]) > len(a["misses"]) or b["false_acceptance"] > a["false_acceptance"]:
            return False
    return True


def report(initial: list, completed: list, meters: dict) -> dict:
    first = {}
    final = {}
    peers = {}
    for effort in EFFORT:
        original = [r for r in initial if r["effort"] == effort]
        outcomes = [r for r in completed if r["effort"] == effort]
        first[effort] = summary(original)
        arms = final[effort] = summary(outcomes, original)
        peers[effort] = {arm: paired(arms["composed"], arms[arm]) for arm in ARMS if arm != "composed"}
    totals = [v for arms in final.values() for v in arms.values()]
    _check(abs(sum(p["eur"] for p in totals) - meters["eur"]) < 1e-8)
    _check(sum(p["http_ms"]["count"] for p in totals) == meters["requests"])
    return dict(
        meters=meters,
        series_eur=PRIOR + meters["eur"],
        first=first,
        final=final,
        comparison=peers,
        low_vs_none={arm: paired(final["low"][arm], final["none"][arm]) for arm in ARMS},
        prefer_low=prefer_low(first, final),
    )


if __name__ == "__main__":
    print(json.dumps(report(*replay()), sort_keys=True, allow_nan=False))
