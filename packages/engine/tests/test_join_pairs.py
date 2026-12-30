"""Check every returned row pair on synthetic inputs. Optionally run against a local trial Trino."""

from __future__ import annotations

import argparse
import sqlite3
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import closing
from random import Random

from ontaix_engine.validation import validate_drafted_sql
from tests.test_validation import CATALOG

type Keys = list[int | None]
type Pair = tuple[int | None, int | None]


def _datasets() -> Iterator[tuple[Keys, Keys]]:
    yield [], []
    yield [], [1, None, 1]
    yield [1, 2, None], []
    yield [None, None], [None, None]
    yield [4, -5, 0, None], [5, -4, 1, None]
    yield [7] * 44 + [99, None], [7, 7, None, 0]
    yield [-(2**40), 2**40, 4], [2**40, 6, -(2**40)]
    rng = Random(7491)
    pool = [None, *range(-12, 31)]
    for left, right in ((37, 71), (117, 41)):
        yield rng.choices(pool, k=left), rng.choices(pool, k=right)


def _rows(keys: Keys) -> str:
    # Preserve the schema even when the input is empty or consists entirely of NULLs.
    values = ", ".join(f"({i}, CAST({k if k is not None else 'NULL'} AS BIGINT))" for i, k in enumerate(keys))
    return "VALUES " + values if values else "SELECT 0, CAST(NULL AS BIGINT) WHERE false"


def _expected(left: Keys, right: Keys, kind: str, filtered: bool) -> Counter[Pair]:
    pairs: Counter[Pair] = Counter()
    matched_right = set()
    for i, a in enumerate(left):
        found = False
        for j, b in enumerate(right):
            if a is None or a != b or (filtered and i % 2 and j % 3):
                continue
            pairs[i, j] += 1
            matched_right.add(j)
            found = True
        if not found and kind in ("LEFT", "FULL"):
            pairs[i, None] += 1
    if kind in ("RIGHT", "FULL"):
        for j in range(len(right)):
            if j not in matched_right:
                pairs[None, j] += 1
    return pairs


def check(read: Callable[[str], list[tuple]]) -> tuple[int, int]:
    queries = rows = 0
    for kind in ("INNER", "LEFT", "RIGHT", "FULL"):
        for condition, filtered in (
            ("ON d.po_id = o.po_id", False),
            ("USING (po_id)", False),
            ("ON o.po_id = d.po_id AND (d.delivery_id % 2 = 0 OR o.vendor_id % 3 = 0)", True),
            (
                "ON (d.po_id = o.po_id AND d.delivery_id % 2 = 0) OR "
                "(o.po_id = d.po_id AND o.vendor_id % 3 = 0)",
                True,
            ),
        ):
            draft = (
                f"SELECT d.delivery_id, o.vendor_id FROM inbound_delivery d {kind} JOIN po_header o "
                + condition
            )
            result = validate_drafted_sql(draft, CATALOG)
            if not result.ok:
                raise ValueError(result.errors)
            for index, (left, right) in enumerate(_datasets()):
                inputs = (
                    f"WITH inbound_delivery(delivery_id, po_id) AS ({_rows(left)}), "
                    f"po_header(vendor_id, po_id) AS ({_rows(right)}) "
                )
                expected = _expected(left, right, kind, filtered)
                if Counter(read(inputs + draft)) != expected:
                    raise ValueError(f"Different row pairs on dataset {index} for {kind} {condition}")
                queries += 1
                rows += expected.total()
    return queries, rows


def test_each_matching_pair_and_each_unmatched_outer_row() -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA query_only = ON")
        queries, _ = check(lambda sql: db.execute(sql).fetchall())
        assert queries == 144


if __name__ == "__main__":
    from trial.trino_source import TrinoMetadataSource

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    source = TrinoMetadataSource("127.0.0.1", parser.parse_args().port, "t001_check")

    def read_planned(sql: str) -> list[tuple]:
        error = source.plan(sql)
        if error is not None:
            raise ValueError(error)
        return source.query(sql)

    count, pairs = check(read_planned)
    print(f"Matched {pairs} row pairs across {count} planned queries.")
