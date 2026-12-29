"""An explicitly requested rate may need integral rounding in either direction."""

import pytest

from ontaix_engine import create_engine
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from tests.test_native_engine import FakeModel, FakeSource
from tests.test_single_aggregate import proposal
from tests.test_trial_drafting import CATALOG


@pytest.mark.parametrize("function", ["FLOOR", "CEIL", "CEILING"])
@pytest.mark.parametrize(
    "expression",
    [
        "1000.0 * COUNT_IF(id>0) / NULLIF(COUNT(*),0)",
        "CAST(SUM(id) AS DOUBLE) / COUNT(*)",
        "COALESCE(AVG(id),0)",
        "COUNT(*) FILTER(WHERE id>0) / 3.0",
        "ABS(ROUND(AVG(id),2))",
    ],
)
def test_one_rate_reaches_planning_on_first_attempt(function: str, expression: str) -> None:
    sql = f"SELECT {function}({expression}) AS rounded_rate FROM orders"
    source = FakeSource([], {})
    model = FakeModel([proposal(sql)])
    draft = create_engine(model, source, single_aggregate=True, max_attempts=1).draft_query("Rate?", CATALOG)
    assert isinstance(draft, DraftedQuery)
    assert draft.attempts == 1 and draft.sql == sql and not draft.executed_by_engine
    assert source.planned == [sql] and len(model.prompts) == 1


@pytest.mark.parametrize("function", ["FLOOR", "CEIL", "CEILING"])
@pytest.mark.parametrize(
    "expression",
    [
        "id",
        "3.2",
        "SUM(id), 1",
        "SUM(id) OVER ()",
        "MAX(id)",
        "CAST(COUNT(*) AS VARCHAR)",
        "(SELECT SUM(id) FROM orders)",
        "id + COUNT(*)",
        "SUM(hidden)",
        "COUNT(*) > 0",
        "ARRAY[SUM(id)]",
        "COUNT(*) + (SELECT SUM(id) FROM orders)",
    ],
)
def test_rounding_does_not_authorize_an_unsupported_expression(function: str, expression: str) -> None:
    sql = f"SELECT {function}({expression}) FROM orders"
    source = FakeSource([], {})
    model = FakeModel([proposal(sql)])
    draft = create_engine(model, source, single_aggregate=True, max_attempts=1).draft_query("Rate?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert not source.planned


@pytest.mark.parametrize("suffix", [" GROUP BY id", " HAVING COUNT(*) > 1", " LIMIT 0"])
def test_outer_rounding_is_still_subject_to_the_single_result_contract(suffix: str) -> None:
    sql = "SELECT FLOOR(AVG(id)) FROM orders" + suffix
    source = FakeSource([], {})
    model = FakeModel([proposal(sql)])
    draft = create_engine(model, source, single_aggregate=True, max_attempts=1).draft_query("Rate?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not source.planned
