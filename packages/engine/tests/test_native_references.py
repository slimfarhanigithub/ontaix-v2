"""Native discovery can check an unmodelled reference without inventing a relationship."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from ontaix_engine.models.profile import ColumnProfile, JoinProfile, TableProfile
from ontaix_engine.models.scope import ConceptSpec, DiscoveryScope, RelationshipSpec
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel, FakeSource

SOURCE = TableRef(source="warehouse", schema_name="activity", table="dispatch")
TARGET = TableRef(source="warehouse", schema_name="directory", table="account")
REF = "account_ref"
KEY = "account_id"
PAIR = (SOURCE, REF, TARGET, KEY)


def _entry(
    ref: TableRef, column: str, kind: str, rows: int, distinct: int, *, key: tuple[str, ...] = ()
) -> tuple[CatalogTable, TableProfile]:
    field = CatalogColumn(name=column, type=kind)
    return (
        CatalogTable(ref=ref, columns=(field,), key=key),
        TableProfile(
            table=ref, rows=rows, columns=(ColumnProfile(column=field, filled=rows, distinct=distinct),)
        ),
    )


class Source(FakeSource):
    def __init__(self, *entries: tuple[CatalogTable, TableProfile]) -> None:
        super().__init__([t for t, _ in entries], {p.table: p for _, p in entries})
        self.probes: list[tuple[TableRef, str, TableRef, str]] = []

    def join_profile(
        self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
    ) -> JoinProfile:
        self.probes.append((from_table, from_column, to_table, to_column))
        return super().join_profile(from_table, from_column, to_table, to_column)


def _match(**changes: object) -> JoinProfile:
    fields = dict(rows=3, unmatched=0, missing_targets=0, from_type="varchar(8)", to_type="bigint")
    return JoinProfile.model_validate({**fields, **changes})


class LocalSource(Source):
    """Measure the real join and column counts for the two tables in this regression."""

    def __init__(self, database: sqlite3.Connection) -> None:
        super().__init__(_entry(SOURCE, REF, "text", 0, 0), _entry(TARGET, KEY, "integer", 0, 0))
        self.database = database

    def profile(self, table: CatalogTable) -> TableProfile:
        field = table.columns[0]
        rows, filled, distinct = self.database.execute(
            f'SELECT count(*), count("{field.name}"), count(DISTINCT "{field.name}") FROM "{table.ref.table}"'
        ).fetchone()
        return TableProfile(
            table=table.ref,
            rows=rows,
            columns=(ColumnProfile(column=field, filled=filled, distinct=distinct),),
        )

    def join_profile(
        self, from_table: TableRef, from_column: str, to_table: TableRef, to_column: str
    ) -> JoinProfile:
        assert (from_table, from_column, to_table, to_column) == PAIR
        self.probes.append(PAIR)
        rows, unmatched, missing = self.database.execute(
            """
            SELECT count(*), count(*) - count(t.account_id),
                   count(DISTINCT CASE WHEN t.account_id IS NULL THEN s.account_ref END)
            FROM dispatch s LEFT JOIN account t ON s.account_ref = cast(t.account_id AS TEXT)
            WHERE s.account_ref IS NOT NULL
            """
        ).fetchone()
        return JoinProfile(
            rows=rows, unmatched=unmatched, missing_targets=missing, from_type="text", to_type="integer"
        )


def test_discovery_checks_an_unbound_reference_and_refreshes_counts_without_adding_a_join() -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            """
            CREATE TABLE account(account_id INTEGER PRIMARY KEY);
            CREATE TABLE dispatch(account_ref TEXT);
            INSERT INTO account VALUES (10), (20);
            INSERT INTO dispatch VALUES ('10'), ('10'), ('20'), (NULL);
            """
        )
        source = LocalSource(db)
        scope = DiscoveryScope(tables=(TARGET, SOURCE), concepts=(ConceptSpec(name="Account"),))
        binding = {"concept": "Account", "table": TARGET.qualified, "key": [KEY]}
        model = FakeModel([{"bindings": [binding]} for _ in range(3)])
        engine = NativeEngine(model, source)

        for count in (3, 4):
            result = engine.discover(scope)
            (finding,) = [d for d in result.defects if d.kind == "mismatched_join_types"]
            assert (finding.table, finding.column, finding.count) == (SOURCE, REF, count)
            assert f"{TARGET.qualified}.{KEY}" in finding.detail
            assert not result.joins
            assert [c.table for c in result.new_concepts] == [SOURCE]
            db.execute("INSERT INTO dispatch VALUES ('20')")

        db.execute("INSERT INTO dispatch VALUES ('99')")
        result = engine.discover(scope)
        assert not result.joins and not result.defects
        assert len(model.prompts) == 3
        assert source.probes == [PAIR, PAIR]


@pytest.mark.parametrize(
    "change",
    [
        {"unmatched": 1, "missing_targets": 1},
        {"missing_targets": 1},
        {"rows": 2},
        {"to_type": "varchar(10)"},
        {"to_type": "date"},
    ],
)
def test_inconclusive_probe_does_not_report_a_defect(change: dict[str, object]) -> None:
    source = Source(_entry(SOURCE, REF, "varchar(8)", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,)))
    source.joins[PAIR] = _match(**change)
    result = NativeEngine(FakeModel([{}]), source).discover(DiscoveryScope(tables=(SOURCE, TARGET)))
    assert source.probes == [PAIR]
    assert not result.joins and not result.defects


@pytest.mark.parametrize(
    "case",
    [
        "out_of_scope",
        "other_source",
        "same_type",
        "empty",
        "composite",
        "ambiguous",
        "no_key",
        "repeated",
        "wrong_stem",
        "unsafe",
        "conventional_id_only",
    ],
)
def test_unqualified_candidates_trigger_no_join_read(case: str) -> None:
    ref = {"wrong_stem": "author_ref", "conventional_id_only": KEY}.get(case, REF)
    key = {"no_key": (), "composite": (KEY, "edition")}.get(case, (KEY,))
    target = TARGET.model_copy(update={"source": "other"}) if case == "other_source" else TARGET
    if case == "unsafe":
        target = target.model_copy(update={"schema_name": "odd'name"})
    distinct = 1 if case == "repeated" else 2
    table = _entry(target, KEY, "bigint", 2, distinct, key=key)
    if case == "composite":
        # Even with a unique first component, discovery must not shorten a composite key.
        catalog, profile = table
        edition = CatalogColumn(name="edition", type="integer")
        field = ColumnProfile(column=edition, filled=2, distinct=1)
        table = (
            catalog.model_copy(update={"columns": (*catalog.columns, edition)}),
            profile.model_copy(update={"columns": (*profile.columns, field)}),
        )
    activity = _entry(SOURCE, ref, "bigint" if case == "same_type" else "text", 3, 2)
    if case == "empty":
        activity = _entry(SOURCE, ref, "text", 0, 0)
    entries = [activity, table]
    if case == "ambiguous":
        other = TARGET.model_copy(update={"schema_name": "archive"})
        entries.append(_entry(other, KEY, "bigint", 2, 2, key=key))
    source = Source(*entries)
    refs = (SOURCE,) if case == "out_of_scope" else tuple(t.ref for t, _ in entries)
    result = NativeEngine(FakeModel([{}]), source).discover(DiscoveryScope(tables=refs))
    assert not source.probes
    assert not result.joins and not result.defects


@pytest.mark.parametrize("key", [[KEY, "not_a_column"], [KEY, None], [KEY, KEY], [KEY, {}], 1, KEY])
def test_an_invalid_key_is_never_shortened_to_an_eligible_target(key: object) -> None:
    source = Source(_entry(SOURCE, REF, "text", 3, 2), _entry(TARGET, KEY, "integer", 2, 2))
    source.joins[PAIR] = _match()
    binding = {"concept": "Account", "table": TARGET.qualified, "key": key}
    scope = DiscoveryScope(tables=(TARGET, SOURCE), concepts=(ConceptSpec(name="Account"),))
    result = NativeEngine(FakeModel([{"bindings": [binding]}]), source).discover(scope)
    assert not source.probes and not result.defects
    assert len(result.concepts) == 1 and not result.concepts[0].key


def test_an_unrequested_concept_cannot_trigger_a_reference_check() -> None:
    source = Source(_entry(SOURCE, REF, "text", 3, 2), _entry(TARGET, KEY, "integer", 2, 2))
    source.joins[PAIR] = _match()
    binding = {"concept": "Other", "table": TARGET.qualified, "key": [KEY]}
    scope = DiscoveryScope(tables=(TARGET, SOURCE), concepts=(ConceptSpec(name="Account"),))
    result = NativeEngine(FakeModel([{"bindings": [binding]}]), source).discover(scope)
    assert not source.probes and not result.defects and not result.concepts


def test_a_named_join_is_checked_once() -> None:
    source = Source(_entry(SOURCE, REF, "text", 3, 2), _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,)))
    source.joins[PAIR] = _match()
    model = FakeModel(
        [
            {
                "bindings": [
                    {"concept": "Dispatch", "table": SOURCE.qualified},
                    {"concept": "Account", "table": TARGET.qualified, "key": [KEY]},
                ]
            },
            {"from_column": REF, "to_column": KEY},
        ]
    )
    scope = DiscoveryScope(
        tables=(SOURCE, TARGET),
        concepts=(ConceptSpec(name="Dispatch"), ConceptSpec(name="Account")),
        relationships=(RelationshipSpec(name="for", from_concept="Dispatch", to_concept="Account"),),
    )
    result = NativeEngine(model, source).discover(scope)
    assert source.probes == [PAIR]
    assert len(result.joins) == 1
    assert [d.kind for d in result.defects] == ["mismatched_join_types"]


def test_extra_join_work_is_bounded_and_reports_omitted_checks(caplog: pytest.LogCaptureFixture) -> None:
    sources = [SOURCE.model_copy(update={"table": f"activity_{n}"}) for n in range(10)]
    target = _entry(TARGET, KEY, "bigint", 2, 2, key=(KEY,))
    source = Source(target, *(_entry(t, "Account_Reference", "text", 3, 2) for t in reversed(sources)))
    for table in sources:
        source.joins[table, "Account_Reference", TARGET, KEY] = _match()
    scope = DiscoveryScope(tables=(*sources, TARGET))
    result = NativeEngine(FakeModel([{}]), source).discover(scope)
    assert [probe[0] for probe in source.probes] == sources[:8]
    assert len(result.defects) == 8
    assert "2 reference checks omitted" in caplog.text
    assert "activity_" not in caplog.text
