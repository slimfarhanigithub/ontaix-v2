"""Cross-target authorization, value binding, ranking and fail-closed routing."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from ontaix_engine.analytics.business_query import (
    Access,
    Attribute,
    Binding,
    Filter,
    Measure,
    Selection,
)
from ontaix_engine.analytics.query_capacity import Busy, QueryCapacity
from ontaix_engine.analytics.query_targets import XMLA, QueryPlanner, Trino, Unsupported


def binding(target="trino", **kw):
    dax = target == "xmla"
    data = dict(
        tenant="acme",
        revision="v1",
        source="sales",
        target=target,
        connection=target + "-catalog",
        verified_filters=True,
        delegated_scope=True,
        table="Sales Data" if dax else "warehouse.ops.sales",
        dimensions=(
            Attribute(key="region", column="Zone" if dax else "area"),
            Attribute(key="store", column="Market" if dax else "shop"),
            Attribute(key="day", column="Fiscal Day" if dax else "sold", kind="date"),
        ),
        metrics=(
            Measure(key="net", field="Net Sales" if dax else "amount", operation="sum"),
            Measure(key="units", field="Unit Count" if dax else "units", operation="count"),
        ),
    )
    return Binding(**{**data, **kw})


def access(target="trino", **kw):
    data = dict(
        tenant="acme",
        principal="slim",
        revision="v1",
        source="sales",
        connection=target + "-catalog",
        scope_mode="independent",
        target=target,
        allowed_metrics=("net", "units"),
        allowed_dimensions=("region", "store", "day"),
        scope=(Filter(key="region", members=("EAST", "WEST")),),
        delegated=True,
        read_only=True,
    )
    return Access(**{**data, **kw})


def request(**kwargs):
    return Selection(
        **{
            "metric": "net",
            "group_by": ("region",),
            "filters": (Filter(key="region", members=("EAST",)),),
            **kwargs,
        }
    )


def planner():
    return QueryPlanner((Trino(), XMLA()), QueryCapacity(16, 8))


def plan(target="trino", a=None, s=None, b=None):
    return planner().compile(s or request(), b or binding(target), a or access(target))


def test_use_same_intent_and_existing_measure():
    sql, dax = plan(), plan("xmla")
    assert sql.selection_hash == dax.selection_hash
    assert sql.statement_hash != dax.statement_hash and sql.context_hash != dax.context_hash
    assert sql.arguments == dax.arguments == ("EAST",)
    assert "SUM(" in sql.statement and '"amount"' in sql.statement
    assert "SUMMARIZECOLUMNS" in dax.statement and "'Sales Data'[Zone]" in dax.statement
    assert "[Net Sales]" in dax.statement and "SUM(" not in dax.statement
    assert "KEEPFILTERS" in dax.statement and "TREATAS" in dax.statement
    assert "@p0" in dax.statement and "?" in sql.statement
    assert all(v not in stmt for stmt in (sql.statement, dax.statement) for v in ("EAST", "WEST", "slim"))
    assert plan(a=access(principal="sara")).context_hash != sql.context_hash
    assert plan(a=access(tenant="other"), b=binding(tenant="other")).context_hash != sql.context_hash
    assert plan(s=request(filters=())).arguments == ("EAST", "WEST")


@pytest.mark.parametrize("target", ["trino", "xmla"])
def test_period_rank_and_totals(target):
    from ontaix_engine.analytics.business_query import Period

    q = plan(target, s=request(period=Period(key="day", start="2024-02-29", end="2024-03-03"), top=2))
    assert q.arguments == ("EAST", "2024-02-29", "2024-03-03", "2" if target == "xmla" else 2)
    assert "2024-" not in q.statement
    assert ("TOPN(" if target == "xmla" else "LIMIT ?") in q.statement
    assert "DESC" in q.statement and "ASC" in q.statement
    if target == "xmla":
        assert "DATE(" in q.statement and "DATEVALUE" not in q.statement
    total = plan(target, s=request(group_by=(), metric="units"))
    assert ("ROW(" if target == "xmla" else "NULLIF(COUNT(") in total.statement
    with pytest.raises(ValueError):
        plan(target, s=request(group_by=(), top=2))
    with pytest.raises(ValueError):
        plan(target, s=request(period=Period(key="region", start="2024-03-05", end="2024-03-15")))
    for start in ("2024-02-30", "20240401", "2024-03-22", "Jan 15, 2024"):
        with pytest.raises(ValueError):
            Period(key="day", start=start, end="2024-03-10")


@pytest.mark.parametrize("target", ["xmla", "trino"])
@pytest.mark.parametrize(
    "change",
    [
        dict(tenant="wrong"),
        dict(revision="v2"),
        dict(source="elsewhere"),
        dict(allowed_metrics=("units",)),
        dict(allowed_dimensions=("store",)),
        dict(read_only=False),
        dict(scope=()),
        dict(scope=(Filter(key="region", members=("NORTH",)),)),
        dict(scope=(Filter(key="unknown", members=("EAST",)),)),
    ],
)
def test_policy(target, change):
    with pytest.raises(ValueError):
        plan(target, a=access(target, **change))


def test_target_capabilities_and_least_privilege():
    with pytest.raises(Unsupported):
        plan("xmla", a=access("xmla", delegated=False))
    with pytest.raises(Unsupported):
        plan("other")
    with pytest.raises(ValueError):
        QueryPlanner((Trino(), Trino()), QueryCapacity(2, 1))
    with pytest.raises(ValueError):
        binding(metrics=(Measure(key="net", field="Bad] + 1", operation="sum"),))
    for change in (
        dict(group_by=("region", "region")),
        dict(metric="raw"),
        dict(filters=(Filter(key="day", members=("X",)),)),
        dict(top=True),
        dict(top=0),
    ):
        with pytest.raises(ValueError):
            plan(s=request(**change))
    with pytest.raises(ValueError):
        plan(a=access(allowed_dimensions=("store",)), s=request(group_by=("store",)))
    # A row policy can use a field the user cannot group or filter by.
    q = plan(a=access(allowed_dimensions=("store",)), s=request(group_by=("store",), filters=()))
    assert q.arguments == ("EAST", "WEST")


@pytest.mark.parametrize("v", ["x' OR 1=1", "a", "A]\nEVALUATE", "A B", "A;", "", None, False, 1])
def test_canonical_member_keys_only(v):
    with pytest.raises(ValueError):
        Filter(key="region", members=(v,))


def test_typed_model_prompt_hides_physical_names_and_policy():
    class LocalCapture:
        calls = 0

        def complete_json(self, system, user):
            self.calls += 1
            assert "amount" not in user and "area" not in user and "EAST" not in user and "units" not in user
            assert "net" in user and "region" in user and "SQL" in system
            return json.loads('{"metric":"net","group_by":["region"]}')

    c = LocalCapture()
    result = planner().draft("Net by region", binding(), access(allowed_metrics=("net",)), c)
    assert result == request(filters=()) and c.calls == 1

    class Extra:
        def complete_json(self, system, user):
            return dict(metric="net", sql="SELECT 0", tenant="other")

    with pytest.raises(ValueError):
        planner().draft("net", binding(), access(), Extra())


def test_cache_is_bounded_and_parameter_free():
    p = planner()
    with ThreadPoolExecutor(max_workers=4) as pool:
        out = list(
            pool.map(
                lambda i: p.compile(
                    request(filters=()),
                    binding(),
                    access(principal=f"person{i}", scope=(Filter(key="region", members=(f"ZONE{i}",)),)),
                ),
                range(130),
            )
        )
    assert len({r.context_hash for r in out}) == 130
    assert len({r.statement for r in out}) == 1
    assert [r.arguments for r in out] == [(f"ZONE{i}",) for i in range(130)]
    assert p.cache_info().hits > 90 and p.cache_info().maxsize == 256


def test_capacity_held_through_execution_and_failing_audit_cannot_read():
    events = []
    p = QueryPlanner((Trino(), XMLA()), QueryCapacity(2, 1))
    with p.admit(request(), binding(), access(), events.append) as query:
        assert query.arguments == ("EAST",)
        with pytest.raises(Busy), p.admit(request(), binding("xmla"), access("xmla"), events.append):
            pytest.fail()
    assert [e["status"] for e in events] == ["admitted", "busy", "finished"]
    assert all("EAST" not in str(e) for e in events)

    def fail_audit(event: dict) -> None:
        raise RuntimeError("Unavailable audit store")

    with pytest.raises(RuntimeError), p.admit(request(), binding(), access(), fail_audit):
        pytest.fail()
    with pytest.raises(RuntimeError), p.admit(request(), binding(), access(), events.append):
        raise RuntimeError()
    assert events[-1]["status"] == "failed"
    with pytest.raises(ValueError), p.admit(request(), binding(), access(revision="old"), events.append):
        pytest.fail()
    assert events[-1]["status"] == "denied"


def test_trino_numbers_and_xmla_text_are_bound_with_connector_types():
    sql = plan(s=request(top=4))
    dax = plan("xmla", s=request(top=4))
    assert type(sql.arguments[-1]) is int and sql.arguments[-1] == 4
    assert dax.xmla_parameters() == {"p0": "EAST", "p1": "4"}
    assert "EAST" not in repr(sql)
    with pytest.raises(Unsupported):
        sql.xmla_parameters()


def test_no_metric_mismatch_and_no_unverified_delegation():
    from ontaix_engine.analytics.query_targets import verify_equivalence

    verify_equivalence(binding(), binding("xmla"))
    wrong = Measure(key="net", field="Wrong", operation="count")
    mismatch = binding("xmla", metrics=(wrong, binding("xmla").metrics[1]))
    for b in (
        mismatch,
        binding("xmla", tenant="other"),
        binding("xmla", source="new"),
        binding("xmla", revision="different"),
        binding(),
    ):
        with pytest.raises(ValueError):
            verify_equivalence(binding(), b)
    with pytest.raises(Unsupported):
        plan("xmla", b=binding("xmla", verified_filters=False))
    with pytest.raises(Unsupported):
        plan("xmla", b=binding("xmla", delegated_scope=False))


def test_revalidate_bypassed_construction():
    with pytest.raises(ValueError):
        plan(a=access().model_copy(update={"scope": ()}))
    with pytest.raises(ValueError):
        plan(s=request().model_copy(update={"metric": "SELECT 0"}))


def test_future_target_can_refuse_ranking_before_rendering():
    from ontaix_engine.analytics.query_targets import Capabilities

    class Simple:
        key = "simple"
        capabilities = Capabilities(operations=frozenset({"sum"}), max_groups=1, periods=False, ranked=False)

        def authorize(self, binding, access):
            pass

        def bind(self, statement, values):
            return values

        def render(self, shape):
            raise AssertionError("Must not render unsupported operations")

    p = QueryPlanner((Simple(),), QueryCapacity(2, 1))
    for selection in (request(top=1), request(group_by=("region", "store")), request(metric="units")):
        with pytest.raises(Unsupported):
            p.compile(selection, binding("simple"), access("simple"))


def test_clarify_unknown_selection_or_ambiguous_intent():
    class Unsure:
        def complete_json(self, system, user):
            return {}

    with pytest.raises(ValueError):
        planner().draft("top ones", binding(), access(), Unsure())


def test_decimal_bounds_and_xmla_shape():
    from ontaix_engine.analytics.business_query import Period

    q = plan("xmla", s=request(period=Period(key="day", start="2024-01-01", end="2024-02-01"), top=2))
    assert set(q.xmla_parameters()) == {"p0", "p1", "p2", "p3"}
    assert "DATE(VALUE(LEFT(@p1, 4))" in q.statement
    assert q.statement.endswith("ORDER BY [__value] DESC, 'Sales Data'[Zone] ASC")


def test_invalid_decimal_from_provider_must_fail_closed():
    from decimal import Decimal

    class WithDecimal:
        def complete_json(self, system, user):
            return dict(metric="net", group_by=["region"], top=Decimal("1.0"))

    with pytest.raises(ValueError):
        planner().draft("top region", binding(), access(), WithDecimal())


def test_target_preflight_before_drafting():
    class Trap:
        def complete_json(self, system, user):
            raise AssertionError("Ineligible request reached model")

    for a, b in (
        (access("xmla", delegated=False), binding("xmla")),
        (access("xmla"), binding("xmla", verified_filters=False)),
        (access("other"), binding("other")),
        (access(), binding("xmla")),
        (access(), binding(connection="different")),
    ):
        with pytest.raises(ValueError):
            planner().draft("net", b, a, Trap())
    with pytest.raises(ValueError):
        access(scope_mode="correlated")


def test_late_revocation_cannot_reuse_a_cached_template():
    p = planner()
    p.compile(request(), binding("xmla"), access("xmla"))
    with pytest.raises(Unsupported):
        p.compile(request(), binding("xmla"), access("xmla", delegated=False))
    with pytest.raises(ValueError):
        p.compile(request(), binding("xmla"), access("xmla", connection="new"))


def test_parameter_protocol_belongs_to_the_target():
    from ontaix_engine.analytics.query_targets import Capabilities

    class ExtraTarget:
        key = "extra"
        capabilities = Capabilities(frozenset({"sum"}), 1, False, False)

        def authorize(self, binding, access):
            assert access.target == binding.target == "extra"

        def render(self, shape):
            assert shape.restrictions == (("area", 1),)
            return "PARAM(0)"

        def bind(self, statement, values):
            assert statement == "PARAM(0)"
            return ("bound-" + values[0],)

    p = QueryPlanner((ExtraTarget(),), QueryCapacity(2, 1))
    result = p.compile(request(), binding("extra"), access("extra"))
    assert result.arguments == ("bound-EAST",)


@pytest.mark.parametrize("target,statement", [(Trino(), "SELECT ?"), (XMLA(), 'EVALUATE ROW("echo", @p1)')])
def test_unbound_values_fail_closed(target, statement):
    with pytest.raises(Unsupported):
        target.bind(statement, ("a", "b"))
