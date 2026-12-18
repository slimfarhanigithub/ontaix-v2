"""Model spend of trial T-001, from the proxy's log of every model call.

    uv run python -m trial.spend_report

The engine's calls come on the routes ``reasoning`` and ``nonreasoning``, the native engine's on
``native``. Prices are those of gpt-6-sol, Data Zone Standard (EU), in the proxy. Writes
docs/trials/T-001/spend.json.
"""

from __future__ import annotations

import json
from collections import defaultdict

from trial import common


def main() -> None:
    rows = [
        json.loads(line)
        for line in (common.LOGS / "usage.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    chats = [r for r in rows if r.get("kind") == "chat"]
    by: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in chats:
        key = (r.get("run") or "", r["role"])
        by[key]["calls"] += 1
        by[key]["failed"] += r["status"] != 200
        by[key]["prompt_tokens"] += r["prompt_tokens"]
        by[key]["cached_tokens"] += r["cached_tokens"]
        by[key]["completion_tokens"] += r["completion_tokens"]
        by[key]["reasoning_tokens"] += r["reasoning_tokens"]
        by[key]["retries_429"] += r.get("retries_429", 0)
        by[key]["eur"] += r["eur"]
    report = [
        {"run": run, "route": role, **{k: round(v, 4) for k, v in values.items()}}
        for (run, role), values in sorted(by.items())
    ]
    total = round(sum(r["eur"] for r in chats), 2)
    path = common.write_result(
        "spend",
        {
            **common.run_info("spend"),
            "eur_total": total,
            "by_run_and_route": report,
            "embedding_calls": sum(1 for r in rows if r.get("kind") == "embed"),
            "rerank_calls": sum(1 for r in rows if r.get("kind") == "rerank"),
        },
    )
    for line in report:
        print(line)
    print(f"total EUR {total}; {path}")


if __name__ == "__main__":
    main()
