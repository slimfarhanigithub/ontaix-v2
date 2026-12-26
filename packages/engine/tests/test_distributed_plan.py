"""An accepted syntax check alone cannot establish Trino subquery support."""

from __future__ import annotations

import pytest

from ontaix_engine.engine import EngineUnavailableError
from trial.trino_source import TrinoMetadataSource

SQL = "SELECT count(*) FROM orders o WHERE EXISTS (SELECT 1 FROM items i WHERE o.id = i.order_id)"
FIRST = "EXPLAIN (TYPE VALIDATE) " + SQL
SECOND = "EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON) " + SQL
PLAN = '{"0":{"id":"3","name":"Output","outputs":[{"type":"bigint","name":"count"}],"children":[]}}'


class Probe(TrinoMetadataSource):
    def __init__(self, response: object) -> None:
        super().__init__()
        self.calls: list[str] = []
        self.response = response

    def query(self, sql: str) -> list[tuple]:
        self.calls.append(sql)
        if sql.startswith("EXPLAIN (TYPE VALIDATE)"):
            return [(True,)]
        if isinstance(self.response, Exception):
            raise self.response
        assert isinstance(self.response, list)
        return self.response


def test_plan_subqueries_before_returning_a_draft() -> None:
    source = Probe([(PLAN,)])
    assert source.plan(SQL) is None
    assert source.calls == [FIRST, SECOND]


def test_flat_select_does_not_pay_for_an_extra_plan() -> None:
    source = Probe(AssertionError())
    query = "SELECT 'SELECT' FROM orders"
    assert source.plan(query) is None
    assert source.calls == ["EXPLAIN (TYPE VALIDATE) " + query]


@pytest.mark.parametrize(
    "reply",
    [
        [],
        [(True,)],
        [(PLAN,), (PLAN,)],
        [(PLAN, "other")],
        [("{}",)],
        [("not JSON",)],
        [('{"0":{},"0":' + PLAN[5:-1] + "}",)],
        [('{"0":{"name":"Output"}}',)],
        [(PLAN.replace('{"type":"bigint","name":"count"}', "null"),)],
        [(PLAN.replace('{"type":"bigint","name":"count"}', "{}"),)],
        [(PLAN.replace('"bigint"', "null"),)],
        [(PLAN.replace('"count"', '"  "'),)],
        [(PLAN.replace('"3"', '"٣"'),)],
        [(PLAN.replace('"children":[]', '"children":[false]'),)],
        [(PLAN.replace('"children":[]', '"children":[{}]'),)],
        [(PLAN[:-1] + ',"error":"bad"}',)],
        [(PLAN[:-1] + ',"1":null}',)],
        TimeoutError("sensitive"),
    ],
)
def test_unavailable_distributed_plan_cannot_be_a_retry_or_a_read(reply: object) -> None:
    source = Probe(reply)
    with pytest.raises(EngineUnavailableError) as fault:
        source.plan(SQL)
    assert "sensitive" not in str(fault.value)
    assert source.calls == [FIRST, SECOND]


@pytest.mark.parametrize(
    "message",
    [
        "line 1:110: Given correlated subquery is not supported",
        "Private diagnostic",
    ],
)
def test_only_the_known_unsupported_correlation_is_correctable(message: str) -> None:
    driver = pytest.importorskip("trino.exceptions")
    source = Probe(
        driver.TrinoUserError({"errorType": "USER_ERROR", "errorName": "NOT_SUPPORTED", "message": message})
    )
    if message.startswith("line"):
        assert source.plan(SQL) == "The planner rejected the SQL statement."
    else:
        with pytest.raises(EngineUnavailableError):
            source.plan(SQL)
    assert source.calls == [FIRST, SECOND]
