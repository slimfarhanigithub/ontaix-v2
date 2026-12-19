"""The NVIDIA adapter: export parsing, grounding of concepts and properties, drafts and refusals.

The engine's REST API is replaced by an ``httpx.MockTransport`` that answers with the shapes the
engine's API returns (``docs/openapi`` of the engine at the pinned commit).
"""

from __future__ import annotations

import json

import httpx
import pytest

from ontaix_engine.engine import Engine, EngineUnavailableError
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope
from ontaix_engine.nvidia.export_model import parse_export
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from tests.test_validation import CATALOG, ORDER, VENDOR

EXPORT = """
data_layer:
  databases:
  - id: db1
    dialect: trino
    schemas:
    - id: s1
      name: masterdata
      database_name: erp
      tables:
      - id: t-vendor
        name: vendor
        pk: []
        columns:
        - {id: c-vid, name: vendor_id, type: bigint, is_unique: true, is_nullable: false}
        - {id: c-vnm, name: vnd_nm, type: varchar(80), is_unique: false, is_nullable: false}
    - id: s2
      name: purchasing
      database_name: erp
      tables:
      - id: t-po
        name: po_header
        pk: []
        columns:
        - {id: c-poid, name: po_id, type: bigint, is_unique: true, is_nullable: false}
        - {id: c-povid, name: vendor_id, type: bigint, is_unique: false, is_nullable: false}
semantic_layer:
  terms:
  - id: term-v
    name: Vendor
    description: A company that supplies goods.
    represents: [t-vendor]
    columns_attributes:
    - {id: a-vid, name: Vendor ID, description: '', column_id: c-vid}
    - {id: a-vnm, name: Vendor Name, description: '', column_id: c-vnm}
  - id: term-po
    name: Purchase Order
    represents: [t-po]
    columns_attributes:
    - {id: a-poid, name: Purchase Order ID, column_id: c-poid}
  semantic_fks:
  - {column_attribute_id: a-vid, column_id: c-povid, method: value_confirmed, join_verified: true}
"""


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/api/model/export":
        return httpx.Response(200, text=EXPORT)
    if path == "/api/question-entity-coverage":
        question = json.loads(request.content)["question"]
        if question == "Supplier":
            candidates = [{"term": "Vendor", "attribute": None, "id": "term-v"}]
        elif question == "Name of Supplier":
            candidates = [{"term": "Vendor", "attribute": "Vendor Name", "id": "a-vnm"}]
        elif question.startswith("How many invoices"):
            return httpx.Response(200, json={"data": {"coverage": 0.5, "uncovered_entities": ["payment"]}})
        else:
            candidates = []
        return httpx.Response(200, json={"data": {"coverage": 1.0, "candidates": candidates}})
    if path == "/api/chat/completions":
        question = json.loads(request.content)["question"]
        if question.startswith("How many suppliers"):
            events = [
                {"type": "sql", "sql": "SELECT count(*) FROM masterdata.vendor"},
                {
                    "type": "result",
                    "answer": {
                        "response": "1284",
                        "sql_code": "SELECT count(*) FROM masterdata.vendor",
                    },
                },
            ]
        else:
            events = [{"type": "result", "answer": {"response": "I cannot answer this."}}]
        body = "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"
        return httpx.Response(200, text=body, headers={"Content-Type": "text/event-stream"})
    if path == "/api/health":
        return httpx.Response(200, json={"status": "ok"})
    return httpx.Response(404)


def _engine() -> NvidiaEngine:
    return NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(_handler))


# proves: US-141/C3
# proves: NFR-PRT-02 [part]
def test_the_nvidia_adapter_implements_the_engine_interface() -> None:
    assert isinstance(_engine(), Engine)


def test_the_export_is_read_into_tables_terms_and_foreign_keys() -> None:
    model = parse_export(EXPORT)
    assert model.tables["t-vendor"] == VENDOR
    assert [t.name for t in model.terms] == ["Vendor", "Purchase Order"]
    assert model.foreign_keys[0].join_verified is True


