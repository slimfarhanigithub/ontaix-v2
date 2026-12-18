"""Statements that keep a data source busy, for the tests of limits and cancellation.

Each statement carries a marker (its column alias) that is unique per run, so that the observers find it
on the source among the other statements of ontaix_reader. Every statement here runs far longer than the
source's own statement timeout of 20 s.
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field

from trial import conformance, trino_client

SOURCE_TIMEOUT_S = 20
SOURCE_TIMEOUT_ERROR = {
    "erp": "canceling statement due to statement timeout",
    "fin": "The query has timed out",
    "wms": "maximum statement execution time exceeded",
    "wms_server_prepare": "maximum statement execution time exceeded",
}


@dataclass
class Background:
    """A statement running on Trino in a thread of its own."""

    sql: str
    session: dict | None = None
    source: str = "t002"
    result: trino_client.TrinoRun | None = None
    thread: threading.Thread | None = field(default=None, repr=False)

    def start(self) -> Background:
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return self

    def join(self, timeout_s: float = 120.0) -> trino_client.TrinoRun | None:
        assert self.thread is not None
        self.thread.join(timeout_s)
        return self.result

    def _run(self) -> None:
        self.result = trino_client.run(self.sql, self.session, source=self.source)


def marker() -> str:
    return f"t002_{uuid.uuid4().hex[:12]}"


def heavy_native(catalog: str, mark: str) -> str:
    if catalog == "erp":
        return (
            f"SELECT count(*) AS {mark} FROM purchasing.po_item a CROSS JOIN purchasing.po_item b "
            "WHERE a.net_price + b.net_price > 0"
        )
    if catalog == "fin":
        return (
            f"SELECT COUNT_BIG(*) AS {mark} FROM dbo.invoice_line a CROSS JOIN dbo.invoice_line b "
            "WHERE a.line_amount + b.line_amount > 0"
        )
    if catalog in ("wms", "wms_server_prepare"):
        return (
            f"SELECT COUNT(*) AS {mark} FROM wms.wareneingang_position a CROSS JOIN wms.wareneingang_position b "
            "WHERE a.menge_geliefert + b.menge_geliefert > 0"
        )
    raise KeyError(catalog)


def heavy_pass_through(catalog: str, mark: str) -> str:
    return conformance.pass_through(catalog, heavy_native(catalog, mark))


def sleep_pass_through(catalog: str, mark: str, seconds: int) -> str:
    if catalog == "erp":
        return conformance.pass_through(catalog, f"SELECT 1 AS {mark} FROM pg_sleep({seconds})")
    raise KeyError(catalog)


def queries_of(source: str) -> list[str]:
    """The ids of the queries of a client source that are not finished (queued or running)."""
    con = trino_client.connect()
    cur = con.cursor()
    cur.execute(
        f"SELECT query_id FROM system.runtime.queries WHERE source = '{source}' AND state NOT IN ('FINISHED', 'FAILED')"
    )
    ids = [r[0] for r in cur.fetchall()]
    con.close()
    return ids


def pause(source: str) -> list[str]:
    """Pause of a data source as Trino can do it: every query of its client source is killed."""
    ids = queries_of(source)
    for query_id in ids:
        trino_client.kill(query_id, "data source paused")
    return ids
