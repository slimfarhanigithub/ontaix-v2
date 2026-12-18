"""Criterion 4 of trial T-001: the load each engine puts on the data sources, from the Trino query log.

    uv run python -m trial.load_report

Every completed query of the trial's Trino is in .engine/logs/trino_queries.jsonl (event listener),
with its user, run, times and rows. The NVIDIA engine reads each source as ``ds-<source>``; the native
engine as ``native``; the trial's own checks as ``t001_check`` and its setup as ``t001_setup``.
Writes docs/trials/T-001/load.json.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime
from typing import Any

from trial import common

#: The limits of the trial's Trino, the same as trial T-002 (deploy/compose/trino of T-002).
STATEMENT_TIMEOUT_S = 20
MAX_CONCURRENT_PER_SOURCE = 2


def main() -> None:
    events = [
        json.loads(line)
        for line in (common.LOGS / "trino_queries.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        user = event.get("user") or ""
        if event.get("source") == "t001-confinement":
            continue
        if user.startswith("ds-") or user == "native":
            groups[(event.get("run") or "", user)].append(event)

    report = []
    for (run, user), items in sorted(groups.items()):
        walls = [float(e.get("wall_time") or 0) for e in items]
        runs = [float(e.get("wall_time") or 0) - float(e.get("queued_time") or 0) for e in items]
        report.append(
            {
                "run": run,
                "user": user,
                "queries": len(items),
                "failed": sum(1 for e in items if e.get("state") != "FINISHED"),
                "failures": sorted({e.get("failure") for e in items if e.get("failure")}),
                "wall_seconds_total": round(sum(walls), 1),
                "wall_seconds_max": round(max(walls), 2),
                "run_seconds_max": round(max(runs), 2),
                "queued_seconds_max": round(max(float(e.get("queued_time") or 0) for e in items), 2),
                "over_statement_timeout": sum(1 for r in runs if r > STATEMENT_TIMEOUT_S),
                "max_running_at_once": _max_overlap(items),
                "physical_input_rows_total": sum(int(e.get("physical_input_rows") or 0) for e in items),
                "output_rows_max": max(int(e.get("output_rows") or 0) for e in items),
            }
        )
    path = common.write_result(
        "load",
        {
            **common.run_info("load"),
            "limits": {
                "statement_timeout_s": STATEMENT_TIMEOUT_S,
                "max_concurrent_per_source": MAX_CONCURRENT_PER_SOURCE,
                "row_limit": None,
                "daily_query_budget": None,
            },
            "by_run_and_user": report,
        },
    )
    for line in report:
        print(line)
    print(path)


def _max_overlap(items: list[dict[str, Any]]) -> int:
    points: list[tuple[datetime, int]] = []
    for e in items:
        start, end = _time(e.get("create_time")), _time(e.get("end_time"))
        if start and end:
            points += [(start, 1), (end, -1)]
    running = peak = 0
    for _, step in sorted(points, key=lambda p: (p[0], p[1])):
        running += step
        peak = max(peak, running)
    return peak


def _time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")[:26] + "+00:00")


if __name__ == "__main__":
    main()
