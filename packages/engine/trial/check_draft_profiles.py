"""Check bounded examples against independent counts on generated local Trino relations."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date, timedelta

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from trial.draft_profiles import TrinoDraftSource
from trial.trino_source import _qualified, validate_plan

TABLE = CatalogTable(
    ref=TableRef(source="fin", schema_name="generated", table="loads"),
    columns=tuple(
        CatalogColumn(name=name, type=kind)
        for name, kind in (
            ("val", "bigint"),
            ("n", "integer"),
            ("dock's bay", "varchar"),
            ("active", "boolean"),
            ("packed", "date"),
            ("price", "decimal(10,2)"),
            ("notes", "varchar"),
            ("lot", "bigint"),
        )
    ),
)
SIZES = (0, 1, 12, 13, 14, 63, 64, 65, 4096, 4107, 4108, 1_000_000)


def _relation(size: int) -> str:
    if size not in SIZES:
        raise ValueError("unexpected generated population")
    return f"""
        SELECT BIGINT '9007199254740993' + i % 13 AS val,
               IF(i < 4096, -1, i - 4096) AS n,
               IF(i % 29 = 0, NULL, lpad(CAST(i % 12 AS varchar), 3, '0')) AS "dock's bay",
               i % 5 = 0 AS active,
               date_add('day', i % 12, DATE '2026-01-01') AS packed,
               CAST((i % 3) * DECIMAL '1.20' AS decimal(10,2)) AS price,
               CAST(NULL AS varchar) AS notes,
               CAST(i AS bigint) AS lot
        FROM (
            SELECT x * 1000 + y AS i
            FROM UNNEST(sequence(0, {max(0, (size - 1) // 1000)})) AS a(x)
            CROSS JOIN UNNEST(sequence(0, 999)) AS b(y)
        ) data WHERE i < {size}"""


def expected(size: int) -> TableProfile | None:
    """Count formatted labels in Python. Stop counting a field after its thirteenth label."""
    days = [str(date(2026, 1, 1) + timedelta(days=i)) for i in range(12)]
    bays = [str(i).zfill(3) for i in range(12)]
    amounts = ("0.00", "1.20", "2.40")
    counts: list[Counter[str]] = [Counter() for _ in TABLE.columns]
    for i in range(size):
        labels = (
            str(9007199254740993 + i % 13),
            "-1" if i < 4096 else str(i - 4096),
            bays[i % 12] if i % 29 else None,
            "false" if i % 5 else "true",
            days[i % 12],
            amounts[i % 3],
            None,
            str(i),
        )
        for group, label in zip(counts, labels, strict=True):
            if label is not None and len(group) <= 12:
                group[label] += 1
    fields = tuple(
        ColumnProfile(
            column=c,
            filled=sum(group.values()),
            distinct=len(group),
            values=tuple(sorted(group, key=lambda value: (-group[value], value))),
        )
        for c, group in zip(TABLE.columns, counts, strict=True)
        if 0 < len(group) <= 12
    )
    return TableProfile(table=TABLE.ref, rows=size, columns=fields) if fields else None


class Generated(TrinoDraftSource):
    def __init__(self, port: int, size: int) -> None:
        super().__init__("127.0.0.1", port, "t001_check")
        self.size = size
        self.returned: int | None = None
        self.sampled = False

    def query(self, sql: str) -> list[tuple]:
        table = _qualified(TABLE.ref)
        sample = not self.sampled
        if self.returned is not None or not 1 <= sql.count(table) <= len(TABLE.columns):
            raise ValueError("unexpected group query")
        if sample and (sql.count(table) != 1 or "LIMIT 64" not in sql):
            raise ValueError("expected the bounded count first")
        statement = sql.replace(table, f"({_relation(self.size)})")
        if validate_plan(super().query, statement) is not None:
            raise ValueError("The profile statement did not validate.")
        rows = super().query(statement)
        if sample:
            if len(rows) != 1 or rows[0][0] != min(64, self.size):
                raise ValueError("unexpected sample size")
            self.sampled = True
            if not self.size:
                self.returned = 0
        else:
            self.returned = len(rows)
        return rows


def run(port: int) -> dict[int, int]:
    results = {}
    for size in SIZES:
        source = Generated(port, size)
        reference = expected(size)
        observed = source.draft_profile(TABLE)
        labels = sum(len(field.values) for field in reference.columns) if reference else 0
        if observed != reference or source.returned != labels:
            raise ValueError(f"{size} rows: profile or returned group size disagrees with direct counts")
        results[size] = labels
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18081)
    print(json.dumps(run(parser.parse_args().port), indent=2))
