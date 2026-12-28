"""Run only in the isolated trial network namespace with two generated TPC-H catalogs."""

from __future__ import annotations

import hashlib
import http.client
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

READERS = {
    "native": ("native", "t001-native", ("erp",)),
    "checker": ("t001_check", "t001-native", ("erp",)),
    "erp": ("ds-erp", "ds-erp", ("erp",)),
    "fin": ("ds-fin", "ds-fin", ("fin",)),
    "both": ("native", "t001-native", ("erp", "fin")),
}
BURSTS = {
    "native": ("native",) * 6,
    "dedicated": ("erp",) * 6,
    "mixed": ("native", "erp", "checker") * 2,
    "disjoint": ("erp", "fin") * 3,
    "federated": ("both", "erp", "fin", "checker", "both", "native"),
}
PREFIX = "EXPLAIN (TYPE VALIDATE) "
items: dict[str, dict] = {}
lock = threading.Condition()


def check(condition: bool) -> None:
    if not condition:
        raise ValueError("Invalid trial event.")


def template(reader: str) -> str:
    catalogs = READERS[reader][2]
    branches = [
        "SELECT orderkey, " + str({"erp": 1, "fin": 3}[c]) + " AS weight FROM " + c + ".tiny.orders"
        for c in catalogs
    ]
    return (
        "SELECT sum(weight * mod(mod(orderkey,4) + k,31)) FROM ("
        + " UNION ALL ".join(branches)
        + ") o CROSS JOIN UNNEST(sequence(1,768)) AS t(k)"
    )


def expected(reader: str) -> int:
    # Each block of eight successive sparse order keys has two of each residue modulo four.
    total = sum((k + offset) % 31 for k in range(1, 769) for offset in range(4)) * 3750
    return total * sum({"erp": 1, "fin": 3}[c] for c in READERS[reader][2])


def schedule() -> list[tuple[str, tuple[str, ...]]]:
    return [("forward-" + n, group) for n, group in BURSTS.items()] + [
        ("reverse-" + n, group[::-1]) for n, group in reversed(BURSTS.items())
    ]


class Sink(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        check(self.path == "/trino-events")
        length = int(self.headers["Content-Length"])
        check(0 < length < 2500000)
        event = json.loads(self.rfile.read(length))
        key = event["metadata"]["queryId"]
        with lock:
            check(key not in items)
            items[key] = event
            lock.notify_all()
        self.send_response(200)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        pass


def _send(user: str, source: str, sql: str) -> tuple[list, int, dict]:
    headers = {"X-Trino-User": user, "X-Trino-Source": source}
    state: dict = {}
    data = []
    started = time.perf_counter_ns()
    while True:
        client = http.client.HTTPConnection("127.0.0.1", 8080, timeout=70)
        try:
            if not state:
                client.request("POST", "/v1/statement", body=sql.encode(), headers=headers)
            else:
                u = urlsplit(str(state["nextUri"]))
                check(
                    u.scheme == "http"
                    and u.hostname == "127.0.0.1"
                    and u.port == 8080
                    and u.path.startswith("/v1/statement/")
                )
                client.request("GET", u.path + ("?" + u.query if u.query else ""), headers=headers)
            res = client.getresponse()
            check(res.status == 200)
            state = json.loads(res.read())
        finally:
            client.close()
        data.extend(state.get("data", []))
        if "nextUri" not in state:
            break
    elapsed = time.perf_counter_ns() - started
    qid = state["id"]
    with lock:
        if not lock.wait_for(lambda: qid in items, timeout=15):
            raise ValueError("No matching query event")
        e = items.pop(qid)
    if "error" in state:
        raise ValueError(state["error"]["errorName"])
    return data, elapsed, e


def observe(reader: str, plan: bool) -> dict:
    user, source, catalogs = READERS[reader]
    sql = (PREFIX if plan else "") + template(reader)
    data, elapsed, e = _send(user, source, sql)
    meta, ctx, stats = e["metadata"], e["context"], e["statistics"]
    check(meta["query"] == sql and meta["queryState"] == "FINISHED" and not e.get("failureInfo"))
    check(ctx["user"] == user and ctx["source"] == source)
    inputs = sorted(t["catalogName"] for t in e["ioMetadata"].get("inputs", []))
    check(inputs == ([] if plan else sorted(catalogs)))
    check(len(data) == len(data[0]) == 1)
    value = data[0][0]
    check(value is True if plan else type(value) is int and value == expected(reader))
    return dict(
        reader=reader,
        plan=plan,
        user=user,
        source=source,
        catalogs=inputs,
        value=value,
        query_sha256=hashlib.sha256(sql.encode()).hexdigest(),
        id_sha256=hashlib.sha256(meta["queryId"].encode()).hexdigest(),
        group=ctx["resourceGroupId"],
        state=meta["queryState"],
        create_time=e["createTime"],
        execution_start_time=e["executionStartTime"],
        end_time=e["endTime"],
        wall_time=stats["wallTime"],
        queued_time=stats["queuedTime"],
        client_ns=elapsed,
        input_rows=stats["physicalInputRows"],
        output_rows=stats["outputRows"],
    )


def burst(readers: tuple[str, ...]) -> list[dict]:
    barrier = threading.Barrier(len(readers), timeout=15)

    def run(reader: str, plan: bool) -> dict:
        barrier.wait()
        return observe(reader, plan)

    with ThreadPoolExecutor(max_workers=len(readers)) as pool:
        plans = list(pool.map(lambda name: run(name, True), readers))
        results = list(pool.map(lambda name: run(name, False), readers))
    return plans + results


def main() -> None:
    with ThreadingHTTPServer(("127.0.0.1", 19813), Sink) as server:
        server.request_queue_size = 16
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for name, group in [("warmup-both", ("both",)), ("warmup-erp", ("erp",)), *schedule()]:
                print(json.dumps({"name": name, "events": burst(group)}, separators=(",", ":")), flush=True)
            with lock:
                check(not items)
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
