"""Only current, caller-visible properties may supply example values to a question."""

import pytest

from ontaix_engine.discovery_scope import InventoryError
from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel, FakeSource

TABLE = TableRef(source="ops", schema_name="yard", table="scans")
FIELD = CatalogColumn(name="status", type="varchar")
REF = CatalogColumn(name="scan_id", type="bigint")
HIDDEN = CatalogColumn(name="private_note", type="varchar")
PARENT = ConceptBinding(concept="Scan", table=TABLE, key=("scan_id",))
PROP = PropertyBinding(concept="Scan", property="Progress", column="status")
CATALOG = Catalog(concepts=(PARENT,), properties=(PROP,))
SQL = "SELECT count(*) FROM ops.yard.scans"


def _values(text: str) -> ColumnProfile:
    return ColumnProfile(column=FIELD, filled=3, distinct=1, values=(text,))


class Changing(FakeSource):
    def __init__(self) -> None:
        super().__init__([], {})
        self.table = CatalogTable(ref=TABLE, columns=(REF, FIELD, HIDDEN), key=(REF.name,))
        self.result = TableProfile(table=TABLE, rows=3, columns=(_values("PRIOR"),))
        self.requests: list[CatalogTable] = []

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        return [self.table]

    def profile(self, table: CatalogTable) -> TableProfile:
        self.requests.append(table)
        return self.result


def test_a_profile_never_follows_the_next_request_or_a_removed_column() -> None:
    source = Changing()
    model = FakeModel([{"answerable": True}, {"answerable": True, "sql": SQL}, {"answerable": True}])
    engine = NativeEngine(model, source)
    assert engine.check_answerable("First", CATALOG).answerable
    assert "PRIOR" in model.prompts[0]
    source.result = source.result.model_copy(update={"columns": (_values("CURRENT"),)})
    assert isinstance(engine.draft_query("Second", CATALOG), DraftedQuery)
    assert "CURRENT" in model.prompts[1] and "PRIOR" not in model.prompts[1]
    source.table = source.table.model_copy(update={"columns": (REF, HIDDEN)})
    engine.check_answerable("Third", CATALOG)
    assert "CURRENT" not in model.prompts[2] and "PRIOR" not in model.prompts[2]
    assert [t.columns for t in source.requests] == [(FIELD,), (FIELD,)]
    assert not any(t.key for t in source.requests)


def test_discovery_cannot_supply_a_later_draft_with_previous_values() -> None:
    source = Changing()
    # Discovery requests every field. The next draft still asks only for status.
    source.result = TableProfile(
        table=TABLE,
        rows=3,
        columns=(
            ColumnProfile(column=REF, filled=3, distinct=3),
            _values("PRIOR"),
            ColumnProfile(column=HIDDEN, filled=0, distinct=0),
        ),
    )
    model = FakeModel([{"bindings": []}, {"answerable": True, "sql": SQL}])
    engine = NativeEngine(model, source)
    engine.discover(DiscoveryScope(tables=(TABLE,)))
    source.result = source.result.model_copy(update={"columns": (_values("CURRENT"),)})
    engine.draft_query("How many?", CATALOG)
    assert "CURRENT" in model.prompts[-1] and "PRIOR" not in model.prompts[-1]
    assert [t.columns for t in source.requests] == [(REF, FIELD, HIDDEN), (FIELD,)]


def test_explicit_states_and_unbound_properties_do_not_trigger_value_reads() -> None:
    source = Changing()
    model = FakeModel([{"answerable": True}])
    state = PROP.model_copy(update={"states": (("Complete", "C"),)})
    stray = PROP.model_copy(update={"concept": "Outside", "column": "private_note"})
    catalog = CATALOG.model_copy(update={"properties": (state, stray)})
    NativeEngine(model, source).check_answerable("How many?", catalog)
    assert not source.requests
    assert "status varchar; states Complete = 'C'" in model.prompts[0]
    assert "private_note" not in model.prompts[0] and "PRIOR" not in model.prompts[0]


