"""Verify the synthetic rental facts, scoped projections and submission rules."""

from __future__ import annotations

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import CatalogColumn
from ontaix_engine.validation import validate_drafted_sql
from trial import rental_holdout, rental_release


def test_scoped_releases_have_only_the_reviewed_difference() -> None:
    base, bound = rental_release.catalogs()
    assert len(base.tables) == len(bound.tables) == len(base.concepts) == len(bound.concepts) == 1
    assert base.concepts == bound.concepts and base.relationships == bound.relationships == ()
    assert bound.properties[:8] == base.properties and bound.tables[0].columns[:8] == base.tables[0].columns
    ref = base.tables[0].ref
    assert ref == bound.tables[0].ref and ref.qualified == "memory.ops.rentals"
    assert len(base.columns_of(ref)) == 8 and len(bound.columns_of(ref)) == 14
    for cat in (base, bound):
        assert cat.columns_of(ref) == {c.name for c in cat.tables[0].columns}
    for prop in bound.properties[8:]:
        assert prop.description
        sql = f"SELECT count_if(r.{prop.column}) FROM memory.ops.rentals r"
        assert not validate_drafted_sql(sql, base).ok
        assert validate_drafted_sql(sql, bound).ok
        assert rental_release.allowed(sql, bound)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT COUNT_IF(voucher_unusable) FROM memory.ops.rentals",
        "SELECT COUNT_IF(r.ReTuRn_Hit) FROM memory.ops.rentals r",
        "SELECT COUNT(*) FROM memory.ops.rentals WHERE voucher_absent",
        "WITH v AS (SELECT * FROM memory.ops.rentals) SELECT count(*) FROM v",
        "SELECT COUNT(*) FROM memory.ops.rentals WHERE rental_id IN (SELECT id FROM memory.ops.other)",
        "SELECT COUNT(*) FROM rentals",
        "SELECT COUNT(*) FROM memory.ops.other",
        "SELECT COUNT(*) FROM memory.ops.rentals; SELECT 1",
        "SELECT COUNT(*) FROM memory.ops.rentals r CROSS JOIN memory.ops.rentals s",
        "SELECT COUNT(*) FROM memory.ops.rentals WHERE status = 'R' AND deadline_hit",
    ],
)
def test_hidden_or_other_columns_never_reach_a_base_read(sql: str) -> None:
    assert not rental_release.allowed(sql, rental_release.catalogs()[0])


def test_a_same_named_column_with_the_wrong_type_cannot_satisfy_readback() -> None:
    release = rental_release.catalogs()[1]
    good = release.tables[0]
    rental_release.check_table(good)
    for columns in (
        good.columns[:-1],
        tuple(reversed(good.columns)),
        (*good.columns[:-1], CatalogColumn(name=good.columns[-1].name, type="varchar")),
    ):
        with pytest.raises(ValueError):
            rental_release.check_table(good.model_copy(update={"columns": columns}))


@pytest.mark.parametrize(
    "seed",
    rental_holdout.SEEDS + rental_holdout.BOUNDARY_SEEDS + (38557, 39619, 40763, 41903, 42179, 43237, 44194),
)
def test_one_literal_view_and_six_boolean_facts_per_record(seed: int) -> None:
    body = rental_release.view_body(seed)
    (statement,) = sqlglot.parse(body, read="trino")
    assert isinstance(statement, exp.Select) and not list(statement.find_all(exp.Table))
    (values,) = statement.find_all(exp.Values)
    records = rental_holdout.rows(seed)
    assert len(values.expressions) == len(records)
    expected = [(*r, *rental_release.facts(r)) for r in records]
    rental_release.verify(seed, expected)
    for i in range(8, 14):
        changed = list(expected[0])
        changed[i] = not changed[i]
        with pytest.raises(ValueError):
            rental_release.verify(seed, [tuple(changed), *expected[1:]])
        changed[i] = int(not changed[i])
        with pytest.raises(ValueError):
            rental_release.verify(seed, [tuple(changed), *expected[1:]])
    with pytest.raises(ValueError):
        rental_release.verify(seed, expected[:-1])


def test_reject_unregistered_seed() -> None:
    with pytest.raises(ValueError):
        rental_release.view_body(42)