def test_concepts_and_properties_are_grounded_by_the_engine_and_joins_come_from_its_keys() -> None:
    engine = _engine()
    scope = DiscoveryScope(
        tables=(VENDOR, ORDER),
        concepts=(ConceptSpec(name="Supplier", properties=("Name", "Rating")),),
    )
    result = engine.candidates(scope, engine.export())
    assert [(c.concept, c.table) for c in result.concepts] == [("Supplier", VENDOR)]
    assert [(p.property, p.column) for p in result.properties] == [("Name", "vnd_nm")]
    join = result.joins[0]
    assert (join.from_table, join.from_column, join.to_table, join.to_column) == (
        ORDER,
        "vendor_id",
        VENDOR,
        "vendor_id",
    )
    assert [n.name for n in result.new_concepts] == ["Purchase Order"]


def test_a_draft_says_the_engine_ran_it_and_is_checked_against_the_release_catalog() -> None:
    draft = _engine().draft_query("How many suppliers are there?", CATALOG)
    assert isinstance(draft, DraftedQuery)
    assert draft.executed_by_engine is True
    assert draft.sql == "SELECT count(*) FROM masterdata.vendor"
    assert draft.tables == ("erp.masterdata.vendor",)


def test_an_answer_without_sql_is_a_refusal() -> None:
    draft = _engine().draft_query("How many invoices were paid late?", CATALOG)
    assert isinstance(draft, DraftRefused)
    assert draft.reason == "I cannot answer this."
    assert draft.executed_by_engine is None
    assert draft.failed is False


@pytest.mark.parametrize("event", [{"type": "error", "message": "Service unavailable"}, {"type": "result"}])
def test_an_engine_error_or_empty_result_is_not_a_business_refusal(event: dict) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=f"data: {json.dumps(event)}\n\ndata: [DONE]\n\n")

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(respond))
    draft = engine.draft_query("How many invoices were paid late?", CATALOG)
    assert isinstance(draft, DraftRefused)
    assert draft.failed is True
    assert draft.executed_by_engine is None
    assert "Service unavailable" not in draft.reason


def test_answerability_follows_the_engines_coverage() -> None:
    verdict = _engine().check_answerable("How many invoices were paid late?", CATALOG)
    assert verdict.answerable is False
    assert verdict.missing == ("payment",)
    assert verdict.coverage == 0.5


def test_health_and_snapshot_use_the_engines_api() -> None:
    engine = _engine()
    assert engine.health().available is True
    snapshot = engine.snapshot()
    assert snapshot.content == EXPORT
    assert len(snapshot.sha256) == 64


def test_a_coverage_call_the_engine_cannot_grade_stops_discovery_instead_of_reading_as_not_found() -> None:
    def failing(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/question-entity-coverage":
            return httpx.Response(
                422, json={"detail": "The question extraction call failed, so coverage was not graded."}
            )
        return _handler(request)

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(failing))
    scope = DiscoveryScope(tables=(VENDOR, ORDER), concepts=(ConceptSpec(name="Supplier"),))
    with pytest.raises(EngineUnavailableError):
        engine.candidates(scope, engine.export())


@pytest.mark.parametrize("with_preview", [True, False])
def test_only_final_answer_sql_is_returned_even_when_the_stream_ends_after_result(
    with_preview: bool,
) -> None:
    final = "SELECT count(*) FROM masterdata.vendor"
    events = []
    if with_preview:
        events.append({"type": "sql", "sql": "SELECT count(*) FROM purchasing.po_header"})
    events.append({"type": "result", "answer": {"sql_code": final}})

    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="".join(f"data: {json.dumps(event)}\n\n" for event in events))

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(respond))
    draft = engine.draft_query("How many suppliers?", CATALOG)
    assert isinstance(draft, DraftedQuery) and draft.sql == final
    assert draft.tables == ("erp.masterdata.vendor",) and draft.executed_by_engine


def test_an_empty_stream_leaves_execution_unknown() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=": ping\n\ndata: [DONE]\n\n")

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(respond))
    with pytest.raises(EngineUnavailableError):
        engine.draft_query("How many suppliers?", CATALOG)
