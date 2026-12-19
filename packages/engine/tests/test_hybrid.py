"""T-001 hybrid replay. The selectors see proposals, never expected answers or scores."""

from __future__ import annotations

import pytest

from ontaix_engine.models.candidates import (
    ConceptCandidate,
    DefectFinding,
    DiscoveryResult,
    NewConceptCandidate,
    PropertyCandidate,
)
from ontaix_engine.models.catalog import Catalog, ConceptBinding, PropertyBinding, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from trial import hybrid

ITEM = TableRef(source="erp", schema_name="purchasing", table="item")
OTHER = ITEM.model_copy(update={"table": "other"})
NAME = ConceptCandidate(concept="Item", table=ITEM, key=("id",))
PROP = PropertyCandidate(concept="Item", property="Tag", table=ITEM, column="tag")
CATALOG = Catalog(
    concepts=(ConceptBinding(concept="Item", table=ITEM, key=("id",)),),
    properties=(PropertyBinding(concept="Item", property="Tag", column="tag"),),
)
COUNT = "SELECT COUNT(*) FROM purchasing.item WHERE tag IS NULL"


def test_an_inventory_candidate_can_repair_a_parent_but_only_with_scoped_evidence() -> None:
    vendor = DiscoveryResult(
        engine="nvidia-auto-ontology",
        concepts=(NAME.model_copy(update={"table": OTHER, "key": ()}),),
        properties=(PROP.model_copy(update={"table": OTHER}),),
        new_concepts=(NewConceptCandidate(name="Incoming", table=ITEM),),
    )
    native = DiscoveryResult(
        engine="native",
        concepts=(NAME,),
        properties=(PROP,),
        defects=(DefectFinding(kind="stale_table", table=ITEM, column="tag", count=45),),
    )
    combined = hybrid.reconcile(vendor, native)
    assert combined.concepts == (NAME,)
    assert combined.properties == (PROP,)
    assert not combined.defects
    no_inventory = hybrid.reconcile(vendor.model_copy(update={"new_concepts": ()}), native)
    assert not no_inventory.concepts and not no_inventory.properties


def test_reconciliation_keeps_only_children_of_the_selected_parent_and_rejects_duplicates() -> None:
    vendor = DiscoveryResult(
        engine="nvidia-auto-ontology",
        concepts=(NAME,),
        properties=(PROP.model_copy(update={"table": OTHER}),),
    )
    scoped = DiscoveryResult(engine="native", concepts=(NAME,))
    assert not hybrid.reconcile(vendor, scoped).properties
    with pytest.raises(ValueError, match="ambiguous"):
        hybrid.reconcile(vendor, scoped.model_copy(update={"concepts": (NAME, NAME)}))


def _sql(text: str, engine: str = "native") -> DraftedQuery:
    return DraftedQuery(
        engine=engine,
        sql=text,
        dialect="trino",
        tables=(),
        columns=(),
        confidence=None,
        executed_by_engine=engine != "native",
    )


def test_draft_selection_requires_matching_lineage_and_a_catalog_check() -> None:
    native = _sql(COUNT)
    candidate = _sql(COUNT.replace("purchasing.", "erp.purchasing."), "nvidia-auto-ontology")
    assert hybrid.choose(native, candidate, CATALOG) == candidate
    for sql in (COUNT.replace("tag", "id"), COUNT.replace("tag", "hidden"), "SELECT 0", "DELETE FROM item"):
        assert hybrid.choose(native, _sql(sql, candidate.engine), CATALOG) == native


def test_a_named_gap_stops_drafting_even_when_a_candidate_returns_sql() -> None:
    refusal = DraftRefused(engine="native", reason="No data", missing=("Item arrival",))
    vendor = _sql(COUNT, "nvidia-auto-ontology")
    assert hybrid.choose(refusal, vendor, CATALOG) == refusal
    for invalid in (
        {"sql": None, "refused": "unavailable"},
        {"sql": None, "missing": ["x"]},
        {"sql": None, "refused": "text", "missing": [" "]},
        {"sql": None, "refused": "text", "missing": ["x"], "run_error": "timeout"},
    ):
        rejected = hybrid.read_draft(invalid, "native")
        assert isinstance(rejected, DraftRefused) and rejected.failed


