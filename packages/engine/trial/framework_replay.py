"""Verify the frozen five-way controls without peer processes, a provider or a database."""

from __future__ import annotations

import json
import re
from collections import Counter

from ontaix_engine.provider_json import decode_response, unique_fields
from trial import concise_requests
from trial import integer_requests as study
from trial.candidate_adapter import assess
from trial.candidate_preflight import Probe
from trial.framework_compare import body, payload
from trial.framework_inputs import ADDITIONAL, ARMS, bank, digest, fingerprint
from trial.holdout_requests import verified
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_stats import _timings

ROOT = study.ROOT.parent / "five-frameworks"
PIN = "cda53737834666ce5a376e1e69ed230cac2e948f663a7e9632a54e834cffbd4b"
ARCHIVE = "862840ca95018f5dbb7bb2a9af3306b34f90998ca247f53e474df2b9a222f6f4"
PROTOCOL = "f99da01ea27968afe4038ac16f4e9fa6de2862b49e4ec9efdc2142f268bd2383"
EXPECTED = {
    "scripted": dict(sql=150, gap=3, blocked=97, invalid=36),
    "retained": dict(sql=84, gap=12),
    "all": dict(sql=234, gap=15, blocked=97, invalid=36),
}


def _records() -> list[dict]:
    _check(verified("protocol.md", PROTOCOL, folder=ROOT).count(PIN) == 1)
    lines = verified("controls.jsonl", ARCHIVE, folder=ROOT).splitlines()
    _check(len(lines) == 3830)
    return [decode_response(line) for line in lines]


def _decision(group: dict[str, Probe]) -> str:
    # Recompile the current opt-in path once per SQL case. Historical .expected
    # fields predate the derived compiler and are absent for reconstructed donors.
    p = group["native"]
    if p.kind == "sql":
        result = assess(p.job, payload(p.raw), None, derived=True, additional_peers=True)
        _check(result.kind == "sql" and result.attempted and bool(result.sql) and not result.missing)
        return _sha(compact([result.sql, []]))
    missing = []
    if p.kind == "gap":
        missing = decode_response(p.raw)["missing"]
        _check(len(missing) == 1 and all(group[a].raw == "REFUSE: " + missing[0] for a in ARMS[1:]))
    return _sha(compact([None, missing]))


def _reference() -> dict[str, str]:
    _check(digest() == PIN and len(bank()) == 382)
    return {fingerprint(g): _decision(g) for g in bank()}


def _positive(value: object) -> bool:
    return type(value) is int and value > 0


def _summary(rows: list[dict]) -> dict:
    scripted, retained = [], []
    for group, row in zip(bank(), rows, strict=True):
        target = retained if group["native"].name.startswith("retained-") else scripted
        target.append(row)
    _check(len(scripted) == 286 and len(retained) == 96)
    names = Counter(g["native"].name for g in bank())
    _check(sum(n for name, n in names.items() if name.startswith("boundary-")) == 18)
    _check(all(names["retained-" + arm] == 32 for arm in study.ARMS))
    result = {}
    for label, subset in (("scripted", scripted), ("retained", retained), ("all", rows)):
        counts = Counter(r["kind"] for r in subset)
        _check(counts == EXPECTED[label])
        result[label] = dict(
            cases=len(subset), kinds=dict(counts), attempted=sum(r["attempted"] for r in subset)
        )
    return result


def _audit(records: list[dict], decisions: dict[str, str]) -> dict:
    _check(len(records) == 3830 and len(decisions) == 382)
    stream = iter(records)
    forward: dict[str, list[dict]] = {}
    arms: dict[str, dict] = {}
    prompts: dict[tuple, tuple] = {}
    for reverse in (False, True):
        for arm in ARMS[::-1] if reverse else ARMS:
            header = next(stream)
            _check(set(header) == {"arm", "reverse", "bank", "exchange_ns"})
            _check(header["arm"] == arm and header["reverse"] is reverse and header["bank"] == PIN)
            _check(_positive(header["exchange_ns"]))
            batch, times = [], []
            for group in bank()[::-1] if reverse else bank():
                p = group[arm]
                key = fingerprint(group)
                row = next(stream).copy()
                _check(
                    set(row)
                    == {"key", "raw", "request", "size", "kind", "attempted", "decision", "assessment_ns"}
                )
                _check(row["key"] == key and row["raw"] == _sha(p.raw))
                _check(row["kind"] == p.kind and row["attempted"] is (p.kind != "gap"))
                _check(row["decision"] == decisions[key])
                _check(_positive(row["assessment_ns"]) and _positive(row["size"]) and row["size"] <= 8500)
                _check(isinstance(row["request"], str) and bool(re.fullmatch("[0-9a-f]{64}", row["request"])))
                # The two custom paths share a prompt. For the original peer
                # packages only the pinned request hashes and sizes are available.
                template = "custom" if arm in ADDITIONAL else arm
                prompt = (template, p.job["domain"], p.job["question"])
                stamp = (row["request"], row["size"])
                if prompt not in prompts and template in {"native", "custom"}:
                    request = (
                        body(p.job) if template == "custom" else concise_requests.own(p.job, weekly=True)
                    )
                    wire = compact(request)
                    _check(stamp == (_sha(wire), len(wire.encode())))
                _check(prompts.setdefault(prompt, stamp) == stamp)
                times.append(row.pop("assessment_ns"))
                batch.append(row)
            if reverse:
                _check(batch == forward[arm][::-1])
            else:
                forward[arm] = batch
                _check(len({r["request"] for r in batch}) == 31)
                arms[arm] = dict(
                    max_request_bytes=max(r["size"] for r in batch),
                    non_timing_sha256=_sha(compact(batch)),
                )
            arms[arm]["reverse" if reverse else "forward"] = dict(
                exchange_ns=header["exchange_ns"], assessment_ns=_timings(times)
            )
    _check(next(stream, None) is None)
    reference = forward["native"]
    for batch in forward.values():
        for a, b in zip(reference, batch, strict=True):
            _check(all(a[k] == b[k] for k in ("key", "kind", "attempted", "decision")))
    return dict(
        bank_sha256=PIN,
        controls_sha256=ARCHIVE,
        batches=2 * len(arms),
        observations=len(records) - 2 * len(arms),
        per_path=_summary(reference),
        matching_groups=len(reference),
        matching_repeats=sum(map(len, forward.values())),
        wrongful_admissions=sum(
            r["kind"] == "sql" and group["native"].kind != "sql"
            for group, r in zip(bank(), reference, strict=True)
        ),
        arms=arms,
    )


def replay() -> dict:
    return _audit(_records(), _reference())


if __name__ == "__main__":
    expected = json.loads(
        (ROOT / "results.json").read_text(encoding="utf-8"), object_pairs_hook=unique_fields
    )
    result = replay()
    _check(compact(expected) == compact(result))
    print(json.dumps(result, sort_keys=True, allow_nan=False))
