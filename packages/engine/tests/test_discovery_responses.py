"""An unusable recommendation cannot choose a table, column or join."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope
from ontaix_engine.native import prompts
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.nvidia.export_model import parse_export
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from tests.test_discovery_parents import ACTIVE, SCOPE, Suggestions, _reader
from tests.test_native_engine import FakeModel, FakeSource, _discover_supplier, _source
from tests.test_nvidia_engine import EXPORT
from tests.test_nvidia_grounding import NAME, PARENT, _engine
from tests.test_nvidia_grounding import SCOPE as VENDOR_SCOPE
from tests.test_validation import VENDOR

PRIVATE = "private service detail"
FAILURES = [
    {"failed": True},
    {"error": PRIVATE},
    {"success": False},
    {"errors": [PRIVATE]},
    {"status": "incomplete"},
    {"finish_reason": "length"},
    {"run_error": PRIVATE},
    {"incomplete_details": {"reason": PRIVATE}},
    {"refusal": PRIVATE},
]
CLEAN = {"status": "completed", "failed": False, "error": None, "success": True}
KEY_HIT = {"term": "Vendor", "id": "a-vid", "attribute": "Vendor ID"}
GOOD = {"property": "Name", "column": "vnd_nm"}


@pytest.mark.parametrize("failure", FAILURES)
@pytest.mark.parametrize("layer", ["envelope", "data"])
def test_failed_retrieval_cannot_be_recorded_as_a_success_or_a_missing_term(
    failure: dict[str, Any], layer: str
) -> None:
    calls: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content)["question"])
        data: dict[str, Any] = {"candidates": [PARENT], "coverage": 1.0, "uncovered_entities": []}
        wrapper: dict[str, Any] = {"data": data}
        (data if layer == "data" else wrapper).update(failure)
        return httpx.Response(200, json=wrapper)

    engine = NvidiaEngine(
        "http://engine.invalid", "http://ingest.invalid", transport=httpx.MockTransport(respond)
    )
    with pytest.raises(EngineUnavailableError) as error:
        engine.candidates(VENDOR_SCOPE, parse_export(EXPORT))
    assert PRIVATE not in str(error.value) and calls == ["Supplier"]


@pytest.mark.parametrize("failure", FAILURES)
def test_failed_rank_does_not_hide_the_next_supported_parent_or_field(failure: dict[str, Any]) -> None:
    other = {"term": "Purchase Order", "id": "term-po"}
    result = _engine(
        [{**other, **failure}, {**PARENT, **CLEAN}], [{**KEY_HIT, **failure}, {**NAME, **CLEAN}]
    ).candidates(VENDOR_SCOPE, parse_export(EXPORT))
    assert [c.table for c in result.concepts] == [VENDOR]
    assert [(p.table, p.column) for p in result.properties] == [(VENDOR, "vnd_nm")]
    assert PRIVATE not in result.model_dump_json()


@pytest.mark.parametrize("stage", ["concept", "property"])
def test_an_entirely_failed_ranking_is_distinct_from_an_empty_ranking(stage: str) -> None:
    model = parse_export(EXPORT)
    failed = _engine(
        [{**PARENT, "failed": True}] if stage == "concept" else [PARENT], [{**NAME, "error": PRIVATE}]
    )
    with pytest.raises(EngineUnavailableError) as error:
        failed.candidates(VENDOR_SCOPE, model)
    assert PRIVATE not in str(error.value)
    assert not _engine([] if stage == "concept" else [PARENT], []).candidates(VENDOR_SCOPE, model).properties


@pytest.mark.parametrize("failure", FAILURES)
def test_failed_native_rows_cannot_claim_a_field_or_an_alternate_parent(failure: dict[str, Any]) -> None:
    assert _discover_supplier([{**GOOD, "column": "vendor_id", **failure}, {**GOOD, **CLEAN}]) == [
        ("Name", "vnd_nm")
    ]
    model = Suggestions(({**ACTIVE, "table": SCOPE.tables[-1].qualified, **failure}, ACTIVE))
    result = NativeEngine(model, _reader()).discover(SCOPE)
    assert {p.property for p in result.properties} == {"Code", "Destination"}


@pytest.mark.parametrize("failure", FAILURES)
@pytest.mark.parametrize(
    "stage",
    [prompts.BIND_CONCEPTS, prompts.BIND_PROPERTIES, prompts.BIND_RELATIONSHIP],
    ids=["concept", "property", "relationship"],
)
def test_failed_native_batches_stop_before_dependent_probes(stage: str, failure: dict[str, Any]) -> None:
    class Lost(Suggestions):
        def complete_json(self, system: str, user: str) -> dict[str, Any]:
            answer = super().complete_json(system, user)
            if stage == system:
                answer.update(failure)
            return answer

    model = Lost((ACTIVE,))
    source = _reader()
    with pytest.raises(EngineUnavailableError) as error:
        NativeEngine(model, source).discover(SCOPE)
    assert PRIVATE not in str(error.value)
    assert model.systems[-1] == stage and not source.probes


@pytest.mark.parametrize(
    "extra",
    [
        {"concept": "Buyer"},
        {"concept": []},
        {"concept": None},
        {"table": "erp.masterdata.vendor_backup"},
        {"table": "vendor"},
        {"table": {}},
    ],
)
def test_explicit_parent_must_match_the_current_native_request(extra: dict[str, Any]) -> None:
    wrong = {**GOOD, "column": "vendor_id", **extra}
    correct = {**GOOD, "concept": "Supplier", "table": VENDOR.qualified}
    for rows in ([wrong, correct], [correct, wrong]):
        assert _discover_supplier(rows) == [("Name", "vnd_nm")]


@pytest.mark.parametrize("evidence", [{"detail": PRIVATE}, [PRIVATE], 47, False, None])
def test_free_form_nested_evidence_is_never_stringified(evidence: object) -> None:
    model = FakeModel(
        [{"bindings": [{"concept": "Supplier", "table": VENDOR.qualified, "reason": evidence}]}]
    )
    scope = DiscoveryScope(tables=(VENDOR,), concepts=(ConceptSpec(name="Supplier"),))
    result = NativeEngine(model, _source()).discover(scope)
    assert [c.evidence for c in result.concepts] == [""]
    assert PRIVATE not in result.model_dump_json()


@pytest.mark.parametrize(
    "extra",
    [
        {"relationship": "Other"},
        {"from_table": SCOPE.tables[-1].qualified},
        {"to_table": None},
        {"from_concept": "Account"},
        {"to_concept": "Shipment"},
    ],
)
def test_a_conflicting_join_reply_is_not_probed(extra: dict[str, Any]) -> None:
    class Mismatch(Suggestions):
        def complete_json(self, system: str, user: str) -> dict[str, Any]:
            answer = super().complete_json(system, user)
            if system == prompts.BIND_RELATIONSHIP:
                answer.update(extra)
            return answer

    reader = _reader(repeated=True)
    result = NativeEngine(Mismatch((ACTIVE,)), reader).discover(SCOPE)
    assert not result.joins and not reader.probes


@pytest.mark.parametrize("extra", [{"concept": "Other"}, {"table": "erp.history.vendor"}])
def test_a_conflicting_property_batch_cannot_claim_the_current_parent(extra: dict[str, Any]) -> None:
    model = FakeModel(
        [{"bindings": [{"concept": "Supplier", "table": VENDOR.qualified}]}, {"bindings": [GOOD], **extra}]
    )
    scope = DiscoveryScope(tables=(VENDOR,), concepts=(ConceptSpec(name="Supplier", properties=("Name",)),))
    assert not NativeEngine(model, _source()).discover(scope).properties


def test_a_completely_failed_concept_batch_cannot_make_every_table_look_new() -> None:
    model = FakeModel([{"bindings": [{"concept": "Supplier", "table": VENDOR.qualified, "failed": True}]}])
    scope = DiscoveryScope(tables=(VENDOR,), concepts=(ConceptSpec(name="Supplier"),))
    with pytest.raises(EngineUnavailableError):
        NativeEngine(model, _source()).discover(scope)


@pytest.mark.parametrize(
    "failed", [{"error": PRIVATE}, {"failed": True, "id": []}, {"status": "failed", "term": 7}]
)
@pytest.mark.parametrize("reverse", [True, False])
def test_failure_markers_are_checked_before_ranking_identifiers(
    failed: dict[str, Any], reverse: bool
) -> None:
    parents, fields = [failed, PARENT], [failed, NAME]
    if reverse:
        parents.reverse()
        fields.reverse()
    result = _engine(parents, fields).candidates(VENDOR_SCOPE, parse_export(EXPORT))
    assert [(p.table, p.column) for p in result.properties] == [(VENDOR, "vnd_nm")]


@pytest.mark.parametrize("stage", ["concept", "property"])
@pytest.mark.parametrize(
    "other", [None, {}, 42, {"concept": "Other", "table": None}, {"property": "Other", "column": None}]
)
def test_junk_cannot_turn_a_failed_response_into_a_success(stage: str, other: object) -> None:
    parent = {"concept": "Supplier", "table": VENDOR.qualified}
    failed = {**(parent if stage == "concept" else GOOD), "status": "failed"}
    responses = [{"bindings": [failed, other]}]
    if stage == "property":
        responses.insert(0, {"bindings": [parent]})
    with pytest.raises(EngineUnavailableError):
        NativeEngine(FakeModel(responses), _source()).discover(
            DiscoveryScope(tables=(VENDOR,), concepts=(ConceptSpec(name="Supplier", properties=("Name",)),))
        )


@pytest.mark.parametrize(
    "stage",
    [prompts.BIND_CONCEPTS, prompts.BIND_PROPERTIES, prompts.BIND_RELATIONSHIP],
    ids=["concept", "property", "relationship"],
)
def test_a_missing_response_field_cannot_signal_no_match(stage: str) -> None:
    class Lost(Suggestions):
        def complete_json(self, system: str, user: str) -> dict[str, Any]:
            return {} if system == stage else super().complete_json(system, user)

    with pytest.raises(EngineUnavailableError):
        NativeEngine(Lost((ACTIVE,)), _reader()).discover(SCOPE)


def test_an_unrelated_success_does_not_confirm_a_failed_concept() -> None:
    with pytest.raises(EngineUnavailableError):
        NativeEngine(Suggestions(({**ACTIVE, "failed": True},)), _reader()).discover(SCOPE)


@pytest.mark.parametrize(
    "other",
    [
        {"answerable": False},
        {"missing": ["Account"]},
        {"refused": PRIVATE},
        {"sql": "SELECT 1"},
        {"executed_by_engine": True},
        {"plan_validated": False},
    ],
)
def test_a_draft_cannot_double_as_a_discovery_binding(other: dict[str, Any]) -> None:
    source = _reader()
    with pytest.raises(EngineUnavailableError):
        NativeEngine(Suggestions(({**ACTIVE, **other},)), source).discover(SCOPE)
    assert not source.probes


def test_explicit_abstention_still_works_and_table_echoes_ignore_case() -> None:
    failed = {**GOOD, "status": "failed"}
    assert _discover_supplier([failed, {"property": "Name", "column": None}]) == []
    assert _discover_supplier([{**GOOD, "table": VENDOR.qualified.upper()}]) == [("Name", "vnd_nm")]

    class Echo(Suggestions):
        def complete_json(self, system: str, user: str) -> dict[str, Any]:
            response = super().complete_json(system, user)
            if system == prompts.BIND_RELATIONSHIP:
                response.update(
                    from_table=SCOPE.tables[0].qualified.upper(), to_table=SCOPE.tables[1].qualified.upper()
                )
            return response

    assert len(NativeEngine(Echo((ACTIVE,)), _reader()).discover(SCOPE).joins) == 1


@pytest.mark.parametrize("stage", ["concept", "property"])
@pytest.mark.parametrize(
    "bad", [None, {}, 42, False, [None], [{}], [{"concept": "Supplier", "property": "Name"}]]
)
def test_an_unusable_batch_cannot_claim_no_such_binding(stage: str, bad: Any) -> None:
    parent = {"concept": "Supplier", "table": VENDOR.qualified}
    replies = [{"bindings": bad}]
    if stage == "property":
        replies.insert(0, {"bindings": [parent]})
    with pytest.raises(EngineUnavailableError):
        NativeEngine(FakeModel(replies), _source()).discover(
            DiscoveryScope(tables=(VENDOR,), concepts=(ConceptSpec(name="Supplier", properties=("Name",)),))
        )


def test_a_mismatched_parent_does_not_hide_a_failed_response() -> None:
    class Lost(Suggestions):
        def complete_json(self, system: str, user: str) -> dict[str, Any]:
            answer = super().complete_json(system, user)
            if system == prompts.BIND_PROPERTIES:
                answer["concept"] = "Other"
                answer["bindings"][0]["failed"] = True
            return answer

    source = _reader()
    with pytest.raises(EngineUnavailableError):
        NativeEngine(Lost((ACTIVE,)), source).discover(SCOPE)
    assert not source.probes


def test_a_scope_without_requested_names_needs_no_model_call() -> None:
    model = FakeModel([])
    result = NativeEngine(model, _source()).discover(DiscoveryScope(tables=(VENDOR,)))
    assert not model.prompts and [item.table for item in result.new_concepts] == [VENDOR]


@pytest.mark.parametrize("malformed", [{}, {"table": "  "}, {"table": False}, {"table": []}])
def test_an_unrelated_success_cannot_replace_the_malformed_row(malformed: dict[str, Any]) -> None:
    bad = {"concept": "Account", **malformed}
    source = _reader()
    with pytest.raises(EngineUnavailableError):
        NativeEngine(Suggestions((bad,)), source).discover(SCOPE)
    assert not source.probes
    for replacement in [ACTIVE, {"concept": "Account", "table": None}]:
        for pair in [(bad, replacement), (replacement, bad)]:
            answer = NativeEngine(Suggestions(pair), _reader()).discover(SCOPE)
            assert any(c.concept == "Account" for c in answer.concepts) is (replacement == ACTIVE)


def test_an_empty_table_scope_sends_no_concept_details() -> None:
    model = FakeModel([])
    result = NativeEngine(model, _source()).discover(DiscoveryScope(tables=(), concepts=SCOPE.concepts))
    assert not model.prompts and not result.concepts and not result.new_concepts


@pytest.mark.parametrize("stage", ["discover", "candidates", "no_eligible_term"])
def test_nvidia_does_not_send_requests_for_an_empty_table_scope_or_search(stage: str) -> None:
    def unexpected(request: httpx.Request) -> httpx.Response:
        pytest.fail("No compilation, export or retrieval was needed.")

    engine = NvidiaEngine(
        "http://engine.invalid", "http://ingest.invalid", transport=httpx.MockTransport(unexpected)
    )
    tables = SCOPE.tables if stage == "no_eligible_term" else ()
    scope = DiscoveryScope(tables=tables, concepts=VENDOR_SCOPE.concepts)
    result = engine.discover(scope) if stage == "discover" else engine.candidates(scope, parse_export(EXPORT))
    assert not (result.concepts or result.properties or result.joins or result.new_concepts)


def test_native_does_not_request_metadata_for_zero_tables() -> None:
    class NoLookup(FakeSource):
        def tables(self, refs: object) -> list:
            pytest.fail("An empty discovery should not request metadata.")

    scope = DiscoveryScope(tables=(), concepts=SCOPE.concepts)
    result = NativeEngine(FakeModel([]), NoLookup([], {})).discover(scope)
    assert not result.concepts
