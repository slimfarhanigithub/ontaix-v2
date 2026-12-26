"""An explicit choice is required for every operation in a proposed selection."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from ontaix_engine.analytics.business_query import Access, Filter, Period, Selection
from ontaix_engine.analytics.explicit_query import Wording, confirm, resolve
from ontaix_engine.analytics.query_capacity import QueryCapacity
from ontaix_engine.analytics.query_targets import XMLA, QueryPlanner, Trino, Unsupported
from trial.query_target_study import _mapping


def vocabulary(**changes):
    return Wording(
        **{
            **dict(
                tenant="synthetic",
                source="sales",
                revision="r1",
                metrics=(("net", "total net sales in cents"), ("units", "count of nonblank unit entries")),
                dimensions=(("shop", "shop"), ("region", "region"), ("day", "day")),
                members=(("shop", ("A", "B", "C")), ("region", ("EAST", "WEST"))),
            ),
            **changes,
        }
    )


def inputs(target="trino"):
    b = _mapping(target)
    a = Access(
        tenant=b.tenant,
        source=b.source,
        principal="viewer",
        revision=b.revision,
        target=b.target,
        connection=b.connection,
        scope_mode="independent",
        allowed_metrics=("net", "units"),
        allowed_dimensions=("region", "shop", "day"),
        scope=(Filter(key="region", members=("EAST", "WEST")),),
        read_only=True,
        delegated=True,
    )
    return b, a, vocabulary()


BASE = "Total net sales in cents by region and shop"
FULL = BASE + " where shop is A or C and region is EAST from 2024-02-29 to 2024-03-01 top 3"


def test_whole_request_and_service_integration():
    p = QueryPlanner((Trino(), XMLA()), QueryCapacity(2, 1))
    value = Selection(
        metric="net",
        group_by=("region", "shop"),
        filters=(Filter(key="shop", members=("A", "C")), Filter(key="region", members=("EAST",))),
        period=Period(key="day", start="2024-02-29", end="2024-03-01"),
        top=3,
    )
    for target in ("trino", "xmla"):
        b, a, v = inputs(target)
        assert resolve(" Show " + FULL + "? ", b, a, v) == value
        assert confirm(FULL, value, b, a, v) == value
        assert p.explicit(FULL, b, a, v) == value
        assert p.explicit(FULL, b, a, v, proposal=value) == value
        assert p.compile(value, b, a).target == target
        with pytest.raises(ValueError):
            p.explicit(BASE, b, a, v, proposal=value)
    b, a, v = inputs("xmla")
    with pytest.raises(Unsupported):
        p.explicit(FULL, b, a.model_copy(update={"delegated": False}), v)


def test_wrong_dimensions_invented_dates_and_missing_conditions_are_rejected():
    b, a, v = inputs()
    s = resolve(FULL, b, a, v)
    for changed in (
        dict(period=None),
        dict(top=None),
        dict(top=10),
        dict(filters=()),
        dict(metric="units"),
        dict(group_by=("shop", "region")),
        dict(group_by=("region",)),
    ):
        with pytest.raises(ValueError):
            confirm(FULL, s.model_copy(update=changed), b, a, v)
    ordered = (Filter(key="region", members=("EAST",)), Filter(key="shop", members=("C", "A")))
    assert confirm(FULL, s.model_copy(update=dict(filters=ordered)), b, a, v) == s
    with pytest.raises(ValueError):
        confirm(BASE, s, b, a, v)
    with pytest.raises(ValueError):
        confirm(BASE + " by product category", s, b, a, v)


@pytest.mark.parametrize(
    "q",
    [
        BASE + " and product",
        BASE + " where region is NORTH",
        BASE + " where shop is D",
        BASE + " where shop is a",
        BASE + " where shop is A or A",
        BASE + " where shop is A and shop is B",
        BASE + " by shop",
        BASE + " from last week",
        BASE + " from 2024-02-30 to 2024-03-01",
        BASE + " top 0",
        BASE + " top 501",
        BASE + " top 5 and not 5",
        BASE + " except refunds",
        BASE + "; SELECT 1",
        BASE + " total",
        "total net sales in cents top 3",
        "total net sales in cents by region and region",
        "total net sales in cents where day is A",
        "average net sales in cents",
        "",
        BASE + "\u200b",
    ],
)
def test_unrecognized_or_conflicting_parts_need_clarification(q):
    with pytest.raises(ValueError):
        resolve(q, *inputs())


def test_approval_scope_is_mandatory_even_for_matching_words():
    b, a, v = inputs()
    for change in (
        dict(allowed_dimensions=("region",)),
        dict(allowed_metrics=("units",)),
        dict(scope=(Filter(key="region", members=("WEST",)),)),
    ):
        with pytest.raises(ValueError):
            resolve(FULL, b, a.model_copy(update=change), v)
    with pytest.raises(ValueError):
        resolve(BASE, b, a, v.model_copy(update=dict(revision="changed")))
    with pytest.raises(ValueError):
        vocabulary(metrics=(("net", "Net"), ("units", "net")))
    with pytest.raises(ValueError):
        vocabulary(dimensions=(("shop", "shop and region"),))


def test_many_concurrent_lookups_are_deterministic():
    b, a, v = inputs()
    with ThreadPoolExecutor(max_workers=8) as pool:
        result = list(pool.map(lambda _: resolve(FULL, b, a, v), range(300)))
    assert all(r == result[0] for r in result)


def test_a_failed_proposal_cannot_be_promoted_to_a_success():
    planner = QueryPlanner((Trino(),), QueryCapacity(2, 1))
    with pytest.raises(ValueError):
        planner.explicit(BASE, *inputs(), proposal=None)
    assert planner.explicit(BASE, *inputs()).metric == "net"


@pytest.mark.parametrize(
    "suffix", ["", " top 0", " or EAST from yesterday", " and shop is B top 0", " or EAST or EAST"]
)
def test_identical_clarification_for_hidden_and_unknown_codes(suffix):
    b, a, v = inputs()
    a = a.model_copy(update={"scope": (Filter(key="region", members=("EAST",)),)})
    messages = []
    for code in ("WEST", "OTHER"):
        with pytest.raises(ValueError) as err:
            resolve(BASE + " where region is " + code + suffix, b, a, v)
        messages.append(str(err.value))
    assert messages[0] == messages[1] == "Unavailable member"


@pytest.mark.parametrize("target", ["trino", "xmla"])
def test_confirmation_text_roundtrips_and_excludes_all_policy_fields(target):
    from ontaix_engine.analytics.explicit_query import phrase

    args = inputs(target)
    for q in (BASE, FULL, "Count of nonblank unit entries", "Total net sales in cents where shop is B"):
        actual = resolve(q, *args)
        rendered = phrase(actual, *args)
        assert resolve(rendered, *args) == actual
        assert confirm(rendered, actual, *args) == actual
        assert all(t not in rendered for t in ("EAST or WEST", "memory", "__value", "viewer", "synthetic"))
    assert "top 3" in phrase(resolve(FULL, *args), *args)


def test_confirmation_does_not_name_unavailable_filters_or_metrics():
    from ontaix_engine.analytics.explicit_query import phrase

    b, a, v = inputs()
    s = resolve(FULL, b, a, v)
    for change in (
        dict(allowed_metrics=("units",)),
        dict(allowed_dimensions=("region", "day")),
        dict(scope=(Filter(key="region", members=("WEST",)),)),
    ):
        with pytest.raises(ValueError):
            phrase(s, b, a.model_copy(update=change), v)
    with pytest.raises(ValueError):
        phrase(s, b, a, v.model_copy(update=dict(revision="old")))
    with pytest.raises(ValueError):
        phrase(s.model_copy(update={"filters": (Filter(key="shop", members=("X",)),)}), b, a, v)


def test_confirmation_is_isolated_across_tenants_and_release_changes():
    from ontaix_engine.analytics.explicit_query import phrase

    planner = QueryPlanner((Trino(), XMLA()), QueryCapacity(8, 2))

    def worker(i):
        tenant, release = i % 320, i // 320
        target = "xmla" if (tenant + release) % 2 else "trino"
        binding, grant, wording = inputs(target)
        scope = {"tenant": f"team{tenant}", "revision": f"r{release}"}
        zone = f"ZONE{i}"
        b = binding.model_copy(update=scope)
        a = grant.model_copy(update={**scope, "scope": (Filter(key="region", members=(zone,)),)})
        name = f"daily sales {i}"
        w = wording.model_copy(
            update={**scope, "metrics": (("net", name),), "members": (("region", (zone,)),)}
        )
        q = name + " by shop"
        actual = planner.explicit(q, b, a, w)
        assert phrase(actual, b, a, w) == q
        for change in ({"tenant": f"team{(tenant + 1) % 320}"}, {"revision": f"r{release + 1}"}):
            with pytest.raises(ValueError):
                phrase(actual, b, a, w.model_copy(update=change))
        with pytest.raises(ValueError):
            planner.explicit(q + f" where region is ZONE{i + 1}", b, a, w)
        events = []
        with planner.admit(actual, b, a, events.append) as plan:
            assert plan.arguments == (zone,)
            assert zone not in plan.statement
        assert [e["status"] for e in events] == ["admitted", "finished"]
        return plan.context_hash

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = [v for start in range(0, 960, 320) for v in pool.map(worker, range(start, start + 320))]
    assert len(set(results)) == 960
    assert planner.cache_info().currsize == 256
