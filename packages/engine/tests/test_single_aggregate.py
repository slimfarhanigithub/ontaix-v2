"""An explicit aggregate trial may reject grouped output. Normal Ask remains tabular."""

import json

import pytest

from ontaix_engine import create_engine
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from tests.test_native_engine import FakeModel, FakeSource
from tests.test_trial_drafting import CATALOG
from tests.test_verified_drafting import WithoutSamples
from trial import paired_benchmark as trial

COUNT = "SELECT COUNT(*) FROM orders"
PER_GROUP = "SELECT SUM(id) FROM orders GROUP BY id"


def proposal(sql: str) -> dict:
    return {"answerable": True, "sql": sql, "missing": []}


def test_manufacturing_grouped_sum_is_rejected_before_planning_and_correctable() -> None:
    data = json.loads((trial.ROOT / "manufacturing.json").read_text(encoding="utf-8"))
    row = next(r for r in data["rows"] if r["arm"] == "final" and r["id"] == "A10")
    assert row["answers"] == [None, None, None]
    release = Catalog.model_validate(data["release"])
    sql = """SELECT SUM(m.value_cents) FROM memory.ops.machines m WHERE EXISTS (
        SELECT 1 FROM memory.ops.inspections i WHERE i.machine_ref = CAST(m.machine_id AS VARCHAR)
        GROUP BY i.machine_ref
        HAVING MIN(CASE WHEN i.result='P' THEN i.inspected_on END)
             > MIN(CASE WHEN i.result='F' THEN i.inspected_on END))"""
    source = WithoutSamples(list(release.tables), {})
    model = FakeModel([proposal(row["sql"]), proposal(sql)])
    engine = create_engine(model, source, single_aggregate=True)
    draft = engine.draft_query("One total", release)
    assert isinstance(draft, DraftedQuery) and draft.attempts == 2 and draft.sql == sql
    assert source.planned == [sql] and not draft.executed_by_engine
    assert "outer aggregate" in model.prompts[1]


def test_ordinary_ask_keeps_grouped_results_even_when_a_question_mentions_a_total() -> None:
    source = FakeSource([], {})
    result = create_engine(FakeModel([proposal(PER_GROUP)]), source).draft_query(
        "One total per order", CATALOG
    )
    assert isinstance(result, DraftedQuery)
    assert source.planned == [PER_GROUP]


@pytest.mark.parametrize(
    "sql",
    [
        COUNT,
        "SELECT COUNT(DISTINCT id) AS n FROM orders",
        "SELECT 100.0 * COUNT_IF(id>2) / NULLIF(COUNT(*),0) FROM orders",
        "SELECT COALESCE(SUM(id),0) FROM orders",
        "SELECT COUNT(*) FILTER(WHERE id>0) FROM orders",
        "SELECT CAST(AVG(id) AS DOUBLE) FROM orders",
        COUNT + " LIMIT 5",
        "SELECT SUM(n) FROM (SELECT COUNT(*) AS n FROM orders GROUP BY id) q",
        "WITH g AS (SELECT id FROM orders GROUP BY id HAVING COUNT(*)>1) SELECT COUNT(*) FROM g",
        "SELECT COUNT(*) FROM orders WHERE id > (SELECT MIN(id) FROM orders)",
        "SELECT ROUND(AVG(id),2) FROM orders",
    ],
)
def test_one_outer_total_can_still_use_multiple_inner_groups(sql: str) -> None:
    source = FakeSource([], {})
    result = create_engine(FakeModel([proposal(sql)]), source, single_aggregate=True).draft_query(
        "Total?", CATALOG
    )
    assert isinstance(result, DraftedQuery) and source.planned == [sql]


@pytest.mark.parametrize(
    "sql",
    [
        PER_GROUP,
        PER_GROUP + " LIMIT 1",
        "SELECT DISTINCT id FROM orders",
        "SELECT COUNT(*) FROM orders GROUP BY () HAVING COUNT(*)>0",
        COUNT + " UNION ALL " + COUNT,
        COUNT + " OFFSET 1",
        COUNT + " LIMIT 0",
        "SELECT id FROM orders FETCH FIRST 1 ROWS ONLY",
        "SELECT COUNT(*), SUM(id) FROM orders",
        "SELECT (SELECT SUM(id) FROM orders) FROM orders",
        "SELECT id FROM orders ORDER BY COUNT(*)",
        "SELECT COUNT(*) OVER () FROM orders",
        "SELECT COALESCE(SUM(id) OVER (),0) FROM orders",
        "SELECT MIN(id,2) FROM orders",
        "SELECT MAX(id,3) FILTER(WHERE id>0) FROM orders",
        "SELECT MAX(ARRAY[id]) FROM orders",
        "SELECT MAX(CAST(id AS VARCHAR)) FROM orders",
        "SELECT MAX('abc') FROM orders",
        "SELECT ARRAY_AGG(id) FROM orders",
        "SELECT ARRAY[SUM(id)] FROM orders",
        "SELECT COUNT(*)>0 FROM orders",
        "SELECT 'COUNT(*)' FROM orders",
        "SELECT CAST(COUNT(*) AS VARCHAR) FROM orders",
    ],
)
def test_shape_failure_is_never_a_refusal_or_a_plan(sql: str) -> None:
    source = FakeSource([], {})
    engine = create_engine(FakeModel([proposal(sql)]), source, max_attempts=1, single_aggregate=True)
    result = engine.draft_query("Total?", CATALOG)
    assert isinstance(result, DraftRefused) and result.failed and not result.missing and not source.planned


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT hidden FROM orders",
        "SELECT COUNT(*) FROM orders WHERE id IN (SELECT id FROM orders GROUP BY id)",
    ],
)
def test_catalog_errors_take_precedence_and_no_synthetic_shape_error_on_a_refusal(sql: str) -> None:
    source = FakeSource([], {})
    model = FakeModel([proposal(sql), {"answerable": False, "missing": ["Payment"]}])
    result = create_engine(model, source, single_aggregate=True).draft_query("Total?", CATALOG)
    assert isinstance(result, DraftRefused) and not result.failed and result.missing == ("Payment",)
    assert "outer aggregate" not in model.prompts[-1] and not source.planned


def test_aggregate_option_is_strictly_boolean() -> None:
    value: object = "false"
    with pytest.raises(ValueError):
        create_engine(FakeModel([]), FakeSource([], {}), single_aggregate=value)  # type: ignore[arg-type]
