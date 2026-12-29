"""Only run on synthetic data inside the isolated Trino 484 namespace."""

from __future__ import annotations

import json
import re
import threading
from http.server import ThreadingHTTPServer

from trial.admission_run import PREFIX, Sink, _send, check, items, lock
from trial.profile_reader import DISTRIBUTED, _digest, _output
from trial.transfer_stream import Streams, meter


def difference(before: dict, after: dict, db: str) -> list[int]:
    check(db in before and set(before) == set(after) == {"erp", "wms"})
    check(all(before[k] == after[k] for k in before if k != db))
    counts = [b - a for a, b in zip(before[db], after[db], strict=True)]
    check(len(counts) == 5 and all(type(n) is int and n >= 0 for n in counts))
    check(counts[2] <= sum(counts[:2]))
    return counts


def scans(tree: dict, db: str) -> list[str]:
    root = tree["0"]
    check(root["name"] == "Output" and root["outputs"] and root["id"].isascii() and root["id"].isdecimal())
    check(all(k.isascii() and k.isdecimal() and isinstance(v, dict) and v for k, v in tree.items()))
    check(all(isinstance(f[k], str) and f[k].strip() for f in root["outputs"] for k in ("name", "type")))
    stack = list(tree.values())
    tables = []
    while stack:
        node = stack.pop()
        if "Scan" in node["name"]:
            check(node["name"] in ("TableScan", "ScanFilter", "ScanFilterProject", "ScanProject"))
            descriptor = node["descriptor"]["table"]
            check(descriptor.startswith(db + ":"))
            tables.append(descriptor)
        stack.extend(node["children"])
    check(bool(tables))
    return sorted(tables)


def pushed(tables: list[str]) -> list[str]:
    """Only for this trial's one-field JDBC aggregates, without assuming the SQL type."""
    fields = []
    for desc in tables:
        if ":Query[SELECT " not in desc:
            continue
        statement = desc.split(":Query[", 1)[1].split("]", 1)[0]
        if "count(*)" in statement.lower():
            fields.extend(re.findall(r'(?i)\bGROUP BY ["`]([a-z_]+)["`]', statement))
    return sorted(fields)


def observe(streams: Streams, db: str, sql: str, phase: str) -> dict:
    before = streams.snapshot()
    data, elapsed, event = _send("native", "t001-native", sql)
    counts = difference(before, streams.snapshot(), db)
    meta, ctx, stat = event["metadata"], event["context"], event["statistics"]
    check(meta["query"] == sql and meta["queryState"] == "FINISHED" and not event.get("failureInfo"))
    check(ctx["user"] == "native" and ctx["source"] == "t001-native" and ctx["resourceGroupId"] == ["trial"])
    inputs = sorted(t["catalogName"] for t in event["ioMetadata"].get("inputs", []))
    tables = []
    if phase == "validate":
        check(data == [[True]])
    if phase == "plan":
        check(len(data) == len(data[0]) == 1)
        tables = scans(json.loads(data[0][0]), db)
    if phase == "read":
        check(bool(inputs) and set(inputs) == {db})
    else:
        check(not inputs)
    return dict(
        phase=phase,
        statement=_digest(sql),
        event=_digest(meta["queryId"]),
        group=ctx["resourceGroupId"],
        user=ctx["user"],
        client=ctx["source"],
        state=meta["queryState"],
        inputs=inputs,
        ns=elapsed,
        started=event["createTime"],
        ended=event["endTime"],
        physical_rows=stat["physicalInputRows"],
        physical_bytes=stat["physicalInputBytes"],
        processed=stat["processedInputBytes"],
        memory=stat["peakUserMemoryBytes"],
        rows=sorted(data) if phase == "read" else None,
        db=db,
        stream=counts,
        tables=tables,
    )


def run(jobs: list[tuple[str, str]]) -> None:
    with ThreadingHTTPServer(("127.0.0.1", 19813), Sink) as server, meter() as streams:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for db, sql in jobs:
                check(db in ("erp", "wms") and sql.startswith("SELECT ") and ";" not in sql)
                for phase, prefix in (("validate", PREFIX), ("plan", DISTRIBUTED), ("read", "")):
                    _output(observe(streams, db, prefix + sql, phase))
            with lock:
                check(not items)
        finally:
            server.shutdown()