def test_replay_does_not_consult_correctness_expected_figures_or_origin_to_choose() -> None:
    row = {"sql": COUNT, "executed_by_engine": False, "in_release_catalog": True}
    assert isinstance(hybrid.read_draft(row, "native"), DraftedQuery)
    poisoned = dict(row, expected="wrong", figure="1", kind="refuse", id="wrong", origin="gap", correct=True)
    assert hybrid.read_draft(row, "native") == hybrid.read_draft(poisoned, "native")


def test_event_interpretation_cannot_override_a_different_gap_or_an_unrelated_filter() -> None:
    gap = DraftRefused(engine="native", reason="No data", missing=("Item arrival status",))
    event = hybrid.Event("Item", "arrival", "arrived", "An item is the arrival of a shipment.")
    question = "How many items arrived without a tag?"
    assert hybrid.event_review(question, gap, _sql(COUNT), CATALOG, event)
    assert not hybrid.event_review(question, gap, _sql(COUNT.replace("tag", "id")), CATALOG, event)
    assert not hybrid.event_review(question, gap, _sql(COUNT + " OR 1 = 1"), CATALOG, event)
    assert not hybrid.event_review(question, gap, _sql(COUNT + " OR TRIM(tag) = ''"), CATALOG, event)
    ambiguous = CATALOG.model_copy(
        update={
            "properties": (
                *CATALOG.properties,
                PropertyBinding(concept="Item", property="Tag number", column="id"),
            )
        }
    )
    assert not hybrid.event_review(
        "How many items arrived without a tag number?", gap, _sql(COUNT), ambiguous, event
    )
    assert not hybrid.event_review(
        question, gap, _sql(COUNT.replace("IS NULL", "IS NOT NULL")), CATALOG, event
    )
    assert not hybrid.event_review(question, gap, _sql(COUNT), CATALOG, None)
    assert not hybrid.event_review(
        question, gap.model_copy(update={"failed": True}), _sql(COUNT), CATALOG, event
    )
    for missing in (
        ("Item payment",),
        ("Item arrival", "Delivery date"),
        ("Item arrival status and date",),
        ("Item arrival status or other property identifying sold items",),
    ):
        other = gap.model_copy(update={"missing": missing})
        assert not hybrid.event_review(question, other, _sql(COUNT), CATALOG, event)


@pytest.mark.parametrize("executed", [True, None])
def test_event_review_requires_confirmed_non_execution(executed: bool | None) -> None:
    gap = DraftRefused(
        engine="native", reason="No data", missing=("Item arrival status",), executed_by_engine=executed
    )
    event = hybrid.Event("Item", "arrival", "arrived", "An item is the arrival of a shipment.")
    assert not hybrid.event_review("How many items arrived without a tag?", gap, _sql(COUNT), CATALOG, event)


def test_event_interpretation_cannot_guess_which_concept_binding_applies() -> None:
    gap = DraftRefused(engine="native", reason="No data", missing=("Item arrival status",))
    event = hybrid.Event("Item", "arrival", "arrived", "An item is the arrival of a shipment.")
    question = "How many items arrived without a tag?"
    for concept in ("Item", "ITEM"):
        duplicate = ConceptBinding(concept=concept, table=OTHER)
        ambiguous = CATALOG.model_copy(update={"concepts": (*CATALOG.concepts, duplicate)})
        assert not hybrid.event_review(question, gap, _sql(COUNT), ambiguous, event)


