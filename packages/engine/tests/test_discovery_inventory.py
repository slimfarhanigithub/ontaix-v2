"""Prevent discovery prompts, join checks and findings from crossing profile boundaries."""

from __future__ import annotations

import sys
from datetime import datetime

import httpx
import pytest
from pydantic import ValidationError

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.candidates import DiscoveryResult
from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope, RelationshipSpec
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.nvidia.export_model import parse_export
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from tests.test_native_engine import FakeModel
from tests.test_native_references import KEY, PAIR, REF, SOURCE, TARGET, Source, _entry, _match
from tests.test_nvidia_engine import EXPORT
from trial import common, hybrid, run_discovery, truth

NOW = datetime(2026, 12, 1)
FIELD = CatalogColumn(name="state", type="varchar")
LABELS = ColumnProfile(column=FIELD, filled=3, distinct=2, values=("ok", ""))
EXTRA = SOURCE.model_copy(update={"table": "private_marker"})
SCOPE = DiscoveryScope(
    tables=(TARGET, SOURCE), concepts=(ConceptSpec(name="Dispatch", properties=("State",)),)
)
BIND = {"concept": "Dispatch", "table": SOURCE.qualified}
PROPOSAL = {"property": "State", "column": "state"}


class Reader(Source):
    def __init__(self) -> None:
        table, profile = _entry(SOURCE, REF, "varchar(8)", 3, 2)
        table = table.model_copy(update={"columns": (*table.columns, FIELD)})
        profile = profile.model_copy(update={"columns": (LABELS, *profile.columns)})
        super().__init__((table, profile), _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,)))
        self.listed = [t for t in self._tables.values()]
        self.lookups = 0
        self.read: list[TableRef] = []
        self.joins[PAIR] = _match()

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        self.lookups += 1
        return self.listed

    def profile(self, table: CatalogTable) -> TableProfile:
        self.read.append(table.ref)
        return super().profile(table)


def _model() -> FakeModel:
    return FakeModel([{"bindings": [BIND]}, {"bindings": [PROPOSAL]}])


def _refused(source: Reader, scope: DiscoveryScope = SCOPE) -> None:
    model = _model()
    with pytest.raises(EngineUnavailableError) as error:
        NativeEngine(model, source).discover(scope, now=NOW)
    assert not model.prompts and not source.probes
    assert "private_marker" not in str(error.value)


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("case", ["duplicate", "case", "dotted", "blank", "overlap"])
def test_ambiguous_names_stop_before_requesting_metadata(case: str, reverse: bool) -> None:
    source = Reader()
    a, b = SOURCE, SOURCE
    if case == "case":
        b = a.model_copy(update={"table": a.table.upper()})
    elif case == "dotted":
        a = TableRef(source="log", schema_name="yard", table="item.runs")
        b = TableRef(source="log", schema_name="yard.item", table="runs")
    elif case == "blank":
        b = a.model_copy(update={"schema_name": " "})
    elif case == "overlap":
        b = a.model_copy(update={"table": " " + a.table.upper()})
    _refused(source, DiscoveryScope(tables=(b, a) if reverse else (a, b)))
    assert not source.lookups and not source.read


@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "duplicate",
        "case",
        "field",
        "case_field",
        "empty_name",
        "missing_key",
        "repeated_key",
        "blank_key",
        "case_key",
        "no_columns",
    ],
)
def test_ambiguous_current_metadata_stops_before_profiling(case: str) -> None:
    source = Reader()
    table = source._tables[SOURCE]
    updates = {
        "field": {"columns": (*table.columns, FIELD)},
        "case_field": {"columns": (*table.columns, FIELD.model_copy(update={"name": "STATE"}))},
        "empty_name": {"columns": (FIELD.model_copy(update={"name": "  "}),)},
        "missing_key": {"key": ("private_marker",)},
        "repeated_key": {"key": ("state", "state")},
        "blank_key": {"key": ("",)},
        "case_key": {"key": ("STATE",)},
        "no_columns": {"columns": ()},
    }
    if case == "missing":
        source.listed.remove(table)
    elif case == "duplicate":
        source.listed.append(table)
    elif case == "case":
        source.listed.append(
            table.model_copy(update={"ref": SOURCE.model_copy(update={"table": "Dispatch"})})
        )
    else:
        source.listed[source.listed.index(table)] = table.model_copy(update=updates[case])
    _refused(source)
    assert not source.read


_CORRUPT = {
    "renamed": {"column": FIELD.model_copy(update={"name": "private_marker"})},
    "type": {"column": FIELD.model_copy(update={"type": "bigint"})},
    "negative": {"filled": -1},
    "overfull": {"filled": 4},
    "unique": {"distinct": 4},
    "no_values": {"distinct": 0, "values": ()},
    "no_rows": {"filled": 0, "distinct": 1, "values": ()},
    "fractional": {"filled": 3.0},
    "bool": {"distinct": True},
    "excess_labels": {"values": ("ok", "other", "private_marker")},
    "duplicate_labels": {"values": ("ok", "ok")},
    "integer_label": {"values": (1,)},
    "latest_on_text": {"latest": "2026-01-01\nprivate_marker"},
}


