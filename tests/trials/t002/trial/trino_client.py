"""Runs statements on the Trino of the trial and reads what each run moved, from Trino's own query info.

Rows moved from a data source are the rows the table scan operators of that catalog received
(`physicalInputPositions` of the operator summaries), mapped to their catalog through the table scan
nodes of the executed plan. A pass-through query is a table scan too, of a query relation.
"""

from __future__ import annotations

import json
import math
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

import requests
import trino

from trial import settings


@dataclass
class TrinoRun:
    query_id: str
    rows: list[tuple]
    elapsed_ms: float
    wall_ms: float
    rows_from_source: dict[str, int]
    rows_out: int
    state: str
    error: str | None = None
    error_name: str | None = None


@dataclass
class RemoteScan:
    catalog: str
    table: str
    estimated_rows: float | None
    pushed: str
    filter_at_source: bool
    query_relation: bool


@dataclass
class Plan:
    scans: list[RemoteScan] = field(default_factory=list)
    text: str = ""


def connect(source: str = "t002", session: dict[str, Any] | None = None, client_tags: list[str] | None = None):
    return trino.dbapi.connect(
        host="localhost",
        port=settings.trino_port(),
        user=settings.TRINO_USER,
        source=source,
        session_properties=session or {},
        client_tags=client_tags or [],
    )


def run(sql: str, session: dict[str, Any] | None = None, source: str = "t002") -> TrinoRun:
    """Runs one statement and returns its rows with what it moved. A failure is returned, not raised."""
    con = connect(source=source, session=session)
    cur = con.cursor()
    started = time.perf_counter()
    rows: list[tuple] = []
    error = error_name = None
    try:
        cur.execute(sql)
        rows = [tuple(r) for r in cur.fetchall()]
    except trino.exceptions.TrinoQueryError as exc:
        error, error_name = exc.message, exc.error_name
    wall_ms = (time.perf_counter() - started) * 1000
    query_id = cur.query_id
    con.close()
    info = query_info(query_id)
    return TrinoRun(
        query_id=query_id,
        rows=rows,
        elapsed_ms=_duration_ms(info["queryStats"]["elapsedTime"]),
        wall_ms=wall_ms,
        rows_from_source=rows_per_catalog(info),
        rows_out=int(info["queryStats"].get("outputPositions") or 0),
        state=info["state"],
        error=error,
        error_name=error_name,
    )


def query_info(query_id: str) -> dict:
    response = requests.get(
        f"http://localhost:{settings.trino_port()}/v1/query/{query_id}",
        headers={"X-Trino-User": settings.TRINO_USER},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def kill(query_id: str, message: str = "cancelled by trial T-002") -> None:
    con = connect()
    cur = con.cursor()
    cur.execute(f"CALL system.runtime.kill_query(query_id => '{query_id}', message => '{message}')")
    cur.fetchall()
    con.close()


def query_state(query_id: str) -> str:
    return query_info(query_id)["state"]


def explain(sql: str, session: dict[str, Any] | None = None) -> Plan:
    """The distributed plan of a statement, without running it: its remote scans with their estimates."""
    con = connect(session=session)
    cur = con.cursor()
    cur.execute(f"EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON) {sql}")
    document = json.loads(cur.fetchall()[0][0])
    cur.execute(f"EXPLAIN (TYPE DISTRIBUTED) {sql}")
    text = cur.fetchall()[0][0]
    con.close()
    scans: list[RemoteScan] = []
    for fragment in document.values():
        _collect_scans(fragment, scans)
    return Plan(scans=scans, text=text)


def rows_per_catalog(info: dict) -> dict[str, int]:
    scan_catalog: dict[str, str] = {}
    _scan_nodes(info.get("stages"), scan_catalog)
    totals: dict[str, int] = defaultdict(int)
    for op in info["queryStats"].get("operatorSummaries", []):
        node = op.get("sourceId") or op.get("planNodeId")
        if node in scan_catalog and op["operatorType"] in ("TableScanOperator", "ScanFilterAndProjectOperator"):
            totals[scan_catalog[node]] += int(op.get("physicalInputPositions") or 0)
    return dict(totals)


def _scan_nodes(node: Any, out: dict[str, str]) -> None:
    if isinstance(node, dict):
        if node.get("@type") == "tableScan":
            out[node["id"]] = node["table"]["catalogHandle"].split(":")[0]
        for value in node.values():
            _scan_nodes(value, out)
    elif isinstance(node, list):
        for value in node:
            _scan_nodes(value, out)


def _collect_scans(node: dict, out: list[RemoteScan]) -> None:
    name = node.get("name", "")
    if name in ("TableScan", "ScanFilter", "ScanProject", "ScanFilterProject"):
        table = node.get("descriptor", {}).get("table", "")
        catalog = table.split(":")[0]
        estimates = node.get("estimates") or []
        # A ScanFilter carries two estimates (the scan, then after the filter in Trino); the first is what
        # the data source sends.
        estimated = estimates[0].get("outputRowCount") if estimates else None
        query_relation = ":Query[" in table
        filter_at_source = "constraint on" in table or (query_relation and " WHERE " in table.upper())
        out.append(
            RemoteScan(
                catalog=catalog,
                table=table,
                estimated_rows=_estimate(estimated),
                pushed=table,
                filter_at_source=filter_at_source,
                query_relation=query_relation,
            )
        )
    for child in node.get("children", []):
        _collect_scans(child, out)


def _estimate(value: Any) -> float | None:
    """A row estimate of the plan; Trino writes "NaN" when it has none."""
    if value is None:
        return None
    number = float(value)
    return None if math.isnan(number) else number


def _duration_ms(text: str) -> float:
    units = {"ns": 1e-6, "us": 1e-3, "ms": 1.0, "s": 1000.0, "m": 60000.0, "h": 3600000.0, "d": 86400000.0}
    for unit in sorted(units, key=len, reverse=True):
        if text.endswith(unit):
            return float(text[: -len(unit)]) * units[unit]
    raise ValueError(f"unknown duration {text!r}")
