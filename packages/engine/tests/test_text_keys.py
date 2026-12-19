"""Direct comparisons of integer keys with text references in approved joins."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    RelationshipBinding,
    TableRef,
)
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.validation import validate_drafted_sql
from tests.test_native_engine import FakeModel, FakeSource, _profile

LINES = TableRef(source="warehouse", schema_name="dispatch", table="parcel")
ORDERS = TableRef(source="sales", schema_name="online", table="booking")
JOIN = RelationshipBinding(
    name="Parcel belongs to booking",
    from_concept="Parcel",
    to_concept="Booking",
    from_table=LINES,
    to_table=ORDERS,
    from_column="booking_ref",
    to_column="booking_id",
)
CATALOG = Catalog(
    concepts=(ConceptBinding(concept="Parcel", table=LINES), ConceptBinding(concept="Booking", table=ORDERS)),
    properties=(),
    relationships=(JOIN,),
    tables=(
        CatalogTable(ref=LINES, columns=(CatalogColumn(name="booking_ref", type="varchar(24)"),)),
        CatalogTable(ref=ORDERS, columns=(CatalogColumn(name="booking_id", type="BIGINT"),)),
    ),
)
START = "SELECT count(*) FROM warehouse.dispatch.parcel p JOIN sales.online.booking b ON "
GOOD = "p.booking_ref = CAST(b.booking_id AS VARCHAR)"
LOSSY = "TRY_CAST(p.booking_ref AS BIGINT) = b.booking_id"


@pytest.mark.parametrize(
    "condition",
    [
        LOSSY,
        "b.booking_id = CAST(p.booking_ref AS INTEGER)",
        "(p.booking_ref) = b.booking_id",
        "CAST(TRY_CAST(p.booking_ref AS BIGINT) AS VARCHAR) = CAST(b.booking_id AS VARCHAR)",
        "TRIM(p.booking_ref) = CAST(b.booking_id AS VARCHAR)",
        "CAST(b.booking_id AS VARCHAR(5)) = p.booking_ref",
        "p.booking_ref = CAST(b.booking_id + 0 AS VARCHAR)",
        "CAST(p.booking_ref AS varchar(10)) = CAST(b.booking_id AS varchar)",
        "p.booking_ref = CAST(b.booking_id AS VARCHAR) WHERE " + LOSSY,
    ],
)
def test_lossy_or_implicit_reference_conversion_is_rejected(condition: str) -> None:
    result = validate_drafted_sql(START + condition, CATALOG)
    assert not result.ok
    assert any("preserve the text reference" in reason for reason in result.errors)


@pytest.mark.parametrize(
    "condition",
    [
        GOOD,
        "(CAST(b.booking_id AS VARCHAR)) = (p.booking_ref)",
        "CAST(p.booking_ref AS VARCHAR) = CAST(b.booking_id AS VARCHAR)",
        GOOD + " WHERE p.booking_ref IS NOT NULL AND b.booking_id > 0",
    ],
)
def test_exact_text_comparisons_pass_in_both_directions(condition: str) -> None:
    assert validate_drafted_sql(START + condition, CATALOG).ok


def test_an_untyped_release_does_not_invent_column_types() -> None:
    assert validate_drafted_sql(START + LOSSY, CATALOG.model_copy(update={"tables": ()})).ok


class Source(FakeSource):
    def __init__(self) -> None:
        super().__init__(
            list(CATALOG.tables),
            {
                LINES: _profile(LINES, 4, booking_ref=(3, 3)),
                ORDERS: _profile(ORDERS, 2, booking_id=(2, 2)),
            },
        )
        self.lookups = 0

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        self.lookups += 1
        return super().tables(refs)


def test_native_retries_with_current_types_and_plans_only_the_exact_comparison() -> None:
    source = Source()
    model = FakeModel([{"answerable": True, "sql": START + expr} for expr in (LOSSY, GOOD)])
    catalog = CATALOG.model_copy(update={"tables": ()})
    draft = NativeEngine(model, source).draft_query("How many parcels have bookings?", catalog)
    assert isinstance(draft, DraftedQuery) and draft.sql == START + GOOD
    assert draft.attempts == 2 and not draft.executed_by_engine
    assert "preserve the text reference" in model.prompts[1]
    assert "CAST(sales.online.booking.booking_id AS VARCHAR)" in model.prompts[0]
    assert source.lookups == 1 and source.planned == [START + GOOD]
    assert catalog.tables == ()


def test_no_plan_when_only_the_lossy_proposal_is_available() -> None:
    source = Source()
    model = FakeModel([{"answerable": True, "sql": START + LOSSY}])
    draft = NativeEngine(model, source, max_attempts=1).draft_query("How many parcels?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed
    assert source.lookups == 1 and not source.planned


def test_the_new_check_catches_the_archived_invoice_case_with_column_types() -> None:
    path = (
        Path(__file__).resolve().parents[3] / "docs" / "trials" / "T-001" / "hybrid" / "invoice-checks.json"
    )
    queries = json.loads(path.read_text(encoding="utf-8"))["queries"]
    source = TableRef(source="fin", schema_name="dbo", table="invoice")
    target = TableRef(source="erp", schema_name="purchasing", table="po_header")
    catalog = Catalog(
        concepts=(
            ConceptBinding(concept="Bill", table=source),
            ConceptBinding(concept="Order", table=target),
        ),
        properties=(
            PropertyBinding(concept="Bill", property="Amount", column="amount_net"),
            PropertyBinding(concept="Order", property="Value", column="net_val"),
        ),
        relationships=(
            RelationshipBinding(
                name="Bill for order",
                from_concept="Bill",
                to_concept="Order",
                from_table=source,
                from_column="purchase_order_number",
                to_table=target,
                to_column="po_id",
            ),
        ),
        tables=(
            CatalogTable(
                ref=source, columns=(CatalogColumn(name="purchase_order_number", type="nvarchar(20)"),)
            ),
            CatalogTable(ref=target, columns=(CatalogColumn(name="po_id", type="integer"),)),
        ),
    )
    assert not validate_drafted_sql(queries["native"], catalog).ok
    assert validate_drafted_sql(queries["text comparison"], catalog).ok


@pytest.mark.parametrize(
    "extra",
    [
        " HAVING count(DISTINCT p.booking_ref) = count(DISTINCT b.booking_id)",
        " WHERE (SELECT count(DISTINCT q.booking_ref) FROM warehouse.dispatch.parcel q) = "
        "(SELECT count(DISTINCT r.booking_id) FROM sales.online.booking r)",
    ],
)
def test_independent_computed_totals_are_not_key_comparisons(extra: str) -> None:
    result = validate_drafted_sql(START + GOOD + extra, CATALOG)
    assert result.ok, result.errors


def test_null_safe_equality_cannot_convert_a_text_reference_to_an_integer() -> None:
    condition = "TRY_CAST(p.booking_ref AS BIGINT) IS NOT DISTINCT FROM b.booking_id"
    assert not validate_drafted_sql(START + condition, CATALOG).ok


@pytest.mark.parametrize(
    "field",
    [
        CatalogColumn(name="different", type="integer"),
        CatalogColumn(name="booking_ref", type=" "),
        CatalogColumn(name="booking_ref", type="unknown"),
    ],
)
def test_incomplete_metadata_preserves_the_known_release_type(field: CatalogColumn) -> None:
    source = Source()
    source._tables[LINES] = CatalogTable(ref=LINES, columns=(field,))
    model = FakeModel([{"answerable": True, "sql": START + LOSSY}])
    draft = NativeEngine(model, source, max_attempts=1).draft_query("How many parcels?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed
    assert source.lookups == 1 and not source.planned


def test_live_type_change_is_used_instead_of_the_previous_text_type() -> None:
    source = Source()
    model = FakeModel(
        [
            {"answerable": True, "sql": START + condition}
            for condition in (GOOD, "p.booking_ref = b.booking_id")
        ]
    )
    engine = NativeEngine(model, source)
    assert isinstance(engine.draft_query("How many parcels?", CATALOG), DraftedQuery)
    source._tables[LINES] = CatalogTable(
        ref=LINES, columns=(CatalogColumn(name="booking_ref", type="BIGINT"),)
    )
    assert isinstance(engine.draft_query("How many parcels?", CATALOG), DraftedQuery)
    assert "CAST(sales.online.booking.booking_id AS VARCHAR)" not in model.prompts[1]
    assert source.lookups == len(source.planned) == 2


def test_reversed_relationship_also_casts_the_integer_side() -> None:
    reverse = JOIN.model_copy(
        update={
            "from_concept": "Booking",
            "from_table": ORDERS,
            "from_column": "booking_id",
            "to_concept": "Parcel",
            "to_table": LINES,
            "to_column": "booking_ref",
        }
    )
    release = CATALOG.model_copy(update={"relationships": (reverse,)})
    model = FakeModel([{"answerable": True, "sql": START + GOOD}])
    draft = NativeEngine(model, Source()).draft_query("How many bookings?", release)
    assert isinstance(draft, DraftedQuery)
    assert (
        "CAST(sales.online.booking.booking_id AS VARCHAR) = warehouse.dispatch.parcel.booking_ref"
        in model.prompts[0]
    )


@pytest.mark.parametrize("ref", [LINES, ORDERS])
@pytest.mark.parametrize("upper", [False, True])
@pytest.mark.parametrize("first", [False, True])
@pytest.mark.parametrize("origin", ["current", "fallback"])
def test_ambiguous_relationship_metadata_stops_before_drafting(
    ref: TableRef, upper: bool, first: bool, origin: str
) -> None:
    source = Source()
    table = source._tables[ref]
    key = table.columns[0]
    other = CatalogColumn(
        name=key.name.upper() if upper else key.name, type="bigint" if ref == LINES else "varchar"
    )
    ambiguous = table.model_copy(update={"columns": (other, key) if first else (key, other)})
    catalog = CATALOG
    if origin == "current":
        source._tables[ref] = ambiguous
    else:
        catalog = CATALOG.model_copy(update={"tables": (ambiguous,)})
        source._tables[ref] = table.model_copy(update={"columns": ()})
    model = FakeModel([{"answerable": True, "sql": START + LOSSY}])
    with pytest.raises(EngineUnavailableError, match="ambiguous"):
        NativeEngine(model, source, max_attempts=1).draft_query("How many parcels?", catalog)
    assert not model.prompts and not source.planned
