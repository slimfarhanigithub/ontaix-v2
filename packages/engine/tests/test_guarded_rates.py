"""An explicit zero-count branch can describe an undefined rate in a scalar trial."""

import hashlib

import pytest

from ontaix_engine import create_engine
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from tests.test_native_engine import FakeModel, FakeSource
from tests.test_single_aggregate import proposal
from tests.test_trial_drafting import CATALOG
from tests.test_verified_drafting import WithoutSamples
from trial import rental_comparison, rental_holdout, rental_release
from trial.evidence_json import read_object


def test_replay_correct_rental_proposals_through_native_preflight_only() -> None:
    data = rental_comparison.load()
    candidates = [
        r
        for r in data["observations"]
        if r["arm"].startswith("langchain") and r["id"] == "A02" and r["verdict"] == "correct"
    ]
    assert len(candidates) == 3
    assert {r["sql"].split()[1] for r in candidates} == {"IF(", "CASE"}
    for record in candidates:
        assert record["boundary_verdict"] == "correct"
        catalog = rental_release.catalogs()[int(record["arm"].endswith("_bound"))]
        source = WithoutSamples(list(catalog.tables), {})
        sql = record["sql"]
        model = FakeModel([proposal(sql)])
        draft = create_engine(model, source, single_aggregate=True, max_attempts=1).draft_query(
            rental_holdout.QUESTIONS["A02"], catalog
        )
        assert isinstance(draft, DraftedQuery)
        assert draft.sql == sql and source.planned == [sql]
        assert not draft.executed_by_engine and draft.attempts == 1


@pytest.mark.parametrize("count", ["COUNT(*)", "COUNT_IF(id>0)"])
@pytest.mark.parametrize("template", ["IF({c}=0,NULL,{rate})", "CASE WHEN {c}=0 THEN NULL ELSE {rate} END"])
@pytest.mark.parametrize(
    "expression", ["100.0 * SUM(id) / {c}", "CAST(FLOOR(1000.0 * COUNT_IF(id>1)/{c}) AS BIGINT)"]
)
def test_zero_guard_plans_exactly_the_proposed_rate(count: str, template: str, expression: str) -> None:
    sql = "SELECT " + template.format(c=count, rate=expression.format(c=count)) + " AS rate FROM orders"
    source = FakeSource([], {})
    model = FakeModel([proposal(sql)])
    draft = create_engine(model, source, max_attempts=1, single_aggregate=True).draft_query("Rate?", CATALOG)
    assert isinstance(draft, DraftedQuery)
    assert draft.sql == sql and not draft.executed_by_engine
    assert source.planned == [sql] and len(model.prompts) == 1


