"""The parent filter can only narrow an already authorized parent scan."""

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.event_program import compile_program
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.relation_program import compile_bound, widened


def detail(op="gt", limit=0):
    return {
        "grain": "detail",
        "steps": [["filter", [op, "budget", limit]], ["filter", ["ge", "day", "opened"]]],
        "result": ["sum", "units"],
    }


@pytest.mark.parametrize("op", ["eq", "ne", "gt", "lt", "ge", "le"])
def test_scoped_budget_and_event_date(op):
    r = binding(52)
    q = detail(op, -389)
    with pytest.raises(ValueError):
        compile_program(q, r)
    prepared = compile_bound(q, r)
    assert prepared.parameters.count(-389) == 1 and "-389" not in prepared.sql
    sql = widened(q, r)
    assert screen(sql, r) is None
    ast = sqlglot.parse_one(sql, read="trino")
    assert len(list(ast.find_all(exp.Join))) == 1
    assert len(list(ast.find_all(exp.In))) == 2
    assert [c.name for c in ast.find_all(exp.Column)].count("authorised_cents") == 1
    assert "DECIMAL(38" in sql
    assert "_opened" in sql and "_day" in sql
    assert all(c.name != "_budget" for c in ast.find_all(exp.Column))


def test_parent_filter_cannot_leak_an_amount_to_later_aggregates():
    q = detail()
    r = binding(52)
    for result in (["sum", "budget"], ["sum", ["if", ["gt", "budget", 0], "units", 0]]):
        with pytest.raises(ValueError):
            compile_bound(dict(q, result=result), r)
    with pytest.raises(ValueError):
        compile_bound(dict(q, steps=q["steps"][::-1]), r)
    with pytest.raises(ValueError):
        compile_bound(dict(q, steps=q["steps"] * 4), r)
    with pytest.raises(ValueError):
        compile_bound(dict(q, parent_top=["all", "asc", "asc", 2]), r)
    with pytest.raises(ValueError):
        compile_bound(q, binding(51))


@pytest.mark.parametrize(
    ("op", "n"), [("div", 1), ("gt", True), ("lt", 2**63), ("gt", "0"), ("gt", "units"), ("eq", None)]
)
def test_invalid_operand_or_operator(op, n):
    with pytest.raises(ValueError):
        compile_bound(detail(op, n), binding(52))


def test_existing_parent_and_event_contracts_have_identical_output():
    for plan in [dict(grain="parent", result=["sum", "budget"]), dict(grain="detail", result=["count"])]:
        assert compile_bound(plan, binding(52)) == compile_program(plan, binding(52))
