"""Adverse controls for the offline rereading of the synthetic discovery populations."""

from datetime import date, datetime

import pytest

import discovery_audit as audit
from refdata.model import Column, Table


def test_future_maximum_can_hide_past_activity() -> None:
    cutoff = datetime(2026, 11, 25, 6)
    table = Table("erp", "ops", "terms", [Column("created", "date"), Column("changes", "timestamp")])
    table.rows = [(date(2020, 1, 1), datetime(2026, 11, 25, 6)), (None, datetime(2026, 11, 25, 6, 0, 1))]
    actual = audit.dates(table, cutoff)
    assert actual["latest"] == ["created", "2020-01-01 00:00:00"]
    assert actual["past"] == ["changes", "2026-11-25 06:00:00"]
    assert actual["mixed"] == ["changes"]
    table.rows = [(None, None)]
    assert audit.dates(table, cutoff) == {"latest": None, "past": None, "mixed": []}


def test_repeat_and_missing_use_different_denominators() -> None:
    table = Table("erp", "ops", "codes", [Column("k", "bigint"), Column("total", "int")], ["k"])
    table.rows = [(1, i) for i in range(49)] + [(None, 48), (None, None)]
    assert audit.columns(table, {"k"}) == {
        "k": {"filled": 49, "distinct": 1, "key": True, "type": "bigint", "bound": True},
        "total": {"filled": 50, "distinct": 49, "key": False, "type": "int", "bound": False},
    }
    with pytest.raises(ValueError):
        audit.columns(table, {"missing"})


def test_reference_does_not_count_null_or_multiply_duplicate_targets() -> None:
    left = Table("erp", "ops", "detail", [Column("ref", "varchar(2)")], rows=[("1",), ("01",), (None,), ("3",), ("3",)])
    right = Table("erp", "ops", "head", [Column("id", "int")], rows=[(1,), (1,), (None,)])
    assert audit.link(left, "ref", right, "id") == {
        "rows": 4,
        "matched": 1,
        "missing_targets": 2,
        "types": ["varchar(2)", "int"],
    }


def test_no_join_or_count_can_merge_tables_by_unqualified_name() -> None:
    one = Table("erp", "buy", "txt_map", [Column("code", "text")])
    other = Table("erp", "ship", "txt_map", [Column("code", "text")])
    assert set(audit.index([one, other])) == {"erp.buy.txt_map", "erp.ship.txt_map"}
    with pytest.raises(ValueError):
        audit.index([one, one])


def test_both_the_local_bytes_and_shared_decoded_digest_are_required() -> None:
    audit.verify(audit.REBUILT, audit.DECODED)
    with pytest.raises(ValueError):
        audit.verify(audit.VOLUME, audit.DECODED)
    with pytest.raises(ValueError):
        audit.verify(audit.REBUILT, audit.VOLUME)