@pytest.mark.parametrize(
    "case", ["wrong_table", "wrong_type", "duplicate", "too_many", "invalid_counts", "ambiguous"]
)
def test_untrusted_or_ambiguous_values_stay_out_of_both_prompts(case: str) -> None:
    source = Changing()
    field = _values("PRIOR")
    if case == "wrong_table":
        source.result = source.result.model_copy(
            update={"table": TABLE.model_copy(update={"table": "other"})}
        )
    elif case == "wrong_type":
        source.table = source.table.model_copy(
            update={"columns": (FIELD.model_copy(update={"type": "bigint"}),)}
        )
    elif case == "duplicate":
        source.result = source.result.model_copy(update={"columns": (field, field)})
    elif case == "ambiguous":
        source.table = source.table.model_copy(
            update={"columns": (FIELD, FIELD.model_copy(update={"name": "STATUS"}))}
        )
    else:
        invalid = {"filled": 0} if case == "invalid_counts" else {"values": ("PRIOR", "EXTRA")}
        source.result = source.result.model_copy(update={"columns": (field.model_copy(update=invalid),)})
    model = FakeModel([{"answerable": True}, {"answerable": True, "sql": SQL}])
    engine = NativeEngine(model, source)
    engine.check_answerable("First", CATALOG)
    engine.draft_query("Second", CATALOG)
    assert all("PRIOR" not in p and "EXTRA" not in p for p in model.prompts)
    if case == "ambiguous":
        assert not source.requests and all("status varchar" not in p for p in model.prompts)
    if case == "wrong_type":
        assert "status bigint" in model.prompts[0]


def test_two_bindings_and_one_rejected_statement_share_one_context() -> None:
    source = Changing()
    model = FakeModel(
        [
            {"answerable": True, "sql": "SELECT private_note FROM ops.yard.scans"},
            {"answerable": True, "sql": SQL},
        ]
    )
    other = PARENT.model_copy(update={"concept": "Entry"})
    alias = PROP.model_copy(update={"concept": "Entry"})
    catalog = Catalog(concepts=(PARENT, other), properties=(PROP, alias))
    result = NativeEngine(model, source).draft_query("How many?", catalog)
    assert isinstance(result, DraftedQuery) and result.attempts == 2
    assert [t.columns for t in source.requests] == [(FIELD,)]
    assert source.planned == [SQL] and all(p.count("PRIOR") == 2 for p in model.prompts)


@pytest.mark.parametrize("duplicate", ["table", "concept"])
def test_ambiguous_parent_cannot_supply_a_hint(duplicate: str, monkeypatch: pytest.MonkeyPatch) -> None:
    source = Changing()
    model = FakeModel([])
    catalog = CATALOG
    if duplicate == "table":
        monkeypatch.setattr(source, "tables", lambda refs: [source.table, source.table])
    else:
        catalog = CATALOG.model_copy(update={"concepts": (PARENT, PARENT)})
    with pytest.raises(EngineUnavailableError):
        NativeEngine(model, source).check_answerable("First", catalog)
    assert not source.requests and not model.prompts


def test_a_narrower_release_does_not_read_examples_for_removed_properties() -> None:
    source = Changing()
    model = FakeModel([{"answerable": True}] * 2)
    extra = PROP.model_copy(update={"property": "Note", "column": HIDDEN.name})
    source.result = source.result.model_copy(
        update={"columns": (_values("NEW"), _values("SENSITIVE").model_copy(update={"column": HIDDEN}))}
    )
    engine = NativeEngine(model, source)
    engine.check_answerable("First", CATALOG.model_copy(update={"properties": (PROP, extra)}))
    engine.check_answerable("Second", CATALOG)
    assert "SENSITIVE" in model.prompts[0]
    assert "SENSITIVE" not in model.prompts[1] and "NEW" in model.prompts[1]
    assert [t.columns for t in source.requests] == [(FIELD, HIDDEN), (FIELD,)]


@pytest.mark.parametrize("kind", ["invalid_count", "invalid_model"])
def test_failed_optional_counts_supply_no_values_and_cannot_prevent_a_draft(kind: str) -> None:
    class Incomplete(Changing):
        def profile(self, table: CatalogTable) -> TableProfile:
            self.requests.append(table)
            if kind == "invalid_model":
                return TableProfile.model_validate(dict(table=TABLE, rows="private_marker", columns=()))
            raise InventoryError("Incomplete profile inventory.")

    source = Incomplete()
    model = FakeModel([{"answerable": True, "sql": SQL}])
    reply = NativeEngine(model, source).draft_query("Count", CATALOG)
    assert isinstance(reply, DraftedQuery) and source.planned == [SQL]
    assert len(source.requests) == 1 and len(model.prompts) == 1
    assert "private_marker" not in model.prompts[0] and "values" not in model.prompts[0]
