"""Exercise tenant isolation under contention in the opt-in planner, with no external reads."""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from ontaix_engine.analytics.business_query import Access, Filter, Selection
from ontaix_engine.analytics.query_capacity import Busy, QueryCapacity
from ontaix_engine.analytics.query_targets import XMLA, QueryPlanner, Trino
from trial.query_target_study import _mapping


def _case(i: int):
    tenant = f"tenant-{i % 320}"
    channel = "xmla" if (i // 7) % 2 else "trino"
    binding = _mapping(channel).model_copy(update=dict(tenant=tenant, connection=f"endpoint-{i % 320}"))
    scope = Filter(key="region", members=(f"ZONE{i}",))
    grant = Access(
        tenant=tenant,
        principal=f"actor-{i}",
        revision=binding.revision,
        source=binding.source,
        target=binding.target,
        connection=binding.connection,
        scope_mode="independent",
        allowed_metrics=("net",),
        allowed_dimensions=("region", "shop"),
        scope=(scope,),
        read_only=True,
        delegated=True,
    )
    return Selection(metric="net", group_by=("shop",), top=3), binding, grant


def test_template_cache_evicts_without_leaking_parameters_across_tenants():
    p = QueryPlanner((Trino(), XMLA()), QueryCapacity(16, 2))

    def worker(i):
        s, b, a = _case(i)
        events = []
        with p.admit(s, b, a, events.append) as q:
            assert q.arguments == (f"ZONE{i}", "3" if b.target == "xmla" else 3)
            assert all(value not in q.statement for value in (a.tenant, a.principal, "ZONE"))
            assert "ZONE" not in repr(q) and "ZONE" not in repr(events)
        assert [e["status"] for e in events] == ["admitted", "finished"]
        assert all(e["tenant"] == a.tenant and e["principal"] == a.principal for e in events)
        return q.context_hash

    with ThreadPoolExecutor(max_workers=8) as pool:
        # Keep each tenant unique within a batch, revisit with new restrictions.
        checked = [v for n in range(0, 1280, 320) for v in pool.map(worker, range(n, n + 320))]
    assert len(set(checked)) == 1280
    assert p.cache_info().currsize == 256
    assert p.cache_info().misses >= 320


def test_overlapping_backends_share_a_tenant_quota_and_audit_each_exit():
    p = QueryPlanner((Trino(), XMLA()), QueryCapacity(6, 2))
    waiting = Barrier(16, timeout=30)
    active = Barrier(16, timeout=30)

    def worker(i):
        s, b, a = _case(i % 4 + i // 4 * 320)
        waiting.wait()
        events = []
        try:
            with p.admit(s, b, a, events.append):
                active.wait()
        except Busy:
            active.wait()
            assert [e["status"] for e in events] == ["busy"]
            return None
        assert [e["status"] for e in events] == ["admitted", "finished"]
        return a.tenant

    with ThreadPoolExecutor(max_workers=16) as pool:
        admitted = Counter(pool.map(worker, range(16)))
    assert admitted.pop(None) == 10
    assert max(admitted.values()) <= 2
    assert admitted.total() == 6
    s, b, a = _case(7)
    with pytest.raises(ValueError), p.admit(s, b, a.model_copy(update={"revision": "old"}), lambda _: None):
        pytest.fail()
    with p.admit(s, b, a, lambda _: None):
        pass
