"""An inconsistent release must stop before lookup, drafting, coverage or planning."""

from __future__ import annotations

from collections.abc import Iterator

import httpx
import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import Catalog, CatalogColumn, CatalogTable, PropertyBinding, TableRef
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from ontaix_engine.validation import validate_drafted_sql
from tests.test_native_engine import FakeModel, FakeSource
from tests.test_nvidia_engine import _engine
from tests.test_text_keys import CATALOG as TEXT_CATALOG
from tests.test_text_keys import LOSSY, START
from tests.test_validation import CATALOG, DELIVERY, ORDER, VENDOR

COUNT = "SELECT count(*) FROM masterdata.vendor"
QUESTION = "How many suppliers are there?"


def invalid() -> Iterator[tuple[str, Catalog]]:
    delivery, order, supplier = CATALOG.concepts
    prop = CATALOG.properties[0]
    link = CATALOG.relationships[0]
    for label in (delivery.concept, " INBOUND DELIVERY ", " "):
        extra = supplier.model_copy(update={"concept": label})
        yield "concept", CATALOG.model_copy(update={"concepts": (*CATALOG.concepts, extra)})
    for part in ("source", "schema_name", "table"):
        for value in (getattr(DELIVERY, part).upper(), " "):
            ref = DELIVERY.model_copy(update={part: value})
            extra = supplier.model_copy(update={"concept": "Other", "table": ref})
            yield part, CATALOG.model_copy(update={"concepts": (*CATALOG.concepts, extra)})
    for key in (("delivery_id", "DELIVERY_ID"), ("",)):
        extra = delivery.model_copy(update={"key": key})
        yield "key", CATALOG.model_copy(update={"concepts": (extra, order, supplier)})
    for changes in (
        {"column": "private_marker"},
        {"property": " RECEIVED DATE ", "column": "private_marker"},
        {"property": " "},
        {"property": "Distinct", "column": " "},
        {"property": "Other", "column": "DELIVERY_ID"},
        {"property": "Other", "column": "RECEIVED_DATE"},
        {"property": "Other", "column": "PO_ID"},
        {"concept": "inbound DELIVERY"},
    ):
        other = prop.model_copy(update=changes)
        yield "property", CATALOG.model_copy(update={"properties": (*CATALOG.properties, other)})
    for changes in (
        {"from_concept": "Unbound"},
        {"to_concept": "Unbound"},
        {"from_table": VENDOR},
        {"to_table": VENDOR},
        {"from_column": " "},
        {"to_column": ""},
        {"name": " "},
        {"to_column": "PO_ID"},
    ):
        other_link = link.model_copy(update=changes)
        yield "endpoint", CATALOG.model_copy(update={"relationships": (other_link,)})
    other_link = link.model_copy(update={"name": " " + link.name.upper(), "from_column": "private_marker"})
    yield "name", CATALOG.model_copy(update={"relationships": (*CATALOG.relationships, other_link)})
    key_field = CatalogColumn(name="po_id", type="integer")
    table = CatalogTable(ref=ORDER, columns=(key_field,))
    yield "metadata", CATALOG.model_copy(update={"tables": (table, table)})
    conflicting = key_field.model_copy(update={"name": "PO_ID", "type": "varchar"})
    ambiguous = CatalogTable(ref=ORDER, columns=(key_field, conflicting))
    yield "type", CATALOG.model_copy(update={"tables": (ambiguous,)})


class ObservedSource(FakeSource):
    def __init__(self) -> None:
        super().__init__([], {})
        self.lookups: list[tuple[TableRef, ...]] = []

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        self.lookups.append(refs)
        return []


