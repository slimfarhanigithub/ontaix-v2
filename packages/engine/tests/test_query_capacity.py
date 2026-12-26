"""Verify that overlapping query lifetimes respect both limits."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from ontaix_engine.analytics.query_capacity import Busy, QueryCapacity


@pytest.mark.parametrize(
    ("total", "per_tenant"),
    [
        (0, 1),
        (-1, 1),
        (2, 0),
        (2, -1),
        (2, 3),
        (True, 1),
        (2, True),
        (2.0, 1),
        (2, 1.0),
        ("2", 1),
        (2, None),
    ],
)
def test_strict_limits(total, per_tenant):
    with pytest.raises(ValueError):
        QueryCapacity(total, per_tenant)


@pytest.mark.parametrize("tenant", [None, 1, True, b"a", "", "  ", "\t", " acme", "acme\n"])
def test_reject_invalid_tenant_without_retaining_or_exposing_it(tenant):
    capacity = QueryCapacity(1, 1)
    with pytest.raises(ValueError) as error, capacity.admit(tenant):
        pytest.fail("Invalid tenant was admitted")
    assert "acme" not in str(error.value)
    assert not capacity._by_tenant


def test_nested_admissions_limit_only_the_full_tenant_until_total_is_full():
    capacity = QueryCapacity(total=3, per_tenant=2)
    with capacity.admit("alpha"), capacity.admit("alpha"):
        with pytest.raises(Busy) as local, capacity.admit("alpha"):
            pytest.fail("Exceeded tenant limit")
        with capacity.admit("beta"):
            with pytest.raises(Busy) as global_error, capacity.admit("gamma"):
                pytest.fail("Exceeded process limit")
        assert isinstance(local.value, RuntimeError)
        assert str(local.value) == str(global_error.value)
        assert not any(name in str(local.value) for name in ("alpha", "beta", "gamma"))
        with capacity.admit("gamma"):
            assert capacity._by_tenant == {"alpha": 2, "gamma": 1}
    assert not capacity._by_tenant


def test_failed_body_releases_exactly_its_own_slot():
    class Aborted(BaseException):
        pass

    capacity = QueryCapacity(2, 2)
    with capacity.admit("a"):
        with pytest.raises(Aborted), capacity.admit("a"):
            raise Aborted
        with capacity.admit("a"):
            with pytest.raises(Busy), capacity.admit("b"):
                pytest.fail("Outer slot released too early")
    with capacity.admit("b"), capacity.admit("b"):
        pass
    assert not capacity._by_tenant


def test_idle_tenants_do_not_accumulate():
    capacity = QueryCapacity(2, 1)
    with capacity.admit("held"):
        for i in range(500):
            with capacity.admit(str(i)):
                pass
        assert capacity._by_tenant == {"held": 1}
    assert not capacity._by_tenant


@pytest.mark.parametrize(("total", "per_tenant", "expected"), [(5, 2, 5), (9, 2, 6), (1, 1, 1)])
def test_simultaneous_callers_do_not_wait_for_slots(total, per_tenant, expected):
    capacity = QueryCapacity(total, per_tenant)
    tenants = ["a", "b", "c"] * 4
    ready = Barrier(len(tenants), timeout=10)
    decided = Barrier(len(tenants), timeout=10)

    def compete(tenant):
        ready.wait()
        try:
            with capacity.admit(tenant):
                # Keep every accepted slot until all other callers have a decision.
                decided.wait()
                return tenant
        except Busy:
            decided.wait()
            return None

    with ThreadPoolExecutor(max_workers=len(tenants)) as pool:
        counts = Counter(pool.map(compete, tenants))
    assert counts.pop(None) == len(tenants) - expected
    assert counts.total() == expected
    assert max(counts.values()) <= per_tenant
    assert not capacity._by_tenant
