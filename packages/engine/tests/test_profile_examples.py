"""An inconsistent example cannot become an asserted catalog fact."""

from __future__ import annotations

from typing import Any

import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogTable, PropertyBinding
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_draft_hints import CATALOG, FIELD, PROP, REF, SQL, TABLE, Changing
from tests.test_native_engine import FakeModel


def prepared() -> Changing:
    source = Changing()
    source.table = CatalogTable(ref=TABLE, columns=(FIELD, REF))
    source.result = TableProfile(
        table=TABLE,
        rows=3,
        columns=(
            ColumnProfile(column=FIELD, filled=3, distinct=1, values=("PRIOR",)),
            ColumnProfile(column=REF, filled=3, distinct=3, values=("003", "001")),
        ),
    )
    return source


def prompts(source: Changing) -> list[str]:
    catalog = CATALOG.model_copy(
        update={"properties": (PROP, PropertyBinding(concept="Scan", property="Identifier", column=REF.name))}
    )
    model = FakeModel([dict(answerable=True), dict(answerable=True, sql=SQL)])
    previous = len(source.requests)
    engine = NativeEngine(model, source)
    assert engine.check_answerable("How many?", catalog).answerable
    assert isinstance(engine.draft_query("How many?", catalog), DraftedQuery)
    assert len(source.requests) - previous == 2
    return model.prompts


def refuse_discovery(source: Changing) -> None:
    model = FakeModel([])
    with pytest.raises(EngineUnavailableError, match="inventory"):
        NativeEngine(model, source).discover(
            DiscoveryScope(tables=(TABLE,), concepts=(ConceptSpec(name="Scan"),))
        )
    assert not model.prompts


@pytest.mark.parametrize(
    "change",
    [
        dict(values="ABC", distinct=3),
        dict(values=(None,)),
        dict(values=("PRIOR", {})),
        dict(values=["PRIOR"]),
        dict(distinct=True),
        dict(filled=True),
        dict(distinct=1.0),
        dict(filled=3.0),
        dict(filled="3"),
        dict(distinct="1"),
        dict(values=None),
        dict(values=(["PRIOR"],)),
    ],
)
def test_bad_example_does_not_replace_valid_sibling_or_reach_either_prompt(change: dict[str, Any]) -> None:
    source = prepared()
    a, b = source.result.columns
    source.result = source.result.model_copy(update={"columns": (a.model_copy(update=change), b)})
    for prompt in prompts(source):
        assert "status varchar; values" not in prompt
        assert 'scan_id bigint; values "003", "001"' in prompt
        assert "PRIOR" not in prompt
    refuse_discovery(source)


@pytest.mark.parametrize(
    "change",
    [
        dict(rows=True),
        dict(rows=3.0),
        dict(rows="3"),
        dict(columns=None),
        dict(columns=({},)),
        dict(columns=(None,)),
        dict(columns=(ColumnProfile.model_construct(),)),
        dict(columns=(ColumnProfile.model_construct(column=None),)),
    ],
)
def test_bad_table_evidence_withholds_examples_and_stops_discovery(change: dict[str, Any]) -> None:
    source = prepared()
    source.result = source.result.model_copy(update=change)
    assert all("; values" not in prompt for prompt in prompts(source))
    refuse_discovery(source)


def test_one_lookup_per_name_and_no_repeated_scans(monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected(*args):
        pytest.fail("repeated linear lookup")

    monkeypatch.setattr(TableProfile, "column", unexpected)
    source = prepared()
    a, b = source.result.columns
    source.result = source.result.model_copy(update={"columns": (b, a)})
    for prompt in prompts(source):
        assert 'status varchar; values "PRIOR"' in prompt
        assert 'scan_id bigint; values "003", "001"' in prompt
    duplicate = a.model_copy(update={"column": FIELD.model_copy(update={"name": "STATUS"})})
    source.result = source.result.model_copy(update={"columns": (a, b, duplicate)})
    for prompt in prompts(source):
        assert "PRIOR" not in prompt
        assert 'scan_id bigint; values "003", "001"' in prompt
    refuse_discovery(source)


@pytest.mark.parametrize("name", ["", "  ", "\t"])
def test_extra_field_without_identity_invalidates_observation(name: str) -> None:
    source = prepared()
    a, b = source.result.columns
    extra = a.model_copy(update={"column": FIELD.model_copy(update={"name": name})})
    source.result = source.result.model_copy(update={"columns": (a, b, extra)})
    assert all("; values" not in p for p in prompts(source))
    refuse_discovery(source)


@pytest.mark.parametrize("name", [" status", " STATUS ", "status\t"])
def test_padded_alias_withholds_only_colliding_field(name: str) -> None:
    source = prepared()
    a, b = source.result.columns
    extra = a.model_copy(update={"column": FIELD.model_copy(update={"name": name})})
    source.result = source.result.model_copy(update={"columns": (extra, b, a)})
    for prompt in prompts(source):
        assert "PRIOR" not in prompt
        assert 'scan_id bigint; values "003", "001"' in prompt
    refuse_discovery(source)


@pytest.mark.parametrize("name", ["STATUS  ", " STATUS ", "\tstatus"])
def test_padding_collision_in_live_metadata_precedes_profile_request(name: str) -> None:
    source = prepared()
    alias = FIELD.model_copy(update={"name": name})
    source.table = source.table.model_copy(update={"columns": (FIELD, REF, alias)})
    for prompt in prompts(source):
        assert "PRIOR" not in prompt
        assert 'scan_id bigint; values "003", "001"' in prompt
    assert all(t.columns == (REF,) for t in source.requests)


def test_an_alias_alone_does_not_authorize_an_exact_binding() -> None:
    source = prepared()
    field = FIELD.model_copy(update={"name": " status "})
    source.table = source.table.model_copy(update={"columns": (field, REF)})
    assert all("PRIOR" not in prompt for prompt in prompts(source))
    assert all(t.columns == (REF,) for t in source.requests)


def test_a_padded_relationship_collision_fails_before_the_model() -> None:
    from ontaix_engine.models.catalog import ConceptBinding, RelationshipBinding

    source = prepared()
    alias = REF.model_copy(update={"name": " SCAN_ID "})
    source.table = source.table.model_copy(update={"columns": (FIELD, REF, alias)})
    parent = TABLE.model_copy(update={"table": "transactions"})
    relation = RelationshipBinding(
        name="Transaction",
        from_concept="Scan",
        to_concept="Transaction",
        from_table=TABLE,
        from_column=REF.name,
        to_table=parent,
        to_column="id",
    )
    catalog = CATALOG.model_copy(
        update={
            "concepts": (*CATALOG.concepts, ConceptBinding(concept="Transaction", table=parent, key=("id",))),
            "relationships": (relation,),
        }
    )
    model = FakeModel([dict(answerable=True)])
    with pytest.raises(EngineUnavailableError, match="ambiguous join"):
        NativeEngine(model, source).check_answerable("First", catalog)
    assert not model.prompts and not source.requests
