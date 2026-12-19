"""Ranked retrieval against a synthetic NVIDIA export. No live engine or model calls."""

import json
from collections import Counter

import httpx

from ontaix_engine.models.candidates import DiscoveryResult
from ontaix_engine.models.catalog import TableRef
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine

_DOMAINS = {"sales": "Sales order", "lab": "Lab order", "maintenance": "Repair order"}
_TABLES = {term: TableRef(source="ops", schema_name=s, table="orders") for s, term in _DOMAINS.items()}
_COLUMNS = ("opened_at", "closed_at", "due_at", "priority", "site_code", "state_code", "owner_id", "staff_id")
_ARCHIVE = "Archived order"
_COMBINED = "Combined order"
type _Hit = dict[str, str | None]


def _hit(term: str, attribute: str | None = None) -> _Hit:
    identifier = f"a-{term}-{attribute}" if attribute else f"t-{term}"
    return {"term": term, "attribute": attribute, "id": identifier}


def _export() -> str:
    schemas = []
    terms = []
    for schema, name in {**_DOMAINS, "history": _ARCHIVE}.items():
        columns = [{"id": f"{schema}.{col}", "name": col, "type": "varchar"} for col in _COLUMNS]
        table = {"id": schema, "name": "orders", "columns": columns}
        schemas.append({"name": schema, "database_name": "ops", "tables": [table]})
        other = "lab" if schema == "sales" else "sales"
        attributes = {col: f"{schema}.{col}" for col in _COLUMNS}
        attributes["Old site"] = f"{schema}.removed_column"
        attributes["Related status"] = f"{other}.state_code"
        # A second term over the very same table must not supply attributes to the first.
        for term, fields in ((name, attributes), (f"{name} review", {"Reviewer": f"{schema}.staff_id"})):
            terms.append(
                {
                    "id": f"t-{term}",
                    "name": term,
                    "represents": [schema],
                    "columns_attributes": [
                        {"id": f"a-{term}-{attr}", "name": attr, "column_id": column}
                        for attr, column in fields.items()
                    ],
                }
            )
    terms.append({"id": f"t-{_COMBINED}", "name": _COMBINED, "represents": ["sales", "lab"]})
    return json.dumps(
        {"data_layer": {"databases": [{"schemas": schemas}]}, "semantic_layer": {"terms": terms}}
    )


def _rankings(term: str, other: str) -> dict[str, tuple[str | None, list[_Hit]]]:
    """Pair each requested label with its expected column and the ranked response, best first."""
    opened, closed = _hit(term, "opened_at"), _hit(term, "closed_at")
    stale, related = _hit(term, "Old site"), _hit(term, "Related status")
    reviewer = _hit(f"{term} review", "Reviewer")
    return {
        "Opened": ("opened_at", [opened, closed]),
        "Completed": ("closed_at", [_hit(other, "closed_at"), closed, opened]),
        "Priority": ("priority", [_hit(_ARCHIVE, "priority"), _hit(term, "priority")]),
        "Location": ("site_code", [stale, _hit(term, "site_code")]),
        "Status": ("state_code", [related, _hit(term, "state_code")]),
        "Assigned to": ("owner_id", [reviewer, _hit(term, "owner_id")]),
        "Target": ("due_at", [_hit(term), _hit(other, "due_at"), stale, _hit(term, "due_at"), closed]),
        "Approved": (None, [_hit(other, "closed_at"), related]),
        "Approver": (None, [reviewer]),
        "Prior location": (None, [_hit(_ARCHIVE, "site_code"), stale]),
        "Cancellation reason": (None, []),
    }


def _discover(concepts: list[ConceptSpec], responses: dict[str, list[_Hit]]) -> DiscoveryResult:
    calls: list[str] = []

    def serve(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        if request.url.path == "/api/model/export":
            calls.append("export")
            return httpx.Response(200, text=_export())
        assert request.url.path == "/api/question-entity-coverage"
        question = json.loads(request.content)["question"]
        calls.append(question)
        return httpx.Response(200, json={"data": {"candidates": responses[question]}})

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(serve))
    scope = DiscoveryScope(tables=tuple(_TABLES.values()), concepts=tuple(concepts))
    result = engine.candidates(scope, engine.export())
    assert Counter(calls) == Counter(["export", *responses])
    return result


def test_properties_use_the_first_ranked_attribute_of_the_selected_term_and_table() -> None:
    responses: dict[str, list[_Hit]] = {}
    concepts = []
    expected = {}
    for term, table in _TABLES.items():
        other = "Lab order" if term == "Sales order" else "Sales order"
        rankings = _rankings(term, other)
        concepts.append(ConceptSpec(name=term, properties=tuple(rankings)))
        responses[term] = [_hit(term), _hit(other)]
        for label, (column, ranked) in rankings.items():
            responses[f"{label} of {term}"] = ranked
            if column is not None:
                expected[term, label] = (table, column)

    result = _discover(concepts, responses)
    assert {c.concept: c.table for c in result.concepts} == _TABLES
    actual = {(p.concept, p.property): (p.table, p.column) for p in result.properties}
    assert len(actual) == len(result.properties)
    assert actual == expected


def test_parent_ranking_skips_out_of_scope_and_ambiguous_terms_without_extra_requests() -> None:
    responses = {
        "Job": [_hit(_ARCHIVE), _hit(_COMBINED), _hit("Repair order"), _hit("Lab order")],
        "Retired job": [_hit(_ARCHIVE, "owner_id"), _hit(_COMBINED)],
    }
    result = _discover([ConceptSpec(name=name) for name in responses], responses)
    assert [(c.concept, c.table) for c in result.concepts] == [("Job", _TABLES["Repair order"])]