@pytest.mark.parametrize(("fault", "catalog"), list(invalid()))
def test_ambiguous_release_is_rejected_on_every_path(fault: str, catalog: Catalog) -> None:
    result = validate_drafted_sql(COUNT, catalog)
    assert not result.ok and "ambiguous" in str(result.errors), fault
    assert "private_marker" not in str(result.errors) and not result.tables and not result.columns
    calls: list[str] = []

    def observe(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(503)

    source = ObservedSource()
    model = FakeModel([{"answerable": True, "sql": COUNT}, {"answerable": True}])
    native = NativeEngine(model, source)
    vendor = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(observe))
    for engine in (native, vendor):
        for method in (engine.draft_query, engine.check_answerable):
            with pytest.raises(EngineUnavailableError, match="ambiguous") as caught:
                method(QUESTION, catalog)
            assert "private_marker" not in str(caught.value)
            assert not calls and not source.lookups and not model.prompts and not source.planned


def test_a_missing_or_mismatched_join_parent_cannot_grant_a_private_column() -> None:
    link = CATALOG.relationships[0]
    for parent in ("Other", "Supplier"):
        other = link.model_copy(update={"from_concept": parent, "from_column": "private_marker"})
        release = CATALOG.model_copy(update={"relationships": (other,)})
        assert not validate_drafted_sql("SELECT private_marker FROM inbound_delivery", release).ok


def test_a_shared_table_and_distinct_scoped_names_can_reuse_the_same_column() -> None:
    alias = CATALOG.concepts[2].model_copy(update={"concept": "Payee"})
    fields = (
        PropertyBinding(concept="Payee", property="Name", column="vnd_nm"),
        PropertyBinding(concept="Supplier", property="Other name", column="vnd_nm"),
        PropertyBinding(concept="Outside", property="Name", column="private_marker"),
    )
    link = CATALOG.relationships[1].model_copy(update={"to_concept": "Payee", "name": "Payment recipient"})
    catalog = CATALOG.model_copy(
        update={
            "concepts": (*CATALOG.concepts, alias),
            "properties": (*CATALOG.properties, *fields),
            "relationships": (*CATALOG.relationships, link),
        }
    )
    assert validate_drafted_sql("SELECT vnd_nm FROM vendor", catalog).ok
    assert not validate_drafted_sql("SELECT private_marker FROM vendor", catalog).ok
    source = ObservedSource()
    model = FakeModel([{"answerable": True, "sql": COUNT}, {"answerable": True}])
    for engine in (NativeEngine(model, source), _engine()):
        assert isinstance(engine.draft_query(QUESTION, catalog), DraftedQuery)
        assert engine.check_answerable(QUESTION, catalog).answerable
    assert len(source.lookups) == 2 and source.planned == [COUNT]
    assert all("private_marker" not in prompt for prompt in model.prompts)


@pytest.mark.parametrize("part", ["source", "schema_name", "table"])
@pytest.mark.parametrize("current", [False, True])
@pytest.mark.parametrize("include_exact", [False, True])
@pytest.mark.parametrize("reverse", [False, True])
def test_conflicting_table_spelling_cannot_remove_a_text_key(
    part: str, current: bool, include_exact: bool, reverse: bool
) -> None:
    text, booking = TEXT_CATALOG.tables
    variant = text.ref.model_copy(update={part: getattr(text.ref, part).upper()})
    numeric = CatalogTable(ref=text.ref, columns=(CatalogColumn(name="booking_ref", type="bigint"),))
    entries = [text.model_copy(update={"ref": variant}), booking]
    if include_exact:
        entries.append(numeric)
    if reverse:
        entries.reverse()

    class ConflictingSource(ObservedSource):
        def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
            self.lookups.append(refs)
            return entries

    source = ConflictingSource()
    model = FakeModel([{"answerable": True, "sql": START + LOSSY}])
    release = TEXT_CATALOG.model_copy(update={"tables": () if current else tuple(entries)})
    if not current:
        assert not validate_drafted_sql(START + LOSSY, release).ok
    with pytest.raises(EngineUnavailableError, match="ambiguous"):
        NativeEngine(model, source, max_attempts=1).draft_query(QUESTION, release)
    assert len(source.lookups) == int(current)
    assert not model.prompts and not source.planned