@pytest.mark.parametrize("mode", ["native", "comparison"])
@pytest.mark.parametrize(
    "case",
    [
        *_CORRUPT,
        "other_table",
        "other_scope",
        "extra",
        "missing",
        "duplicate",
        "missing_profile",
        "negative_rows",
        "bool_rows",
        "float_rows",
    ],
)
def test_all_profiles_are_checked_before_a_prompt_or_reference_probe(mode: str, case: str) -> None:
    source = Reader()
    profile = source._profiles[SOURCE]
    updates = {
        "other_table": {"table": TARGET},
        "other_scope": {"table": EXTRA},
        "extra": {"columns": (*profile.columns, LABELS.model_copy(update=_CORRUPT["renamed"]))},
        "missing": {"columns": profile.columns[1:]},
        "duplicate": {"columns": (*profile.columns, LABELS)},
        "negative_rows": {"rows": -1},
        "bool_rows": {"rows": True},
        "float_rows": {"rows": 3.0},
    }
    if case == "missing_profile":
        del source._profiles[SOURCE]
    else:
        if case in _CORRUPT:
            updates[case] = {"columns": (LABELS.model_copy(update=_CORRUPT[case]), *profile.columns[1:])}
        source._profiles[SOURCE] = profile.model_copy(update=updates[case])
    if mode == "native":
        _refused(source)
    else:
        with pytest.raises(ValueError, match="inventory") as error:
            hybrid.verify(DiscoveryResult(engine="trial"), source, source._tables, source._profiles, NOW)
        assert not source.probes and "private_marker" not in str(error.value)


@pytest.mark.parametrize("values", [(), ("ok",), ("ok", ""), ("ok", "OK")])
def test_ordered_differently_with_partial_examples_still_checks_the_scoped_pair(
    values: tuple[str, ...],
) -> None:
    source = Reader()
    source.listed.append(_entry(EXTRA, "private_marker", "bigint", 1, 1)[0])
    profile = source._profiles[SOURCE]
    source._profiles[SOURCE] = profile.model_copy(
        update={"columns": (LABELS.model_copy(update={"values": values}), *profile.columns[1:])}
    )
    model = _model()
    result = NativeEngine(model, source).discover(SCOPE, now=NOW)
    assert len(source.read) == 2 and set(source.read) == set(SCOPE.tables)
    assert source.probes == [PAIR] and [p.column for p in result.properties] == ["state"]
    assert [(d.table, d.column, d.count) for d in result.defects] == [(SOURCE, REF, 3)]
    assert len(model.prompts) == 2 and all("private_marker" not in prompt for prompt in model.prompts)


def test_an_extra_profile_field_cannot_trigger_an_inferred_join() -> None:
    source = Reader()
    source.listed[0] = CatalogTable(ref=SOURCE, columns=(FIELD,))
    _refused(source)


def test_a_partial_composite_key_stops_before_profiling() -> None:
    source = Reader()
    target = source._tables[TARGET]
    source.listed[source.listed.index(target)] = target.model_copy(update={"key": (KEY, "edition")})
    _refused(source)
    assert not source.read


def test_identical_rendering_is_ambiguous_even_with_spaces_next_to_a_dot() -> None:
    a = TableRef(source="log", schema_name="yard", table="item .runs")
    b = TableRef(source="log", schema_name="yard.item ", table="runs")
    assert a.qualified == b.qualified
    source = Reader()
    _refused(source, DiscoveryScope(tables=(a, b)))
    assert not source.lookups


@pytest.mark.parametrize(
    "latest",
    [
        "2025-02-29",
        "2024-02-29 12:34:56 " + "A" * 512,
        "2024-02-29 12:34:56.123+01:60",
        "2024-02-29 12:34:56.123-11:99",
        "2024-02-29 12:34:56.123 +14:99",
        "2024-01-03 private_marker",
        "2024-01-03T24:07:00",
        "2024-12-01 15:23:02 private_marker",
        "2025-03-04 01:02:03.123\nprivate_marker",
    ],
)
def test_invalid_date_observations_cannot_reach_the_model_or_establish_freshness(latest: str) -> None:
    source = Reader()
    table, profile = _entry(SOURCE, "stamp", "timestamp(6)", 3, 2)
    source.listed[source.listed.index(source._tables[SOURCE])] = table
    field = profile.columns[0].model_copy(update={"latest": latest})
    source._profiles[SOURCE] = profile.model_copy(update={"columns": (field,)})
    _refused(source)


