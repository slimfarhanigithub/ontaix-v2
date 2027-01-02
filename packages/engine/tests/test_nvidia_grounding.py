"""A retrieved concept and its attributes must resolve to one scoped parent."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import httpx
import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope
from ontaix_engine.nvidia.export_model import ExportedModel, parse_export
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from tests.test_nvidia_engine import EXPORT
from tests.test_validation import ORDER, VENDOR

SCOPE = DiscoveryScope(tables=(VENDOR, ORDER), concepts=(ConceptSpec(name="Supplier", properties=("Name",)),))
PARENT = {"term": "Vendor", "id": "term-v"}
NAME = {"term": "Vendor", "id": "a-vnm", "attribute": "Vendor Name"}


def _engine(parents: object, fields: object) -> NvidiaEngine:
    def respond(request: httpx.Request) -> httpx.Response:
        phrase = json.loads(request.content)["question"]
        assert phrase in {"Supplier", "Name of Supplier"}
        return httpx.Response(200, json={"data": {"candidates": parents if phrase == "Supplier" else fields}})

    return NvidiaEngine(
        "http://engine.invalid", "http://ingest.invalid", transport=httpx.MockTransport(respond)
    )


@pytest.fixture
def model() -> ExportedModel:
    return parse_export(EXPORT)


def test_an_unrelated_column_in_another_scoped_table_is_never_attached_to_the_parent(
    model: ExportedModel,
) -> None:
    wrong = {"term": "Purchase Order", "id": "a-poid"}
    assert not _engine([PARENT], [wrong]).candidates(SCOPE, model).properties
    result = _engine([PARENT], [wrong, NAME]).candidates(SCOPE, model)
    assert [(p.table, p.column) for p in result.properties] == [(VENDOR, "vnd_nm")]


def test_an_attribute_requires_both_the_correct_term_and_a_physical_column_on_its_parent(
    model: ExportedModel,
) -> None:
    term = model.terms[0]
    other = replace(
        term,
        id="old-v",
        name="Historical",
        attributes=(replace(term.attributes[0], id="old-id", name="Old field"),),
    )
    model.terms.append(other)
    model.terms[0] = replace(
        term,
        attributes=term.attributes
        + (
            replace(term.attributes[0], id="wrong-table", column_id="c-poid"),
            replace(term.attributes[0], id="dangling", column_id="unknown"),
        ),
    )
    invalid = [{"id": key} for key in ("old-id", "wrong-table", "dangling")]
    assert not _engine([PARENT], invalid).candidates(SCOPE, model).properties
    result = _engine([PARENT], [*invalid, NAME]).candidates(SCOPE, model)
    assert [(p.table, p.column) for p in result.properties] == [(VENDOR, "vnd_nm")]


def test_top_term_outside_scope_does_not_hide_a_supported_second_choice(model: ExportedModel) -> None:
    scope = SCOPE.model_copy(update={"tables": (VENDOR,)})
    engine = _engine([{"term": "Purchase Order", "id": "term-po"}, PARENT], [NAME])
    result = engine.candidates(scope, model)
    assert [c.table for c in result.concepts] == [VENDOR]
    assert [p.column for p in result.properties] == ["vnd_nm"]
    assert not result.joins and not result.new_concepts


@pytest.mark.parametrize("reverse", [True, False])
def test_duplicate_display_names_require_a_valid_identity_without_export_order_bias(
    model: ExportedModel,
    reverse: bool,
) -> None:
    model.terms[1] = replace(model.terms[1], name="VENDOR")
    if reverse:
        model.terms.reverse()
    assert not _engine([{"term": "Vendor"}], [NAME]).candidates(SCOPE, model).concepts
    for candidate in (PARENT, NAME, {"id": "term-v"}):
        result = _engine([candidate], [NAME]).candidates(SCOPE, model)
        assert [c.table for c in result.concepts] == [VENDOR]


def test_an_ambiguous_parent_cannot_supply_a_partial_description(model: ExportedModel) -> None:
    model.terms[0] = replace(model.terms[0], tables=(VENDOR, ORDER), description="outside text")
    result = _engine([PARENT], [NAME]).candidates(SCOPE.model_copy(update={"tables": (VENDOR,)}), model)
    assert not result.concepts and not result.properties and not result.new_concepts


def test_id_and_term_cannot_contradict_each_other(model: ExportedModel) -> None:
    assert not _engine([{"id": "term-po", "term": "Vendor"}], [NAME]).candidates(SCOPE, model).concepts
    assert (
        not _engine([PARENT], [{"id": "a-vnm", "term": "Purchase Order"}]).candidates(SCOPE, model).properties
    )


@pytest.mark.parametrize(
    "data", [None, {}, {"candidates": {}}, {"candidates": [None]}, {"candidates": [{"id": []}]}]
)
def test_unusable_retrieval_cannot_be_recorded_as_a_missing_binding(data: Any, model: ExportedModel) -> None:
    def invalid(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": data})

    engine = NvidiaEngine(
        "http://test.invalid", "http://ingest.invalid", transport=httpx.MockTransport(invalid)
    )
    with pytest.raises(EngineUnavailableError):
        engine.candidates(SCOPE, model)


def test_retrieval_errors_keep_response_content_out_of_the_exception(model: ExportedModel) -> None:
    def failing(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json={"detail": "source content"})

    engine = NvidiaEngine(
        "http://test.invalid", "http://ingest.invalid", transport=httpx.MockTransport(failing)
    )
    with pytest.raises(EngineUnavailableError) as error:
        engine.candidates(SCOPE, model)
    assert "source content" not in str(error.value)


@pytest.mark.parametrize(
    "old,new", [("term-po", "term-v"), ("a-poid", "a-vnm"), ("c-poid", "c-vid"), ("t-po", "t-vendor")]
)
def test_export_cannot_overwrite_an_identifier_with_a_second_definition(old: str, new: str) -> None:
    with pytest.raises(ValueError, match="identifier"):
        parse_export(EXPORT.replace(f"id: {old}", f"id: {new}"))


def test_a_misplaced_foreign_key_attribute_cannot_introduce_a_join(model: ExportedModel) -> None:
    term = model.terms[0]
    model.terms[0] = replace(term, attributes=(replace(term.attributes[0], column_id="c-poid"),))
    result = _engine([PARENT], []).candidates(SCOPE, model)
    assert not result.joins


def test_unique_name_only_retrieval_remains_supported(
    model: ExportedModel,
) -> None:
    result = _engine([{"term": "vendor"}], [NAME]).candidates(SCOPE, model)
    assert [p.column for p in result.properties] == ["vnd_nm"]


def test_a_mixed_known_and_unknown_parent_is_not_reduced_to_a_single_table() -> None:
    model = parse_export(EXPORT.replace("[t-vendor]", "[t-vendor, absent]"))
    result = _engine([PARENT], [NAME]).candidates(SCOPE, model)
    assert not result.concepts and not result.properties and not result.joins
    assert {t.name for t in result.new_concepts} == {"Purchase Order"}


@pytest.mark.parametrize(
    ("old", "bad"),
    [
        ("id: t-vendor", "id: ' '"),
        ("id: c-vnm", "id: ''"),
        ("id: c-vnm", "id: 1"),
        ("name: vnd_nm", "name: ' '"),
        ("name: vendor\n", "name: ' '\n"),
        ("column_id: c-vnm", "column_id: true"),
        ("column_id: c-vnm", "column_id: []"),
        ("column_id: c-povid", "column_id: [c-povid]"),
        ("column_attribute_id: a-vid", "column_attribute_id: false"),
        ("represents: [t-vendor]", "represents: t-vendor"),
        ("represents: [t-vendor]", "represents: [true]"),
    ],
)
def test_malformed_links_and_column_names_are_rejected(old: str, bad: str) -> None:
    assert old in EXPORT
    with pytest.raises(ValueError):
        parse_export(EXPORT.replace(old, bad))


@pytest.mark.parametrize("flag", ["'false'", "'true'", "1", "[true]", "null"])
def test_only_boolean_verification_can_mark_a_join_confirmed(flag: str) -> None:
    model = parse_export(EXPORT.replace("join_verified: true", f"join_verified: {flag}"))
    (join,) = _engine([PARENT], [NAME]).candidates(SCOPE, model).joins
    assert join.confirmed_by_data is False


def test_conflicting_attribute_labels_are_skipped_even_when_the_term_matches(model: ExportedModel) -> None:
    wrong = {**NAME, "id": "a-vid"}
    result = _engine([PARENT], [wrong, NAME]).candidates(SCOPE, model)
    assert [p.column for p in result.properties] == ["vnd_nm"]
    assert not _engine([wrong], [NAME]).candidates(SCOPE, model).concepts
    with pytest.raises(EngineUnavailableError):
        _engine([PARENT], [{**NAME, "attribute": []}]).candidates(SCOPE, model)


@pytest.mark.parametrize(("status", "text"), [(200, "[private contents"), (503, "private contents")])
def test_export_errors_do_not_quote_the_provider(status: int, text: str) -> None:
    def serve(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, text=text)

    engine = NvidiaEngine(
        "http://test.invalid", "http://ingest.invalid", transport=httpx.MockTransport(serve)
    )
    with pytest.raises(EngineUnavailableError) as caught:
        engine.export()
    assert "private contents" not in str(caught.value)


@pytest.mark.parametrize(
    ("old", "bad"),
    [
        ("pk: []", "pk: vendor_id"),
        ("name: vnd_nm", "name: vendor_id"),
        ("- id: t-vendor", "- {id: t-other, name: vendor, pk: [other]}\n      - id: t-vendor"),
    ],
)
def test_export_cannot_make_a_key_or_mapping_depend_on_table_order(old: str, bad: str) -> None:
    with pytest.raises(ValueError):
        parse_export(EXPORT.replace(old, bad, 1))


@pytest.mark.parametrize(
    ("keys", "expected"),
    [
        ("[unknown]", ()),
        ("[vendor_id,absent]", ()),
        ("[vendor_id,vendor_id]", ()),
        ("[c-poid]", ()),
        ("[c-vid]", ("vendor_id",)),
        ("[vendor_id]", ("vendor_id",)),
    ],
)
def test_an_export_key_requires_distinct_columns_on_the_selected_table(
    keys: str, expected: tuple[str, ...]
) -> None:
    raw = EXPORT.replace("pk: []", f"pk: {keys}", 1)
    result = _engine([PARENT], [NAME]).candidates(SCOPE, parse_export(raw))
    assert result.concepts[0].key == expected


def test_an_empty_export_is_an_unavailable_engine() -> None:
    engine = NvidiaEngine(
        "http://test.invalid",
        "http://ingest.invalid",
        transport=httpx.MockTransport(lambda _: httpx.Response(200, text="{}")),
    )
    with pytest.raises(EngineUnavailableError):
        engine.export()


@pytest.mark.parametrize("failure", ["description", "transport"])
def test_discovery_errors_do_not_quote_transport_or_description_contents(failure: str) -> None:
    def serve(request: httpx.Request) -> httpx.Response:
        if failure == "transport":
            raise httpx.ReadError("hidden details", request=request)
        return httpx.Response(
            200,
            text=EXPORT.replace(
                "name: Purchase Order\n", "name: Purchase Order\n    description: [hidden details]\n"
            ),
        )

    engine = NvidiaEngine(
        "http://test.invalid", "http://ingest.invalid", transport=httpx.MockTransport(serve)
    )
    with pytest.raises(EngineUnavailableError) as caught:
        engine.export()
    assert "hidden details" not in str(caught.value)
    assert caught.value.__suppress_context__ and caught.value.__cause__ is None