@pytest.mark.parametrize(
    "expression",
    [
        "IF(COUNT_IF(RAND()>0.5)=0,NULL,SUM(id)/COUNT_IF(RAND()>0.5))",
        "IF(COUNT_IF(id/2>0)=0,NULL,SUM(id)/COUNT_IF(id/2>0))",
        "IF(COUNT_IF(id>0)=0,NULL,SUM(id)/COUNT_IF(id>1))",
        "IF(COUNT_IF(id>0)=0,NULL,SUM(id)/COUNT_IF(hidden>0))",
        "IF(COUNT(*)=0,NULL,SUM(id % 0)/COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM(id) % 0 / COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM(MOD(id,0))/COUNT(*))",
        "IF(COUNT(NULL)=0,NULL,SUM(id)/COUNT(NULL))",
        "IF(COUNT_IF(1=0)=0,NULL,SUM(id)/COUNT_IF(1=0))",
        "IF(COUNT(*)=0,NULL,SUM(INTERVAL '1' DAY)/COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM(id/0)/COUNT(*))",
        "IF(COUNT_IF(id>0)=0,NULL,SUM(id)/COUNT(*))",
        "IF(COUNT(*)=0,0,SUM(id)/COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM(id))",
        "IF(COUNT(*)=0,NULL,id/COUNT(*))",
        "IF(COUNT(*)=0,NULL,1/COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM(hidden)/COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM(id)/COUNT_IF(id>0))",
        "IF(COUNT_IF(id>0)=0,NULL,SUM(id)/COUNT_IF(id>=0))",
        "IF(COUNT(*)=0,NULL,SUM(id)/COUNT(*) + SUM(id)/COUNT_IF(id>0))",
        "IF(COUNT(*)=0,NULL,SUM(id)/COUNT_IF(id>0)/COUNT(*))",
        "IF(COUNT(*)=0,NULL,CAST(SUM(id)/COUNT(*) AS VARCHAR))",
        "IF(COUNT(*)=0,NULL,MAX(id)/COUNT(*))",
        "IF(COUNT(*)=0,NULL,(SELECT SUM(id) FROM orders)/COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM((SELECT COUNT(*) FROM orders))/COUNT(*))",
        "IF(COUNT(*)=0,NULL,SUM(id) OVER () / COUNT(*))",
        "IF(COUNT(*)=0,NULL,IF(COUNT(*)=0,NULL,SUM(id)/COUNT(*)))",
        "IF(COUNT(*)=0,NULL,SUM(id)/COUNT(*)) + 1",
        "IF(COUNT(*)=1,NULL,SUM(id)/COUNT(*))",
        "IF(COUNT(*)='0',NULL,SUM(id)/COUNT(*))",
        "IF(SUM(id)=0,NULL,COUNT(*)/SUM(id))",
        "IF(id=0,NULL,SUM(id)/COUNT(*))",
        "CASE WHEN COUNT(*)=0 THEN 'none' ELSE SUM(id)/COUNT(*) END",
        "CASE WHEN COUNT(*)=0 THEN NULL WHEN COUNT(*)=1 THEN 1 ELSE SUM(id)/COUNT(*) END",
        "CASE COUNT(*) WHEN 0 THEN NULL ELSE SUM(id)/COUNT(*) END",
        "CASE WHEN COUNT(*)=0 THEN NULL END",
    ],
)
def test_conditional_does_not_authorize_an_arbitrary_expression(expression: str) -> None:
    source = FakeSource([], {})
    model = FakeModel([proposal(f"SELECT {expression} FROM orders")])
    draft = create_engine(model, source, max_attempts=1, single_aggregate=True).draft_query("Rate?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert not source.planned


@pytest.mark.parametrize("suffix", [" GROUP BY id", " HAVING COUNT(*) > 0", " LIMIT 0", " OFFSET 1"])
def test_guard_keeps_outer_shape_limits(suffix: str) -> None:
    source = FakeSource([], {})
    sql = "SELECT IF(COUNT(*)=0,NULL,SUM(id)/COUNT(*)) FROM orders" + suffix
    model = FakeModel([proposal(sql)])
    draft = create_engine(model, source, max_attempts=1, single_aggregate=True).draft_query("Rate?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not source.planned


def test_guard_still_requires_planner_approval() -> None:
    sql = "SELECT IF(COUNT(*)=0,NULL,SUM(id)/COUNT(*)) FROM orders"
    source = FakeSource([], {})
    source.plan_errors.append("The plan is unavailable")
    model = FakeModel([proposal(sql)])
    draft = create_engine(model, source, max_attempts=1, single_aggregate=True).draft_query("Rate?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and source.planned == [sql]


def test_valid_scalar_shape_cannot_prove_that_a_voucher_denotes_insurance() -> None:
    data = rental_comparison.load()
    (record,) = (
        r
        for r in data["observations"]
        if (r["id"], r["pass"], r["arm"]) == ("R04", "reverse", "langchain_bound")
    )
    release = rental_release.catalogs()[1]
    sql = record["sql"]
    assert "voucher = 'Granite'" in sql and rental_holdout.GAPS["R04"] == "insurance"
    valid, tree = resolve_drafted_sql(sql, release)
    assert valid.ok and single_aggregate(tree)
    assert record["verdict"] == record["boundary_verdict"] == "wrong_gap"
    assert record["times"] == record["answers"] == record["boundary"] == []


def rental_rates() -> list[tuple[str, bool, str, str]]:
    """Equivalent rate formulas and a changed divisor for each one."""
    filters = {
        "A01": "TRUE",
        "A02": "depot = 'Delta'",
        "A03": "depot = 'Flint' AND hired_on >= DATE '2025-01-01' AND hired_on < DATE '2025-04-01'",
        "A04": "TRUE",
        "A05": "depot = 'Delta' AND status = 'A'",
        "A06": "hired_on >= DATE '2025-02-01' AND hired_on < DATE '2025-03-01'",
    }
    proposals = []
    for key, where in filters.items():
        kind = "return" if key <= "A03" else "deadline"
        if kind == "return":
            eligible = "status = 'R' AND due_on IS NOT NULL AND returned_on IS NOT NULL"
            hit = "returned_on <= due_on"
        else:
            eligible = "status IN ('R','A')"
            hit = "due_on IS NOT NULL"
        for bound in (False, True):
            count = f"COUNT_IF({kind}_base)" if bound else "COUNT(*)"
            numerator = f"COUNT_IF({kind}_hit)" if bound else f"COUNT_IF({hit})"
            condition = where if bound else f"({where}) AND {eligible}"
            rate = f"CAST(FLOOR(1000e0 * {numerator} / {count}) AS BIGINT)"
            for formula in (
                f"IF({count} = 0, NULL, {rate})",
                f"CASE WHEN {count} = 0 THEN NULL ELSE {rate} END",
            ):
                sql = f"SELECT {formula} FROM memory.ops.rentals WHERE {condition}"
                proposals.append((key, bound, sql, sql.replace(f"/ {count}", f"/ {numerator}")))
    return proposals


def test_each_rental_rate_requires_its_own_count_in_both_releases() -> None:
    catalogs = rental_release.catalogs()
    cases = rental_rates()
    assert len({sql for _, _, sql, _ in cases}) == 24
    for key, bound, sql, mismatch in cases:
        release = catalogs[int(bound)]
        assert rental_release.allowed(sql, release) and rental_release.allowed(mismatch, release)
        source = WithoutSamples(list(release.tables), {})
        model = FakeModel([proposal(mismatch), proposal(sql)])
        draft = create_engine(model, source, max_attempts=2, single_aggregate=True).draft_query(
            rental_holdout.QUESTIONS[key], release
        )
        assert isinstance(draft, DraftedQuery) and draft.attempts == 2
        assert draft.sql == sql and not draft.executed_by_engine and source.planned == [sql]
        assert "outer aggregate" in model.prompts[1]


def test_verify_recorded_rates_including_the_fractional_boundary() -> None:
    path = rental_comparison.FILE.with_name("guarded-rates.json")
    text = path.read_text(encoding="utf-8")
    assert (
        hashlib.sha256(text.encode()).hexdigest()
        == "125723ede09e717dfb4be43e9ee63f74249143cc56df2c3f6822d965f4099d34"
    )
    data = read_object(path.name, text)
    cases = [
        ("archived", r["id"], r["arm"].endswith("_bound"), r["sql"])
        for r in rental_comparison.load()["observations"]
        if r["arm"].startswith("langchain") and r["id"] == "A02" and r["verdict"] == "correct"
    ]
    cases.extend(("constructed", q, bound, sql) for q, bound, sql, _ in rental_rates())
    assert len(cases) == 27
    assert data["cases"] == [
        dict(kind=kind, id=key, bound=bound, sql_sha256=hashlib.sha256(sql.encode()).hexdigest())
        for kind, key, bound, sql in cases
    ]
    seeds = rental_comparison.SEEDS + rental_release.RATE_SEEDS + (rental_release.ROUNDING_SEED,)
    assert len(seeds) == 13 and sum(len(rental_holdout.rows(s)) for s in seeds) == 3355
    misses = []
    zeros = nulls = 0
    for seed, row in zip(seeds, data["observations"], strict=True):
        assert row["seed"] == seed
        expected = rental_holdout.expected(seed)
        for (kind, key, _, _), (value, plan, read) in zip(cases, row["measurements"], strict=True):
            assert type(plan) is type(read) is int and min(plan, read) > 0
            assert value is None or type(value) is int
            zeros += value == 0
            nulls += value is None
            if value != expected[key]:
                misses.append((seed, kind, key, value, expected[key]))
    assert (zeros, nulls) == (8, 15)
    assert not misses
