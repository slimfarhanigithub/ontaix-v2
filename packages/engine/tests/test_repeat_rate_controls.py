"""Exercise the six frozen rate proposals on denominators unseen in the original run."""

import pytest
import sqlglot
from sqlglot import exp

from trial import check_delivery_rates as rates
from trial import native_repeat, truth
from trial.delivery_data import cases, reference
from trial.score_drafting import checked_sql


@pytest.mark.parametrize("arm", native_repeat.ARMS)
@pytest.mark.parametrize(("key", "plant"), [("Q04", None), ("Q05", "P300")])
def test_matching_the_recorded_percentage_can_hide_a_wrong_denominator(
    arm: str, key: str, plant: str | None
) -> None:
    bundle = native_repeat.load()
    rows = (
        bundle["drafting"]["rows"]
        if arm == "native"
        else [r for r in bundle["frameworks"] if r["arm"] == arm]
    )
    (row,) = [r for r in rows if r["id"] == key]
    assert row["correct"] and row["plan_validated"] and not row["executed_by_engine"]
    sql, check, _ = checked_sql(row["sql"], truth.release_catalog(bundle["reference"]))
    assert check.ok and sql == row["sql"]
    query = sqlglot.parse_one(sql, read="trino")
    assert isinstance(query, exp.Select) and not query.find(exp.CTE, exp.UDTF, exp.Subquery)
    sources = list(query.find_all(exp.Table))
    assert {"inbound_delivery", "po_header"} <= {t.name for t in sources}
    for table in sources:
        assert table.catalog == "erp" and rates._TABLES[table.name] == table.db
        table.set("catalog", None)
        table.set("db", None)

    # Execute only against the existing generated VALUES in a query-only SQLite database.
    local = query.sql(dialect="trino")
    diagnostic = rates.candidates(key)["diagnostic"]
    observations = {}
    for sample in cases():
        target = reference(sample, plant).percent
        expected = None if target is None else str(target)
        assert rates._percent(rates.sqlite_read(sample, diagnostic)) == expected
        observed = rates._percent(rates.sqlite_read(sample, local))
        observations[sample.name] = (expected, observed)
    assert len(observations) == 7
    assert {name for name, (expected, observed) in observations.items() if expected == observed} == {
        "control",
        "boundaries",
    }
    assert observations["missing"] == ("50.0", "33.3")
    assert observations["all_missing"] == (None, "0.0")
