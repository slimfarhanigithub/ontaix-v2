"""Recheck the recorded October delivery rates on generated data without a model.

The default uses SQLite. With --port, point only at a disposable local trial Trino.
The inputs are VALUES clauses, so no reference database or table setup is needed.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import sqlglot
from sqlglot import exp

from trial import common
from trial.delivery_data import Dataset, cases, reference

_PLANTS = {"Q04": None, "Q05": "P300"}
_TABLES = {"inbound_delivery": "logistics", "po_header": "purchasing", "plant": "masterdata"}
type Read = Callable[[Dataset, str], list[tuple]]


def _recorded(engine: str, question: str) -> tuple[str, str, str]:
    path = common.RESULTS / f"drafting-{engine}.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    (row,) = [r for r in doc["rows"] if r["id"] == question]
    expected = "native" if engine == "native" else "nvidia-auto-ontology"
    origin = "metrics.M01 2026-10" + (f" {_PLANTS[question]}" if _PLANTS[question] else "")
    if (
        doc["run"] != path.stem
        or doc["engine"] != expected
        or row["kind"] != "rate"
        or row["origin"] != origin
        or not row["question"]
        or not doc["truth_data_sha256"]
    ):
        raise ValueError("unexpected trial evidence")
    (query,) = sqlglot.parse(row["sql"], read="trino")
    if not isinstance(query, exp.Select) or query.find(exp.CTE, exp.Subquery, exp.UDTF):
        raise ValueError("expected a single delivery aggregate")
    sources = list(query.find_all(exp.Table))
    if not {"inbound_delivery", "po_header"}.issubset({t.name for t in sources}):
        raise ValueError("both orders and deliveries must be present")
    for table in sources:
        if table.catalog not in ("", "erp") or _TABLES.get(table.name) != table.db:
            raise ValueError("outside the three generated relations")
        table.set("catalog", None)
        table.set("db", None)
    return query.sql(dialect="trino"), row["question"], doc["truth_data_sha256"]


def candidates(question: str) -> dict[str, str]:
    """Freeze both proposals and the separate exclusion check before scoring."""
    if question not in _PLANTS:
        raise ValueError("expected Q04 or Q05")
    native, text, digest = _recorded("native", question)
    vendor, vendor_text, vendor_digest = _recorded("nvidia", question)
    if (text, digest) != (vendor_text, vendor_digest):
        raise ValueError("the two proposals must use the same question and reference data")
    # This is an independent diagnostic written for the stated M01 exclusion.
    diagnostic = (
        "SELECT 100.0 * count_if(d.received_date <= o.promised_date) "
        "/ nullif(count(o.promised_date), 0) "
        "FROM inbound_delivery d JOIN po_header o ON d.po_id = o.po_id "
        "WHERE d.received_date >= DATE '2026-10-01' AND d.received_date < DATE '2026-11-01'"
    )
    if _PLANTS[question] is not None:
        diagnostic += " AND d.plant_id = 'P300'"
    return {"native": native, "nvidia": vendor, "diagnostic": diagnostic}


def _inputs(data: Dataset, *, trino: bool) -> str:
    def day(value: date | None) -> str:
        if value is None:
            return "CAST(NULL AS DATE)" if trino else "NULL"
        return ("DATE " if trino else "") + f"'{value.isoformat()}'"

    def plant(name: str) -> str:
        return "'" + name.replace("'", "''") + "'"

    orders = ", ".join(f"({key}, {day(d)})" for key, d in data.orders.items())
    arrivals = ", ".join(
        f"({r.delivery_id}, {r.po_id}, {plant(r.plant)}, {day(r.received)})" for r in data.deliveries
    )
    plants = ", ".join(f"({plant(name)})" for name in sorted({r.plant for r in data.deliveries}))
    return (
        f"WITH po_header(po_id, promised_date) AS (VALUES {orders}), "
        f"inbound_delivery(delivery_id, po_id, plant_id, received_date) AS (VALUES {arrivals}), "
        f"plant(plant_id) AS (VALUES {plants}) "
    )


def sqlite_read(data: Dataset, sql: str) -> list[tuple]:
    statement = _inputs(data, trino=False) + sqlglot.parse_one(sql, read="trino").sql(dialect="sqlite")
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA query_only = ON")
        db.execute("EXPLAIN QUERY PLAN " + statement).fetchall()
        return db.execute(statement).fetchall()


def _percent(rows: list[tuple]) -> str | None:
    [(cell,)] = rows
    if cell is None:
        return None
    if isinstance(cell, bool) or not isinstance(cell, (int, float, Decimal)):
        raise ValueError("expected a numeric rate")
    value = Decimal(str(cell))
    if not value.is_finite() or not 0 <= value <= 100:
        raise ValueError("invalid delivery rate")
    return str(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def evaluate(read: Read, question: str) -> list[dict[str, Any]]:
    proposals = candidates(question)
    results = []
    for data in cases():
        rate = reference(data, _PLANTS[question])
        observed = {name: _percent(read(data, sql)) for name, sql in proposals.items()}
        results.append(
            {
                "case": data.name,
                "deliveries": len(data.deliveries),
                "on_time": rate.on_time,
                "eligible": rate.eligible,
                "excluded": rate.excluded,
                "expected": None if rate.percent is None else str(rate.percent),
                "observed": observed,
            }
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, help="use a local trial Trino instead of SQLite")
    port = parser.parse_args().port
    read: Read = sqlite_read
    if port is not None:
        from trial.trino_source import TrinoMetadataSource

        checker = TrinoMetadataSource("127.0.0.1", port, "t001_check")

        def trino_read(data: Dataset, sql: str) -> list[tuple]:
            statement = _inputs(data, trino=True) + sql
            if checker.plan(statement) is not None:
                raise ValueError("delivery check plan refused")
            return checker.query(statement)

        read = trino_read
    payload = {
        **common.run_info("delivery-rates"),
        "database": "trino" if port is not None else "sqlite",
        "questions": {q: evaluate(read, q) for q in _PLANTS},
    }
    print(common.write_result(f"delivery-rates-{payload['database']}", payload, partial=True))


if __name__ == "__main__":
    main()