def test_verification_discards_historical_counts_and_rechecks_the_mismatched_join() -> None:
    import sqlite3
    from contextlib import closing
    from datetime import datetime

    from tests.test_native_references import KEY, REF, SOURCE, TARGET, LocalSource

    result = DiscoveryResult(
        engine="hybrid-replay",
        concepts=(ConceptCandidate(concept="Account", table=TARGET, key=(KEY,)),),
        defects=(DefectFinding(kind="stale_table", table=ITEM, column="tag", count=45),),
    )
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            """
            CREATE TABLE dispatch(account_ref text);
            CREATE TABLE account(account_id integer);
            INSERT INTO dispatch VALUES ('1'), ('1'), ('2');
            INSERT INTO account VALUES (1), (2);
            """
        )
        source = LocalSource(db)
        refs = (SOURCE, TARGET)
        tables = {t.ref: t for t in source.tables(refs)}
        profiles = {t.ref: source.profile(t) for t in tables.values()}
        checked = hybrid.verify(result, source, tables, profiles, datetime(2026, 1, 1))
        assert [(d.kind, d.column, d.count) for d in checked.defects] == [("mismatched_join_types", REF, 3)]
        assert not checked.joins
        with pytest.raises(ValueError, match="outside"):
            hybrid.verify(
                result.model_copy(update={"concepts": (NAME,)}),
                source,
                tables,
                profiles,
                datetime(2026, 1, 1),
            )


def test_equal_column_lists_do_not_override_disagreement_on_the_filter() -> None:
    native = _sql(COUNT)
    other = _sql(COUNT.replace("IS NULL", "IS NOT NULL"), "nvidia-auto-ontology")
    assert hybrid.choose(native, other, CATALOG) == native


def test_vendor_suggestions_need_a_unique_column_on_the_selected_parent() -> None:
    second = PROP.model_copy(update={"property": "Code", "column": "code"})
    scoped = DiscoveryResult(engine="native", concepts=(NAME,), properties=(PROP, second))
    alternate = PROP.model_copy(update={"column": "other_tag"})
    vendor = DiscoveryResult(engine="nvidia-auto-ontology", concepts=(NAME,), properties=(alternate,))
    assert hybrid.reconcile(vendor, scoped).properties == (alternate, second)
    repeated = second.model_copy(update={"column": "other_tag"})
    collision = vendor.model_copy(update={"properties": (alternate, repeated)})
    assert hybrid.reconcile(collision, scoped).properties == (PROP, second)


def test_refusals_require_positive_evidence_of_a_successful_non_executing_response() -> None:
    row = {
        "sql": None,
        "refused": "unavailable",
        "missing": ["x"],
        "executed_by_engine": False,
        "in_release_catalog": True,
    }
    accepted = hybrid.read_draft(row, "native")
    assert isinstance(accepted, DraftRefused) and not accepted.failed
    for field in row:
        partial = hybrid.read_draft({k: v for k, v in row.items() if k != field}, "native")
        assert isinstance(partial, DraftRefused) and partial.failed
    for changes in (
        {"executed_by_engine": None},
        {"executed_by_engine": True},
        {"catalog_errors": ["rejected"]},
        {"in_release_catalog": False},
        {"figure": "0"},
        {"run_error": "timeout"},
    ):
        rejected = hybrid.read_draft({**row, **changes}, "native")
        assert isinstance(rejected, DraftRefused) and rejected.failed


def test_preflight_compares_actual_inventory_identities_and_both_scope_counts() -> None:
    v = DiscoveryResult(
        engine="nvidia-auto-ontology",
        concepts=(NAME,),
        new_concepts=(NewConceptCandidate(name="Other", table=OTHER),),
    )
    refs = (OTHER, ITEM)
    hybrid.validate_inventory(v, refs, 2, 2)
    extra = ITEM.model_copy(update={"source": "other"})
    for live in ((ITEM,), (*refs, extra), (ITEM, extra), (ITEM, OTHER, ITEM)):
        with pytest.raises(ValueError, match="inventory"):
            hybrid.validate_inventory(v, live, 2, 2)
    for counts in ((1, 2), (2, 1)):
        with pytest.raises(ValueError, match="inventory"):
            hybrid.validate_inventory(v, refs, *counts)
