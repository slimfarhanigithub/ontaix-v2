"""Run in the offline benchmark namespace. Only aggregate outputs and event counters leave it."""

from __future__ import annotations

import hashlib
import json
import threading
from http.server import ThreadingHTTPServer

from trial.admission_run import PREFIX, Sink, _send, check, items, lock

DISTRIBUTED = "EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON) "


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _output(value: object) -> None:
    print(json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")), flush=True)


def _observe(sql: str, phase: str) -> list:
    data, elapsed, event = _send("native", "t001-native", sql)
    meta, ctx, stat = event["metadata"], event["context"], event["statistics"]
    check(meta["query"] == sql and meta["queryState"] == "FINISHED" and not event.get("failureInfo"))
    check(ctx["user"] == "native" and ctx["source"] == "t001-native" and ctx["resourceGroupId"] == ["trial"])
    inputs = sorted(t["catalogName"] for t in event["ioMetadata"].get("inputs", []))
    _output(
        dict(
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
            physical_rows=stat.get("physicalInputRows"),
            physical_bytes=stat.get("physicalInputBytes"),
            bytes_by_kind={k: v for k, v in stat.items() if k.endswith("Bytes") and type(v) is int},
            memory=stat.get("peakUserMemoryBytes"),
            cpu=stat.get("cpuTime"),
            rows=sorted(data) if phase == "read" else None,
        )
    )
    return data


def run(statements: list[str]) -> None:
    with ThreadingHTTPServer(("127.0.0.1", 19813), Sink) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for sql in statements:
                check(sql.startswith("SELECT ") and ";" not in sql)
                check(_observe(PREFIX + sql, "validate") == [[True]])
                plan = _observe(DISTRIBUTED + sql, "plan")
                check(len(plan) == len(plan[0]) == 1)
                tree = json.loads(plan[0][0])
                root = tree["0"]
                check(
                    root["name"] == "Output"
                    and root["outputs"]
                    and root["id"].isascii()
                    and root["id"].isdecimal()
                )
                check(
                    all(k.isascii() and k.isdecimal() and isinstance(v, dict) and v for k, v in tree.items())
                )
                check(
                    all(
                        isinstance(f[k], str) and f[k].strip()
                        for f in root["outputs"]
                        for k in ("name", "type")
                    )
                )
                _observe(sql, "read")
            with lock:
                check(not items)
        finally:
            server.shutdown()