@pytest.mark.parametrize(
    "latest",
    [
        "2024-02-29",
        "2024-02-29 12:45:00",
        "2024-02-29 12:45:00.123456789",
        "2024-02-29T12:45:00+02:00",
        "2024-02-29 12:34:56.123 +02:00",
        "2024-02-29 12:34:56.123 -04:30",
        "2024-02-29 12:45:00 UTC",
        "2024-02-29 12:45:00.123 Europe/Paris",
    ],
)
def test_valid_date_metadata_still_informs_the_binding(latest: str) -> None:
    source = Reader()
    table, profile = _entry(SOURCE, "stamp", "timestamp(6)", 3, 2)
    source.listed[source.listed.index(source._tables[SOURCE])] = table
    field = profile.columns[0].model_copy(update={"latest": latest})
    source._profiles[SOURCE] = profile.model_copy(update={"columns": (field,)})
    model = _model()
    NativeEngine(model, source).discover(SCOPE, now=NOW)
    assert latest in model.prompts[1]


@pytest.mark.parametrize(
    "changes",
    [
        {"concepts": (*SCOPE.concepts, *SCOPE.concepts)},
        {"concepts": (*SCOPE.concepts, ConceptSpec(name=" dispatch "))},
        {"concepts": (ConceptSpec(name=" Dispatch", properties=("State", " state")),)},
        {"concepts": (ConceptSpec(name="Dispatch", properties=("  ",)),)},
        {"concepts": (ConceptSpec(name=" "),)},
        {
            "relationships": (
                RelationshipSpec(name="has", from_concept="Dispatch", to_concept="private_marker"),
            )
        },
        {
            "relationships": tuple(
                RelationshipSpec(name=n, from_concept="Dispatch", to_concept="Dispatch")
                for n in ("has", "HAS")
            )
        },
    ],
)
@pytest.mark.parametrize("route", ["native", "nvidia", "export"])
def test_ambiguous_names_and_unbound_relationships_never_reach_a_provider(
    changes: dict[str, object], route: str
) -> None:
    scope = SCOPE.model_copy(update=changes)
    if route == "native":
        source = Reader()
        _refused(source, scope)
        assert not source.lookups and not source.read
    else:

        def unexpected(request: httpx.Request) -> httpx.Response:
            pytest.fail("unexpected provider call")

        engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(unexpected))
        with pytest.raises(EngineUnavailableError) as error:
            if route == "nvidia":
                engine.discover(scope)
            else:
                engine.candidates(scope, parse_export(EXPORT))
        assert "private_marker" not in str(error.value)


@pytest.mark.parametrize("args", [[], ["--no-compile"]])
def test_trial_checks_the_scope_before_nvidia_compilation_or_export(
    monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    scope = SCOPE.model_copy(update={"tables": (TARGET, TARGET)})
    monkeypatch.setattr(sys, "argv", ["trial.run_discovery", "nvidia", *args])
    monkeypatch.setattr(common, "set_run_label", lambda label: None)
    monkeypatch.setattr(truth, "load", lambda: {})
    monkeypatch.setattr(common, "scope", lambda *_: scope)
    monkeypatch.setattr(common, "nvidia_engine", lambda: pytest.fail("unexpected provider"))
    with pytest.raises(EngineUnavailableError):
        run_discovery.main()


@pytest.mark.parametrize("field", ["rows", "filled", "distinct"])
@pytest.mark.parametrize("number", [True, 1.0, "1"])
def test_counts_cannot_change_type_before_inventory_checks(field: str, number: object) -> None:
    payload = TableProfile(table=SOURCE, rows=3, columns=(LABELS,)).model_dump()
    if field == "rows":
        payload[field] = number
    else:
        payload["columns"][0][field] = number
    with pytest.raises(ValidationError):
        TableProfile.model_validate(payload)


@pytest.mark.parametrize("mode", ["native", "comparison"])
def test_a_blank_type_cannot_supply_a_binding_or_reference(mode: str) -> None:
    source = Reader()
    table, profile = _entry(SOURCE, REF, "  ", 3, 2)
    source.listed[source.listed.index(source._tables[SOURCE])] = table
    source._tables[SOURCE] = table
    source._profiles[SOURCE] = profile
    if mode == "native":
        _refused(source)
        assert not source.read
    else:
        with pytest.raises(ValueError, match="inventory"):
            hybrid.verify(DiscoveryResult(engine="trial"), source, source._tables, source._profiles, NOW)


@pytest.mark.parametrize("when", ["lookup", "profile"])
def test_a_malformed_connector_object_cannot_expose_the_input_in_discovery_errors(when: str) -> None:
    class Invalid(Reader):
        def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
            if when == "lookup":
                return [CatalogTable.model_validate({"ref": "private_marker", "columns": ()})]
            return super().tables(refs)

        def profile(self, table: CatalogTable) -> TableProfile:
            return TableProfile.model_validate(
                dict(table=table.ref, columns=(LABELS,), rows="private_marker")
            )

    _refused(Invalid())
