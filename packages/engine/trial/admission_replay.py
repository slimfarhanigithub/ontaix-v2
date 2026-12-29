"""Audit only the isolated coordinator study. No workloads or archived SQL run here."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from statistics import median

from trial import admission_run as harness
from trial import load_report as timing
from trial.evidence_json import read_object

TRIAL = Path(__file__).parent
ROOT = TRIAL.parents[2] / "docs/trials/T-001/admission"
FILE = ROOT / "events.json"
DIGEST = "7bf50f700251d20ad0f92f4430ed9f9ba19f98363807ceb7a19b9291cffc8a39"
SIDES = ("original", "shared")
FIELDS = {
    "reader",
    "plan",
    "user",
    "source",
    "catalogs",
    "value",
    "query_sha256",
    "id_sha256",
    "group",
    "state",
    "create_time",
    "execution_start_time",
    "end_time",
    "wall_time",
    "queued_time",
    "client_ns",
    "input_rows",
    "output_rows",
}


def _require(ok: bool) -> None:
    if not ok:
        raise ValueError("Invalid trial admission evidence.")


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def fingerprints() -> dict[str, str]:
    paths = [ROOT / "protocol.txt", ROOT / "original-groups.json", TRIAL / "admission_run.py"]
    paths.extend(
        TRIAL / "trino" / filename
        for filename in (
            "resource-groups.json",
            "resource-groups.properties",
            "access-control.properties",
            "rules.json",
        )
    )
    return {f.name: _sha(f.read_text(encoding="utf-8")) for f in paths}


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _require(_sha(raw) == DIGEST)
    return read_object(FILE.name, raw)


def _verify(row: dict, side: str, role: str, plan: bool, ids: set[str]) -> None:
    _require(set(row) == FIELDS)
    user, source, catalogs = harness.READERS[role]
    groups = (
        ["trial"] if side == "shared" else (["datasource", user] if user.startswith("ds-") else ["other"])
    )
    _require(row["reader"] == role and row["plan"] is plan)
    _require(row["user"] == user and row["source"] == source and row["group"] == groups)
    _require(row["state"] == "FINISHED" and row["catalogs"] == ([] if plan else sorted(catalogs)))
    _require(row["output_rows"] == 1 and row["input_rows"] == (0 if plan else 15000 * len(catalogs)))
    _require(
        all(type(row[f]) is int for f in ("input_rows", "output_rows", "client_ns")) and row["client_ns"] > 0
    )
    _require(
        row["value"] is True if plan else type(row["value"]) is int and row["value"] == harness.expected(role)
    )
    _require(row["query_sha256"] == _sha((harness.PREFIX if plan else "") + harness.template(role)))
    uid = row["id_sha256"]
    _require(bool(re.fullmatch("[0-9a-f]{64}", uid)) and uid not in ids)
    ids.add(uid)
    wall, queue = row["wall_time"], row["queued_time"]
    _require(all(type(v) in (float, int) and math.isfinite(v) for v in (wall, queue)))
    _require(0 <= queue < wall)
    elapsed = timing.instant_ns(row["end_time"]) - timing.instant_ns(row["create_time"])
    duration = timing.duration_ns(row)
    _require(abs(round(wall * 1e9) - elapsed) <= 1)
    _require(duration is not None and 0 < duration <= elapsed - round(queue * 1e9) + 1)


def _side(side: str, batches: list[dict], ids: set[str]) -> dict:
    expected = [("warmup-both", ("both",)), ("warmup-erp", ("erp",)), *harness.schedule()]
    measured = []
    previous = 0
    for i, (batch, (label, readers)) in enumerate(zip(batches, expected, strict=True)):
        _require(set(batch) == {"name", "events"} and batch["name"] == label)
        n = len(readers)
        _require(len(batch["events"]) == 2 * n)
        for plan, phase in ((True, batch["events"][:n]), (False, batch["events"][n:])):
            for event, reader in zip(phase, readers, strict=True):
                _verify(event, side, reader, plan, ids)
                _require(timing.instant_ns(event["create_time"]) >= previous)
            previous = max(timing.instant_ns(r["end_time"]) for r in phase)
            if i >= 2:
                measured.extend(dict(row, run=label, physical_input_rows=row["input_rows"]) for row in phase)
    _require(len(measured) == 120)
    return timing.summarize(measured)


def audit(data: dict) -> dict:
    _require(data["files"] == fingerprints() and set(data["runs"]) == set(SIDES))
    ids: set[str] = set()
    result = {name: _side(name, data["runs"][name], ids) for name in SIDES}
    _require(len(ids) == 248 and json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return result


def passed(data: dict) -> bool:
    summary = audit(data)
    old, new = (summary[name] for name in SIDES)
    if max(old["peak_by_recorded_input_catalog"].values()) <= 2 or new["all_logged_events_peak"] != 2:
        return False
    for side in SIDES:
        for batch in data["runs"][side][2:]:
            reads = batch["events"][6:]
            if timing.peak(reads, "create_time") != 6:
                return False
            if side == "shared":
                if timing.peak(reads, "execution_start_time") != 2:
                    return False
                # A reader waiting until another has completed gives evidence of actual queueing.
                first_end = min(timing.instant_ns(e["end_time"]) for e in reads)
                if not any(
                    timing.instant_ns(e["create_time"]) + round(e["queued_time"] * 1e9) >= first_end
                    for e in reads
                ):
                    return False
    return all(
        0 < (timing.duration_ns(e) or 0) < 20 * 10**9 for b in data["runs"]["shared"] for e in b["events"]
    )


if __name__ == "__main__":
    data = load()
    for side, report in audit(data).items():
        print(side, "peak", report["all_logged_events_peak"], report["peak_by_recorded_input_catalog"])
        for name in (*harness.BURSTS, "overall"):
            events = [
                e
                for b in data["runs"][side][2:]
                if name == "overall" or b["name"].endswith("-" + name)
                for e in b["events"]
                if not e["plan"]
            ]
            wall = sorted(e["wall_time"] * 1000 for e in events)
            queue = median(e["queued_time"] for e in events) * 1000
            print(
                f"{name} wall ms median {median(wall):.2f} p95 {wall[math.ceil(0.95 * len(wall)) - 1]:.2f} "
                f"queue median {queue:.2f} ms peak by catalog {timing.peaks_by_catalog(events)}"
            )
    print("Admission checks passed", passed(data))
