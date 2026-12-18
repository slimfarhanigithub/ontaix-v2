"""Prints the tables of docs/trials/T-002-trino.md from results/measures.json, so that every figure of the
report is the one a run measured: `uv run python -m trial.report`."""

from __future__ import annotations

import json
import sys

from trial import settings
from trial.measures import TPCH_LABEL


def main() -> None:
    document = json.loads((settings.RESULTS / "measures.json").read_text("utf-8"))
    sections = document["sections"]
    out = sys.stdout
    run = next(iter(sections.values()))["run"]
    out.write("## Run\n\n")
    for key in ("started", "finished", "commit", "working_tree_changed", "trino_version"):
        out.write(f"- {key}: {run.get(key)}\n")
    for key in ("reference_data_at_start", "reference_data_at_end"):
        out.write(f"- {key}: {json.dumps(run.get(key))}\n")
    out.write("\n## Conformance\n\n")
    out.write(
        "| Case | Operation | Result rows | Trino: rows moved | Trino: ms | Left in Trino | "
        "Pass-through: rows moved | Pass-through: ms | Direct: ms | Equal |\n"
    )
    out.write("|---|---|---|---|---|---|---|---|---|---|\n")
    for e in sections["conformance"]["entries"]:
        r = e["routes"]
        t, p, d = r["trino"], r.get("pass_through"), r.get("direct")
        left = ", ".join(k.replace("_", " ") for k, v in e["plan"]["left_in_trino"].items() if v) or "nothing"
        name = e["case"] + (f" ({e['variant']})" if e["variant"] else "") + (" [TPC-H]" if e["tpch"] else "")
        moved = ", ".join(f"{c} {n:,}" for c, n in t["rows_from_source"].items())
        out.write(
            f"| {name} | {e['operation']} | {e['result_rows']:,} | {moved} | {t['median_ms']:,.0f} | {left} | "
            f"{_n(p, 'rows_from_source_total')} | {_ms(p)} | {_ms(d)} | {'yes' if e['equal'] else 'NO'} |\n"
        )
        sp = r.get("pass_through_server_prepare")
        if sp:
            moved_sp = _n(sp, "rows_from_source_total")
            out.write(f"| {name}, MySQL server-side prepare | | | | | | {moved_sp} | {_ms(sp)} | | |\n")
    out.write(f"\nRows marked [TPC-H]: {TPCH_LABEL}.\n")
    for section in (
        "source_timeout",
        "trino_time_limit",
        "row_limit",
        "concurrency",
        "cancellation",
        "pause",
        "plan_check",
        "estimates",
        "one_statement",
        "postgresql_parallel",
        "read_only",
    ):
        if section in sections:
            out.write(f"\n## {section}\n\n")
            for entry in sections[section]["entries"]:
                out.write(f"- {json.dumps(entry, default=str)}\n")


def _n(route: dict | None, key: str) -> str:
    return "" if route is None else f"{route[key]:,}"


def _ms(route: dict | None) -> str:
    return "" if route is None else f"{route['median_ms']:,.0f}"


if __name__ == "__main__":
    main()
