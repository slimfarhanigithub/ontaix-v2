"""Recheck both ends of a proposed reference against real counts before scoring it."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from copy import deepcopy
from datetime import datetime

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.candidates import DiscoveryResult, JoinCandidate
from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import JoinProfile
from tests.test_trial_discovery import DEFECTS, TABLE
from trial.hybrid import verify
from trial.score_discovery import score_defects
from trial.trino_source import TrinoMetadataSource

DELIVERY = TableRef(source="erp", schema_name="logistics", table="delivery")
ARCHIVE = TABLE.model_copy(update={"table": "archived_orders"})
REFERENCES = ("10", "20", "20", "30", "30", "30", "40", None)
KEYS = (10, 20, 30, 40)


class LocalSource(TrinoMetadataSource):
    def __init__(self, db: sqlite3.Connection) -> None:
        super().__init__(frequent_values=False)
        self.db = db

    def query(self, sql: str) -> list[tuple]:
        tree = sqlglot.parse_one(sql, read="trino")
        for table in tree.find_all(exp.Table):
            assert table.catalog == "erp"
            table.set("catalog", None)
        statement = tree.sql(dialect="sqlite")
        self.db.execute("EXPLAIN QUERY PLAN " + statement).fetchall()
        return self.db.execute(statement).fetchall()

    def columns(self, ref: TableRef) -> dict[str, str]:
        return dict(
            self.db.execute("SELECT name, type FROM pragma_table_info(?, ?)", (ref.table, ref.schema_name))
        )

    def join_profile(
        self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
    ) -> JoinProfile:
        check = super().join_profile(from_table, from_column, to_table, to_column)
        # With no matching rows SQLite's typeof sees NULL. Trino retains the declared type.
        if check.to_type == "null":
            return check.model_copy(update={"to_type": self.columns(to_table)[to_column]})
        return check


@pytest.mark.parametrize(
    ("target", "column", "keys"),
    [
        pytest.param(TABLE, "order_id", KEYS, id="full"),
        pytest.param(ARCHIVE, "order_id", KEYS, id="other-table"),
        pytest.param(TABLE, "legacy_id", KEYS, id="other-column"),
        pytest.param(TABLE, "order_id", (10, 20, 20, 99), id="partial-with-duplicate"),
        pytest.param(TABLE, "order_id", (50, 60), id="disjoint"),
        pytest.param(TABLE, "order_id", (*KEYS, 20, 30), id="duplicate-targets"),
    ],
)
def test_mismatch_requires_the_planted_target_and_matching_rows(
    target: TableRef, column: str, keys: tuple[int, ...]
) -> None:
    join = JoinCandidate(
        from_table=DELIVERY,
        from_column="order_ref",
        to_table=target,
        to_column=column,
        confirmed_by_data=False,
    )
    proposal = DiscoveryResult(engine="trial", joins=(join,))
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            """
            ATTACH ':memory:' AS logistics;
            ATTACH ':memory:' AS purchasing;
            CREATE TABLE logistics.delivery(order_ref TEXT);
            CREATE TABLE purchasing.orders(order_id INTEGER, legacy_id INTEGER);
            CREATE TABLE purchasing.archived_orders(order_id INTEGER);
            """
        )
        db.executemany("INSERT INTO logistics.delivery VALUES (?)", [(ref,) for ref in REFERENCES])
        db.executemany("INSERT INTO purchasing.orders VALUES (?, ?)", [(key, key) for key in keys])
        db.executemany("INSERT INTO purchasing.archived_orders VALUES (?)", [(key,) for key in KEYS])
        source = LocalSource(db)
        tables = {
            ref: CatalogTable(
                ref=ref,
                columns=tuple(CatalogColumn(name=k, type=v) for k, v in source.columns(ref).items()),
            )
            for ref in (DELIVERY, TABLE, ARCHIVE)
        }
        profiles = {ref: source.profile(table) for ref, table in tables.items()}
        checked = verify(proposal, source, tables, profiles, datetime(2026, 12, 1))

    filled = [ref for ref in REFERENCES if ref is not None]
    present = {str(key) for key in keys}
    matched = sum(ref in present for ref in filled)
    truth = deepcopy(DEFECTS)
    truth["defects"]["mismatched_join_types"]["matching_after_cast"] = len(filled)
    rows = score_defects(checked, truth)
    (score,) = [row for row in rows if row["defect"] == "mismatched_join_types"]
    correct = target == TABLE and column == "order_id" and matched == len(filled)
    assert score["reported_with_exact_count"] is correct
    assert bool(checked.joins) == bool(matched)

    counts = {"mismatched_join_types": len(filled)} if matched else {}
    if matched < len(filled):
        counts["orphans"] = len(filled) - matched
    assert {d.kind: d.count for d in checked.defects} == counts
    for finding in checked.defects:
        assert finding.target is not None
        assert finding.target.missing_targets == len(set(filled) - present)
        assert (finding.target.table, finding.target.column, finding.target.matched) == (
            target,
            column,
            matched,
        )
