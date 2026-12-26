"""Offline differential tests for the five scalar transports and release isolation."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial import candidate_adapter, integer_policy
from trial import integer_requests as original
from trial.framework_compare import ARMS, payload, read_peer
from trial.portable_admission import _Guard, assess, context, screen
from trial.rank_controls import controls
from trial.related_data import bind
from trial.suggestion_catalog import compact


def job(arm="native"):
    return dict(arm=arm, question="How many records are there?", skip=None)


def packet(sql, **fields):
    return compact(dict(answerable=True, sql=sql, missing=[], **fields))


def compare(d, arm, response, peer):
    current = job(arm)
    expected = candidate_adapter.assess(
        dict(current, domain=d), response, peer, derived=True, additional_peers=True
    )
    actual = assess(current, response, peer, original.binding(d))
    assert actual == expected
    return actual


@pytest.mark.parametrize("d", original.DOMAINS)
def test_context_and_screen_match_each_original_catalog(d):
    b = original.binding(d)
    r = original.release(d)
    assert context(b) == original.context(d)
    for sql in (
        f"SELECT COUNT(*) FROM {r.table}",
        f"SELECT * FROM {r.table}",
        f"SELECT COUNT(*) FROM {r.table} WHERE {r.fields[3]}='impossible'",
        f"SELECT COUNT(*) FROM {r.table} WHERE {r.fields[7]}='unreleased'",
        f"SELECT SUM(unknown_value) FROM {r.table}",
        "SELECT COUNT(*) FROM memory.ops.unknown_table",
        "SELECT 1",
        f"SELECT COUNT(*) FROM {r.table}; DELETE FROM {r.table}",
    ):
        assert screen(sql, b) == integer_policy.screen(sql, d)


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("d", original.DOMAINS)
def test_equal_decisions_include_raw_digest_and_the_rewritten_proposal(d, arm):
    r = original.release(d)
    for sql in (
        f"SELECT COUNT(*) FROM {r.table}",
        f"SELECT COALESCE(SUM({r.fields[5]}), 0) FROM {r.table}",
        f"SELECT COUNT(*) FROM {r.table} WHERE {r.fields[3]}='unreleased'",
        "SELECT COUNT(*) FROM memory.ops.unavailable",
    ):
        raw = packet(sql) if arm == "native" else "SQLQuery: " + sql
        outcome = compare(d, arm, payload(raw), None if arm == "native" else read_peer(raw))
        assert outcome.kind == ("sql" if r.table in sql and "unreleased" not in sql else "blocked")


@pytest.mark.parametrize("arm", ARMS)
def test_window_transport_and_refusals(arm):
    window = packet(None, window=controls(39)["39-03"])
    result = compare(39, arm, payload(window), None if arm == "native" else read_peer(window))
    assert result.kind == "sql"
    for reason in ("shipping fee", "fee 95", "fee; SELECT NULL"):
        raw = (
            compact(dict(answerable=False, sql=None, missing=[reason]))
            if arm == "native"
            else "REFUSE: " + reason
        )
        result = compare(39, arm, payload(raw), None if arm == "native" else read_peer(raw))
        assert result.kind == ("gap" if reason == "shipping fee" else "invalid")


@pytest.mark.parametrize("arm", ARMS)
def test_reject_incomplete_and_competing_answers(arm):
    sql = f"SELECT COUNT(*) FROM {original.release(40).table}"
    raw = packet(sql) if arm == "native" else sql
    good = payload(raw)
    for bad in (
        [],
        {},
        dict(good, choices=good["choices"] * 2),
        dict(good, choices=[dict(good["choices"][0], finish_reason="length")]),
        dict(good, answer="contradiction"),
        dict(good, failed=True),
    ):
        result = compare(40, arm, bad, None)
        assert result.kind == "incomplete" and result.sql is None
    for suffix in ("; ;", ";;", "\nSQLResult: 31", "\nREFUSE: payment", "; SELECT 1"):
        text = packet(sql + suffix) if arm == "native" else sql + suffix
        result = compare(40, arm, payload(text), None if arm == "native" else read_peer(text))
        assert result.kind in {"invalid", "blocked"} and result.attempted


def test_native_malformed_contracts_never_reach_the_guard():
    sql = f"SELECT COUNT(*) FROM {original.release(38).table}"
    for raw in (
        packet(sql, extra=True),
        packet(sql, confidence=3),
        packet(sql, confidence=True),
        packet(sql, window={"kind": "other"}),
        packet(sql)[:-1],
        packet(sql).replace('"missing":', '"missing":[],"missing":'),
        compact(dict(answerable=False, sql=sql, missing=["shipping fee"])),
        '{"answerable":false,"sql":null,"missing":["price"],"confidence":NaN}',
        '{"answerable":true,"sql":""}',
        '{"answerable":true,"sql":3,"missing":[]}',
    ):
        result = compare(38, "native", payload(raw), None)
        assert result.kind == "invalid" and result.sql is None
    assert compare(38, "native", payload(packet(sql, confidence=0.25)), None).kind == "sql"


@pytest.mark.parametrize("arm", ARMS[1:])
def test_mismatched_peer_cannot_replace_the_original_text(arm):
    sql = f"SELECT COUNT(*) FROM {original.release(38).table}"
    for peer in (None, {}, {"gap": ["shipping fee"]}, {"sql": sql + " WHERE FALSE"}):
        assert compare(38, arm, payload(sql), peer).kind == "invalid"
    window = packet(None, window=controls(38)["38-03"])
    assert compare(38, arm, payload(window), {"sql": sql}).kind == "invalid"


def fresh():
    return EventRelease(
        table="memory.ops.handovers",
        revision="release-1",
        scope="scope-1",
        item="handover",
        entity="shipment",
        fields=(
            "handover_id",
            "shipment_id",
            "handled_day",
            "progress_code",
            "box_count",
            "charge_cents",
            "instructions",
            "depot",
            "missing_note",
        ),
        states=(("Received", "Y"), ("Dispatched", "X")),
        areas=("Upland", "Lowland"),
        permitted_areas=("Upland", "Lowland"),
        flag="missing instructions",
        definition="absent",
    )


@pytest.mark.parametrize("arm", ARMS)
def test_new_catalog_revalidates_status_area_and_identifiers_without_domain_lookups(arm):
    release = fresh()
    sql = f"SELECT COUNT(*) FROM {release.table} WHERE progress_code='Y' AND depot='Upland'"
    raw = packet(sql) if arm == "native" else sql
    peer = None if arm == "native" else read_peer(raw)
    request = dict(job(arm), domain=38)
    assert screen(sql, release) is None
    assert assess(request, payload(raw), peer, release).kind == "sql"
    for other in (
        release.model_copy(update={"permitted_areas": ("Lowland",), "scope": "scope-2"}),
        release.model_copy(update={"states": (("Received", "R"),), "revision": "release-2"}),
        release.model_copy(update={"table": "memory.ops.different_events"}),
    ):
        assert screen(sql, other) is not None
        result = assess(request, payload(raw), peer, other)
        assert result.kind == "blocked" and result.attempted and result.sql is None
    assert assess(job(arm), payload(raw), peer, release).kind == "sql"


def test_only_the_supplied_parent_relationship_and_regions_are_in_scope():
    r = fresh()
    b = bind(r, "shipments", ("shipment_key", "sent_day", "budget_cents", "territory"), ("Central",), "r1")
    sql = (
        f"SELECT COUNT(*) FROM {r.table} e JOIN {b.parent_table} p ON e.shipment_id=p.shipment_key "
        "WHERE p.territory='Central'"
    )
    assert "Joins:" in context(b)
    assert assess(job(), payload(packet(sql)), None, b).kind == "sql"
    for changed in (sql.replace("Central", "East"), sql.replace("e.shipment_id", "e.handover_id")):
        assert assess(job(), payload(packet(changed)), None, b).kind == "blocked"
    assert assess(job(), payload(packet(sql)), None, r).kind == "blocked"
    # The common refusal rule recognizes logical names and qualified columns.
    for label in ("budget cents", "Shipment.budget_cents"):
        missing = compact(dict(answerable=False, sql=None, missing=[label]))
        assert assess(job(), payload(missing), None, b).kind == "invalid"
        assert assess(job(), payload(missing), None, r).kind == "gap"


def test_missing_fact_uses_the_same_visible_binding_rule_as_the_original():
    parent = original.linked(39)
    column = parent.parent_fields[2]
    for label in (column, column.replace("_", " "), parent.detail.entity + "." + column):
        gap = compact(dict(answerable=False, sql=None, missing=[label]))
        compare(39, "native", payload(gap), None)


def test_reordering_only_table_metadata_preserves_context_and_decisions():
    release = original.linked(39)
    reordered = release.catalog.model_copy(update={"tables": release.catalog.tables[::-1]})
    changed = release.model_copy(update={"catalog": reordered})
    assert changed.catalog.concepts == release.catalog.concepts
    assert changed.catalog.tables != release.catalog.tables
    assert context(changed) == context(release)
    sql = (
        f"SELECT COUNT(*) FROM {release.detail.table} e JOIN {release.parent_table} p "
        f"ON e.{release.detail.fields[1]}=p.{release.parent_fields[0]}"
    )
    assert screen(sql, changed) == screen(sql, release) is None
    for arm in ARMS:
        raw = packet(sql) if arm == "native" else sql
        peer = None if arm == "native" else read_peer(raw)
        expected = assess(job(arm), payload(raw), peer, release)
        assert expected.kind == "sql"
        assert assess(job(arm), payload(raw), peer, changed) == expected


def test_metadata_requires_every_bound_table_once_and_returns_the_requested_order():
    guard = _Guard(original.linked(39))
    a, b = guard.metadata.tables
    other = a.ref.model_copy(update={"schema_name": "another_scope"})
    assert guard.tables((b.ref, a.ref)) == [b, a]
    for refs in ((), (a.ref,), (a.ref, a.ref), (a.ref, other), (a.ref, b.ref, other), (a.ref, b.ref, a.ref)):
        with pytest.raises(ValueError):
            guard.tables(refs)


def test_ineligible_job_and_damaged_release_fail_closed():
    r = fresh()
    good = payload(packet(f"SELECT COUNT(*) FROM {r.table}"))
    for request in [job("unknown"), dict(job(), skip="hidden"), dict(job(), question="Count at Ghost depot")]:
        with pytest.raises(ValueError):
            assess(request, good, None, r)
    with pytest.raises(ValueError):
        assess(job(), good, {"sql": "SELECT 1"}, r)
    bad = r.model_copy(update={"permitted_areas": ("Ghost",)})
    with pytest.raises(ValueError):
        context(bad)
    with pytest.raises(ValueError):
        assess(job(), good, None, bad)
