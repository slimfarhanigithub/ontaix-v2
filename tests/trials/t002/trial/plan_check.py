"""The plan check of a query across data sources, from Trino's plan only (nothing runs at a data source).

A query on one data source is not refused here: its route is decided elsewhere. A query across data
sources runs only when every remote scan applies a filter at its data source and the rows to move,
summed over the remote scans, are estimated within the limit. A scan without an estimate is refused:
what cannot be measured is not allowed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from trial.trino_client import Plan, RemoteScan


@dataclass
class Decision:
    allowed: bool
    cross_source: bool
    estimated_rows: float | None
    reasons: list[str] = field(default_factory=list)
    scans: list[RemoteScan] = field(default_factory=list)


def check(plan: Plan, row_limit: int) -> Decision:
    catalogs = {s.catalog for s in plan.scans}
    if len(catalogs) <= 1:
        return Decision(allowed=True, cross_source=False, estimated_rows=_total(plan.scans), scans=plan.scans)
    reasons = []
    for scan in plan.scans:
        if not scan.filter_at_source:
            reasons.append(f"{_name(scan)}: no filter is applied at the data source")
        if scan.estimated_rows is None:
            reasons.append(f"{_name(scan)}: the plan gives no estimate of the rows to move")
    total = _total(plan.scans)
    if total is not None and total > row_limit:
        reasons.append(f"the rows to move are estimated at {total:,.0f}, above the limit of {row_limit:,}")
    return Decision(allowed=not reasons, cross_source=True, estimated_rows=total, reasons=reasons, scans=plan.scans)


def work_left_in_trino(plan: Plan) -> dict[str, bool]:
    """Which operations Trino still does itself after push-down, read from the distributed plan."""
    text = plan.text
    return {
        "aggregation": "Aggregate[" in text,
        "join": "Join[" in text,
        "filter": "filterPredicate" in text,
        "top_n_or_limit": "TopN[" in text or "TopNPartial[" in text or "Limit[" in text,
    }


def _total(scans: list[RemoteScan]) -> float | None:
    if any(s.estimated_rows is None for s in scans):
        return None
    return sum(s.estimated_rows for s in scans)


def _name(scan: RemoteScan) -> str:
    return scan.table.split(" ")[0]
